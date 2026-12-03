#!/usr/bin/env python3
"""Deterministic scoring for opportunity-scout (v2).

Usage (v2.3):
    python3 score.py scores.json [--md scores.md] [--json out.json]

Input: JSON shaped like assets/scores-template.json (normally written by
panel.py from evidence + judge files). Output: per-competitor threat/gap,
derived saturation, chance to take the space (central + p10-p90 + confidence),
one-at-a-time sensitivity, hackathon fit, and a rule-compliance gate.
Standard library only (Python 3.8+). Constants are documented in
references/scoring-rubric.md; change them here only and say so in the report.

Exit codes: 0 ok, 2 input error, 4 template/sentinel data detected.
"""
import argparse
import json
import math
import random
import re
import sys

WEIGHTS = {
    "gap_severity": 0.25,
    "distribution": 0.20,
    "open_space": 0.15,
    "unfair_advantage": 0.15,
    "buildability": 0.15,
    "switching_ease": 0.10,
}
LOGISTIC_K, LOGISTIC_MID = 8.0, 0.6
CONF_LAMBDA = {"high": 0.8, "medium": 0.6, "low": 0.4}
DEFAULT_BASE_RATE = 0.10
FLOOR, CEIL = 0.02, 0.90
CAPS = [("gap_severity", 3, 0.15), ("distribution", 2, 0.20), ("buildability", 2, 0.25)]
UNKNOWN_VALUE, UNKNOWN_UNC = 5.0, 3.0
MC_DRAWS, MC_SEED = 5000, 42
LAMBDA_JITTER, BASE_JITTER = 0.15, 0.5
COMMON_SHOCK = 0.5        # share of mean uncertainty applied to all factors at once (correlated error)
INSUFFICIENT_UNKNOWN = 3  # this many unknown factors => result is not reportable as a finding
GAP_DRIFT_WARN = 2.0      # warn if gap_severity differs from review-derived suggestion by more
SENTINEL_RE = re.compile(r'"example co"|"https?://(www\.)?example\.com[/"]', re.I)  # exact, not "counterexample.com"
INSUFFICIENT_LAMBDA = 0.2  # >= 3 unknown factors: the model knows little, stay close to the base rate
# v2.3 long-term checks (scored by judges, reported next to the %; see scoring-rubric.md section 10)
LONG_TERM = ("problem_reality", "ai_wrapper_risk", "scalability", "durability_5y")
PROBLEM_CAP = (3, 0.15)     # problem_reality <= 3: not a validated problem -> chance capped at 15 %
WRAPPER_UA_CAP = (7, 4.0)   # ai_wrapper_risk >= 7: thin AI layer -> unfair_advantage capped at 4
LT_FLAGS = {  # factor -> (test, flag token that must appear in the report TL;DR)
    "problem_reality": (lambda v: v <= 3, "NOT A VALIDATED PROBLEM"),
    "ai_wrapper_risk": (lambda v: v >= 7, "AI-WRAPPER RISK"),
    "scalability": (lambda v: v <= 3, "SCALE RISK"),
    "durability_5y": (lambda v: v <= 3, "5-YEAR DURABILITY RISK"),
}


def die(msg, code=2):
    sys.stderr.write("score.py error: " + msg + "\n")
    sys.exit(code)


def is_unknown(x):
    return x is None or (isinstance(x, str) and x.strip().lower() in ("", "unknown", "auto", "null", "n/a"))


def num(x, name, lo=0.0, hi=10.0, allow_none=True):
    if is_unknown(x):
        if allow_none:
            return None
        die(f"{name} is required")
    try:
        v = float(str(x).replace(",", ".")) if isinstance(x, str) else float(x)
    except (TypeError, ValueError):
        die(f"{name} must be a number or null/'unknown', got {x!r}")
    if not lo <= v <= hi:
        die(f"{name}={v} outside [{lo}, {hi}]")
    return v


def as_bool(x):
    if isinstance(x, bool):
        return x
    s = str(x).strip().lower() if x is not None else ""
    return True if s in ("true", "pass", "passed", "yes", "ok", "1") else False if s in ("false", "fail", "failed", "no", "0") else None


def to_int(x):
    try:
        return 0 if is_unknown(x) else int(float(str(x).replace(",", ".").rstrip("+")))
    except (TypeError, ValueError):
        return 0


def count(x, name):
    """Parse review counts like 1234, '1,234', '1 234', '1.2k', '28.5K'."""
    if is_unknown(x):
        return None
    if isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        return int(x)
    s = re.sub(r"[\s\u00a0\u202f]", "", str(x).strip().lower())
    m = re.fullmatch(r"(\d+(?:[.,]\d+)?)([km])\+?", s)  # 28.5k, 1,2m
    if m:
        return int(float(m.group(1).replace(",", ".")) * {"k": 1000, "m": 1000000}[m.group(2)])
    if re.fullmatch(r"\d{1,3}([.,])\d{3}(?:\1\d{3})*\+?", s):  # 1,234 / 1.234.567 thousands separators (v2.3: no recursion)
        return int(re.sub(r"[.,+]", "", s))
    if re.fullmatch(r"\d+\+?", s):
        return int(s.rstrip("+"))
    if re.fullmatch(r"\d+[.,]\d{1,2}", s):  # "2.5" is not 25 reviews
        sys.stderr.write(f"WARNING: {name}={x!r} is not a whole number of reviews; treated as unknown\n")
        return None
    nums = re.findall(r"\d+(?:[.,]\d+)*[km]?", s)
    if len(nums) == 1 and nums[0] != s:
        return count(nums[0], name)
    sys.stderr.write(f"WARNING: {name}={x!r} is ambiguous; treated as unknown (write a plain integer)\n")
    return None


def competitor_scores(c):
    name = c.get("name") or die("every competitor needs a name")
    close = num(c.get("closeness"), f"{name}.closeness")
    scale = num(c.get("rating_scale", 5), f"{name}.rating_scale", 2, 100, allow_none=False)
    rmin = num(c.get("rating_min", 1), f"{name}.rating_min", 0, scale - 1, allow_none=False)
    rating = num(c.get("rating"), f"{name}.rating", rmin, scale)
    n = count(c.get("review_count"), f"{name}.review_count")
    mom = num(c.get("momentum"), f"{name}.momentum")
    sev = num(c.get("complaint_severity"), f"{name}.complaint_severity")
    sat = None if rating is None else (rating - rmin) / (scale - rmin) * 10
    vol = None if n is None else min(10.0, 2.5 * math.log10(n + 1))
    known = [(w, v) for w, v in ((0.4, sat), (0.3, vol), (0.3, mom)) if v is not None]
    strength = sum(w * v for w, v in known) / sum(w for w, _ in known) if known else UNKNOWN_VALUE
    unknown = [k for k, v in (("rating", sat), ("review_count", vol), ("momentum", mom)) if v is None]
    if len(known) == 1:
        unknown.append("threat-from-1-field")
    if not c.get("sources"):
        unknown.append("sources")
    if close is None:
        unknown.insert(0, "closeness")
    return {
        "name": name, "type": c.get("type", ""), "closeness": close, "satisfaction": sat, "volume": vol,
        "momentum": mom, "review_count": n, "price": c.get("price", "unknown"),
        "threat": None if close is None else round(close / 10 * strength, 2),
        "gap": None if (sev is None or close is None) else round(close / 10 * sev, 2),
        "complaint_severity": sev, "top_complaint": c.get("top_complaint", ""), "source": (c.get("sources") or [""])[0],
        "unknown": unknown, "contested": bool(c.get("contested")),
    }


def logistic(cmp):
    return 1 / (1 + math.exp(-LOGISTIC_K * (cmp - LOGISTIC_MID)))


def probability(vals, lam, base, extra_cap=None):
    comp = sum(WEIGHTS[k] * vals[k] for k in WEIGHTS) / 10
    p = lam * logistic(comp) + (1 - lam) * base
    for f, thr, cap in CAPS:
        if vals[f] <= thr:
            p = min(p, cap)
    if extra_cap is not None:
        p = min(p, extra_cap)
    return comp, min(CEIL, max(FLOOR, p))


def k_unknown_open(factors):
    return is_unknown((factors.get("open_space") or {}).get("score", "auto"))


def clean(s):
    return str(s).replace("|", "/").replace("\n", " ").strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("--md", help="write Markdown here instead of stdout")
    ap.add_argument("--json", help="also write machine-readable results here")
    a = ap.parse_args()
    try:
        with open(a.input, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError) as e:
        die(f"cannot read {a.input}: {e}")

    raw = json.dumps(data.get("competitors", []))
    if SENTINEL_RE.search(raw):
        die("template sentinel ('Example Co' / example.com) still in competitors; replace with researched rows", 4)
    comps = [competitor_scores(c) for c in data.get("competitors", [])]
    if not comps:
        die("no competitors given; score at least the closest workaround")
    comps.sort(key=lambda r: (r["threat"] is None, -(r["threat"] or 0), -(r["closeness"] or 0)))
    scored = [r for r in comps if r["threat"] is not None]
    top3 = [r["threat"] for r in scored[:3]]
    # Missing competitor judgments are UNKNOWN, never "no competition": open_space is only derived from >= 2 scored rows.
    derived_open = round(10 - sum(top3) / len(top3), 2) if len(scored) >= 2 else None
    # closeness-weighted complaint severity (v2.3: was weighting gap = closeness x severity by closeness again)
    close_gaps = [(r["closeness"], r["complaint_severity"]) for r in comps if r["gap"] is not None and r["closeness"] >= 5]
    suggested_gap = round(sum(c * g for c, g in close_gaps) / sum(c for c, _ in close_gaps), 2) if close_gaps else None

    factors = data.get("factors", {})
    vals, uncs, rows, unknown_factors, contested = {}, {}, [], [], []
    for k in WEIGHTS:
        f = factors.get(k, {}) or {}
        v = num(f.get("score"), f"factors.{k}.score")
        u = num(f.get("uncertainty", 1), f"factors.{k}.uncertainty", 0, 5, allow_none=False)
        note = clean(f.get("evidence", ""))
        if v is None and k == "open_space" and derived_open is not None:
            v, note = derived_open, (note or f"derived: 10 - mean threat of top-{len(top3)} scored competitors")
        if v is None:
            v, u = UNKNOWN_VALUE, UNKNOWN_UNC
            unknown_factors.append(k)
            note = (note + " " if note else "") + "[UNKNOWN: neutral 5 +/- 3]"
        if f.get("contested"):
            contested.append(k)
            note += " [CONTESTED: judges disagree]"
        vals[k], uncs[k] = v, u
        rows.append((k, v, u, note, clean(f.get("source", ""))))

    # v2.3 long-term checks: real problem, AI-wrapper risk, scale, 5-year durability under AI acceleration
    lt_in = data.get("long_term") or {}
    lt, lt_unknown, lt_flags = {}, [], []
    for k in LONG_TERM:
        f = lt_in.get(k) if isinstance(lt_in.get(k), dict) else {}
        v = num(f.get("score"), f"long_term.{k}.score")
        u = num(f.get("uncertainty", 1.5), f"long_term.{k}.uncertainty", 0, 5, allow_none=False)
        lt[k] = {"score": v, "uncertainty": u, "evidence": clean(f.get("evidence", "")), "source": clean(f.get("source", "")),
                 "contested": bool(f.get("contested"))}
        if v is None:
            lt_unknown.append(k)
        elif LT_FLAGS[k][0](v):
            lt_flags.append(LT_FLAGS[k][1])
    extra_cap = None
    pr = lt["problem_reality"]["score"]
    if pr is not None and pr <= PROBLEM_CAP[0]:
        extra_cap = PROBLEM_CAP[1]
    wr = lt["ai_wrapper_risk"]["score"]
    if wr is not None and wr >= WRAPPER_UA_CAP[0] and vals["unfair_advantage"] > WRAPPER_UA_CAP[1]:
        vals["unfair_advantage"] = WRAPPER_UA_CAP[1]
        rows = [(k, (WRAPPER_UA_CAP[1] if k == "unfair_advantage" else v), u,
                 (note + f" [capped at {WRAPPER_UA_CAP[1]:.0f}: AI-wrapper risk {wr:.1f}]" if k == "unfair_advantage" else note), src)
                for k, v, u, note, src in rows]
    lt_known = [(10 - lt[k]["score"]) if k == "ai_wrapper_risk" else lt[k]["score"] for k in LONG_TERM if lt[k]["score"] is not None]
    lt_score = round(sum(lt_known) / len(lt_known) * 10) if len(lt_known) >= 3 else None

    ev = data.get("evidence", {})

    def is_sourced(k):
        f = factors.get(k) or {}
        if k == "open_space" and is_unknown(f.get("score", "auto")):
            return derived_open is not None
        return bool(f.get("source")) and not str(f.get("evidence", "")).strip().lower().startswith("inferred")

    sourced = sum(1 for k in WEIGHTS if is_sourced(k))
    comp_unknown = sum(len([u for u in r["unknown"] if u in ("rating", "review_count", "momentum")]) for r in comps)
    checks = [
        ("competitors_scored>=5", len(scored) >= 5),
        ("reviews_read>=30", to_int(ev.get("reviews_read")) >= 30),
        ("source_types>=3", to_int(ev.get("source_types")) >= 3),
        ("no_unknown_factors", not unknown_factors),
        ("factors_sourced>=80%", sourced / len(WEIGHTS) >= 0.8),
        ("competitor_fields_unknown<=25%", comp_unknown / (3 * len(comps)) <= 0.25),
        ("every_competitor_sourced", all(r["source"] for r in comps)),
    ]
    points = sum(ok for _, ok in checks)
    conf = "high" if points >= 6 else "medium" if points >= 3 else "low"
    insufficient = len(unknown_factors) >= INSUFFICIENT_UNKNOWN
    if insufficient or len(contested) >= 3:
        conf = "low"
    # v2.3: high confidence needs at least one URL the verifier confirmed
    if conf == "high" and to_int(ev.get("urls")) > 0 and to_int(ev.get("verified_supported")) == 0:
        conf = "medium"
        checks.append(("verifier_confirmed>=1 (caps confidence at medium)", False))
    req = str(data.get("confidence_override", "")).lower()
    order = ["low", "medium", "high"]
    if req in order and order.index(req) < order.index(conf):
        conf = req
    lam = INSUFFICIENT_LAMBDA if insufficient else CONF_LAMBDA[conf]
    base = num(data.get("base_rate", DEFAULT_BASE_RATE), "base_rate", 0.0, 1.0, allow_none=False)

    comp, p = probability(vals, lam, base, extra_cap)
    rng = random.Random(MC_SEED)
    mean_unc = sum(uncs.values()) / len(uncs)
    draws = []
    for _ in range(MC_DRAWS):
        shock = rng.uniform(-COMMON_SHOCK * mean_unc, COMMON_SHOCK * mean_unc)
        dv = {k: min(10.0, max(0.0, rng.uniform(vals[k] - uncs[k], vals[k] + uncs[k]) + shock)) for k in WEIGHTS}
        dl = min(0.95, max(0.05, rng.uniform(lam - LAMBDA_JITTER, lam + LAMBDA_JITTER)))
        db = rng.uniform(base * (1 - BASE_JITTER), base * (1 + BASE_JITTER))
        draws.append(probability(dv, dl, db, extra_cap)[1])
    draws.sort()
    p10, p90 = draws[int(0.1 * MC_DRAWS)], draws[int(0.9 * MC_DRAWS)]
    caps_hit = [f"{f} <= {t} caps at {int(c * 100)} %" for f, t, c in CAPS if vals[f] <= t]
    if extra_cap is not None:
        caps_hit.append(f"problem_reality <= {PROBLEM_CAP[0]} caps at {int(PROBLEM_CAP[1] * 100)} %")

    sens = []
    for k in WEIGHTS:
        lo = dict(vals, **{k: max(0.0, vals[k] - uncs[k])})
        hi = dict(vals, **{k: min(10.0, vals[k] + uncs[k])})
        swing = probability(hi, lam, base, extra_cap)[1] - probability(lo, lam, base, extra_cap)[1]
        sens.append((k, round(swing, 4)))
    sens.sort(key=lambda t: -t[1])

    warnings = []
    unscored = [r["name"] for r in comps if r["threat"] is None]
    if derived_open is None and k_unknown_open(factors):
        warnings.append(f"INSUFFICIENT COMPETITIVE EVIDENCE: only {len(scored)} competitor(s) scored; open_space left unknown")
    elif unscored:
        warnings.append("closeness UNKNOWN (no judge score) for: " + ", ".join(unscored[:6]))
    gap_src = bool((factors.get("gap_severity") or {}).get("source"))
    if vals["open_space"] >= 7 and (vals["gap_severity"] <= 4 or not gap_src or "gap_severity" in unknown_factors):
        warnings.append("open space without validated demand: few competitors is not evidence of demand; validate pain/willingness to pay before calling the market attractive")
    panel = data.get("panel") or {}
    if panel.get("partial"):
        warnings.append(f"PARTIAL PANEL: {panel.get('judges')} of {panel.get('required')} judges; confidence forced low")
    if suggested_gap is not None and abs(vals["gap_severity"] - suggested_gap) > GAP_DRIFT_WARN:
        warnings.append(f"gap_severity {vals['gap_severity']:.1f} differs from review-derived {suggested_gap:.1f} by > {GAP_DRIFT_WARN}; justify in the report or adjust")
    if insufficient:
        warnings.append(f"{len(unknown_factors)} factors unknown: INSUFFICIENT EVIDENCE - present the % only as a placeholder prior, not a finding")
    for fl in lt_flags:
        warnings.append(f"{fl}: state it in the TL;DR and the Durability and scale section")
    if lt_unknown:
        warnings.append("LONG-TERM CHECK UNKNOWN: " + ", ".join(lt_unknown) + " (judges did not score them; say so in the report)")
    one_field = [r["name"] for r in comps[:3] if "threat-from-1-field" in r["unknown"]]
    if one_field:
        warnings.append("top-3 threat based on a single field for: " + ", ".join(one_field))

    gate = data.get("rule_compliance") or {}
    gate_status = str(gate.get("status") or "").upper() or {True: "PASS", False: "FAIL"}.get(as_bool(gate.get("pass")), "UNKNOWN")
    if gate_status not in ("PASS", "FAIL", "UNKNOWN"):
        gate_status = "UNKNOWN"

    hk = data.get("hackathon_fit") or {}
    crit = {n: c for n, c in (hk.get("criteria") or {}).items() if not is_unknown((c or {}).get("score"))}
    fit = None
    if crit:
        wts = {n: num(c.get("weight", 1), f"hackathon_fit.{n}.weight", 0, 100, allow_none=False) for n, c in crit.items()}
        tw = sum(wts.values())
        if tw <= 0:
            die("hackathon_fit weights sum to 0; give at least one criterion a positive weight")
        fit = round(sum(wts[n] * num(c.get("score"), f"hackathon_fit.{n}", allow_none=False)
                        for n, c in crit.items()) / tw * 10, 1)

    pct = lambda x: f"{round(x * 100)} %"
    f2 = lambda x: "unknown" if x is None else f"{x:.1f}"
    out = []
    head = f"**Chance to take the space: {pct(p)} (range {pct(p10)}-{pct(p90)}, confidence: {conf})**"
    if insufficient:
        head += " **INSUFFICIENT EVIDENCE**"
    out.append(head + "\n")
    out.append(f"Definition: {data.get('space_definition', 'UNDEFINED - set space_definition')}\n")
    out.append(f"Composite C = {comp:.3f}; raw logistic = {pct(logistic(comp))}; shrunk toward base rate {pct(base)} "
               f"with lambda = {lam} ({conf} confidence{', insufficient evidence' if insufficient else ''}); evidence points {points}/7 "
               f"(missing: {', '.join(n for n, ok in checks if not ok) or 'none'})."
               + (f" Caps applied: {'; '.join(caps_hit)}." if caps_hit else "") + "\n")
    out.append("| Factor | Score (0-10) | +/- | Weight | Contribution | Evidence | Source |")
    out.append("|---|---|---|---|---|---|---|")
    for k, v, u, note, src in rows:
        out.append(f"| {k} | {v:.1f} | {u:.1f} | {WEIGHTS[k]:.2f} | {WEIGHTS[k] * v / 10:.3f} | {note} | {src} |")
    out.append("")
    out.append("Sensitivity (change in % when the factor moves across its +/- range): "
               + "; ".join(f"{k} {round(s * 100)} pp" for k, s in sens[:3])
               + f". Most sensitive factor: {sens[0][0]}.\n")
    out.append(f"Derived open_space: {f2(derived_open)} (10 - mean threat of top-3 scored). "
               f"Review-derived gap_severity suggestion: {f2(suggested_gap)}.\n")
    out.append(f"Rule compliance: {gate_status} - {clean(gate.get('note', '') or 'not checked')}"
               + (" (UNKNOWN = not eligible for selection until checked)" if gate_status == "UNKNOWN" else "") + "\n")
    out.append("Note: model estimate from scored evidence; weights and base rate are stated assumptions, not calibrated against historical outcomes. Use as decision support, not as a statistical probability.\n")
    for w in warnings:
        out.append(f"WARNING: {w}\n")
    out.append("## Similar solutions, ranked by threat\n")
    out.append("| # | Solution | Type | Closeness | Satisfaction | Volume | Momentum | Reviews | Price | Threat | Gap | Top complaint | Source |")
    out.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for i, r in enumerate(comps, 1):
        nm = clean(r["name"]) + (" (contested)" if r["contested"] else "")
        out.append(f"| {i} | {nm} | {clean(r['type'])} | {'unknown' if r['closeness'] is None else format(r['closeness'], '.0f')} | {f2(r['satisfaction'])} | {f2(r['volume'])} | "
                   f"{f2(r['momentum'])} | {r['review_count'] if r['review_count'] is not None else 'unknown'} | {clean(r['price'])} | "
                   f"{f2(r['threat'])} | {f2(r['gap'])} | {clean(r['top_complaint'])} | {clean(r['source'])} |")
    unk = [f"{r['name']}: {', '.join(r['unknown'])}" for r in comps if r["unknown"]]
    if unk or unknown_factors:
        out.append("\nUnknowns: " + "; ".join(unk + [f"factor {k}" for k in unknown_factors]))
    out.append("\n## Durability and scale (long-term checks; not part of the 12-month %)\n")
    out.append(f"Long-term outlook: {'unknown (fewer than 3 checks scored)' if lt_score is None else f'{lt_score}/100'}"
               f" (mean of problem_reality, 10 - ai_wrapper_risk, scalability, durability_5y; not a probability)."
               + (f" Flags: {'; '.join(lt_flags)}." if lt_flags else " Flags: none.") + "\n")
    out.append("| Check | Question | Score (0-10) | +/- | Evidence | Source |\n|---|---|---|---|---|---|")
    qs = {"problem_reality": "Is this a real, paid-for problem?", "ai_wrapper_risk": "Is it just an AI layer/wrapper? (10 = thin wrapper)",
          "scalability": "Will it scale beyond the wedge?", "durability_5y": "Still valuable in 5 years of AI acceleration?"}
    for k in LONG_TERM:
        r = lt[k]
        out.append(f"| {k} | {qs[k]} | {f2(r['score'])}{' (contested)' if r['contested'] else ''} | {r['uncertainty']:.1f} | {r['evidence']} | {r['source']} |")
    if fit is not None:
        out.append(f"\n## Hackathon fit (not a probability): {fit}/100\n")
        out.append("| Criterion | Weight | Score | Note |\n|---|---|---|---|")
        for n, c in crit.items():
            out.append(f"| {n} | {c.get('weight', 1)} | {c.get('score')} | {clean(c.get('note', ''))} |")
    md = "\n".join(out) + "\n"
    if a.md:
        with open(a.md, "w", encoding="utf-8") as fh:
            fh.write(md)
        print(f"wrote {a.md}: chance {pct(p)} ({pct(p10)}-{pct(p90)}), confidence {conf}"
              + (" INSUFFICIENT EVIDENCE" if insufficient else ""))
    else:
        print(md)
    for w in warnings:
        sys.stderr.write("WARNING: " + w + "\n")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump({"idea": data.get("idea", ""), "chance": p, "p10": p10, "p90": p90, "confidence": conf,
                       "insufficient": insufficient, "composite": comp, "factors": vals, "uncertainty": uncs,
                       "sensitivity": dict(sens), "contested": contested, "evidence_points": points,
                       "competitors": comps, "hackathon_fit": fit, "rule_compliance": gate_status, "rule_pass": {"PASS": True, "FAIL": False}.get(gate_status), "partial_panel": bool(panel.get("partial")),
                       "buildability": vals["buildability"], "long_term": lt, "long_term_score": lt_score,
                       "long_term_flags": lt_flags, "long_term_unknown": lt_unknown, "warnings": warnings}, fh, indent=2)


if __name__ == "__main__":
    main()
