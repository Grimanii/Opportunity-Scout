#!/usr/bin/env python3
"""Combine independent judge files into scores.json (median + disagreement).

Usage:
    python3 panel.py <run_dir>

Reads <run_dir>/scores.base.json (from merge_evidence.py) and
<run_dir>/judges/*.json (schema in references/agent-contracts.md).
For each subjective field (competitor closeness/momentum/complaint_severity,
each space factor, each v2.3 long-term check, each hackathon criterion) takes the median across judges.
Factor uncertainty = max(median stated uncertainty, half the judge spread).
A spread >= 3 points marks the field 'contested'.

Fail-closed rules (v2.1):
  - quorum: full mode needs 3 valid judges, quick 2, compare 1 (else exit 5,
    unless --allow-partial, which marks the result PARTIAL and lowers confidence)
  - judge files are validated (scores 0-10, uncertainty 0-5, booleans); a number in
    text ("7/10") and yes/no words are read, anything else is dropped and reported
  - a competitor no judge scored keeps closeness null (UNKNOWN), never 0 and
    never the researcher's hint
  - rule compliance is PASS only if every judge passes every required check
    (challenge_match, new_work_only, other_rules); FAIL if any fails; else UNKNOWN
Writes <run_dir>/scores.json. Standard library only.
"""
import glob
import json
import os
import re
import statistics
import sys

sys.dont_write_bytecode = True  # keep the installed skill folder free of __pycache__
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import normalize as N  # noqa: E402

CONTESTED_SPREAD = 3.0
QUORUM = {"full": 3, "quick": 2, "compare": 1}
RULE_CHECKS = ("challenge_match", "new_work_only", "other_rules")


def key(name):
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


PROBLEMS = []


def as_bool(x):
    """JSON true/false, or strings like 'false', 'FAIL', 'no' -> bool; anything else -> None (external review)."""
    if isinstance(x, bool):
        return x
    s = str(x).strip().lower() if x is not None else ""
    if s in ("true", "pass", "passed", "yes", "ok", "1"):
        return True
    if s in ("false", "fail", "failed", "no", "0"):
        return False
    return None


def vals(xs, lo=0.0, hi=10.0, where=""):
    out = []
    for x in xs:
        if x is None or isinstance(x, bool) or str(x).strip().lower() in ("", "unknown", "null", "auto"):
            continue
        try:
            v = float(x)
        except (TypeError, ValueError):
            PROBLEMS.append(f"{where}: non-numeric value {x!r} dropped")
            continue
        if not lo <= v <= hi:
            PROBLEMS.append(f"{where}: value {v} outside [{lo}, {hi}] dropped")
            continue
        out.append(v)
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    allow_partial = "--allow-partial" in sys.argv
    if len(args) != 1 or "-h" in sys.argv or "--help" in sys.argv:
        print(__doc__)
        sys.exit(0 if ("-h" in sys.argv or "--help" in sys.argv) else 2)
    run = args[0]
    base = json.load(open(os.path.join(run, "scores.base.json"), encoding="utf-8"))
    judges = []
    for f in sorted(glob.glob(os.path.join(run, "judges", "*.json"))):
        try:
            j = json.load(open(f, encoding="utf-8"))
        except json.JSONDecodeError as e:
            PROBLEMS.append(f"{os.path.basename(f)}: invalid JSON ({e}); judge not counted")
            continue
        j = N.judge_doc(j, os.path.basename(f)[:-5])
        if j is None:
            PROBLEMS.append(f"{os.path.basename(f)}: not a judge object with 'factors'; judge not counted")
            continue
        judges.append(j)
    judges = [j for j in judges if isinstance(j, dict) and isinstance(j.get("factors"), dict)]
    empty = [j.get("judge", "?") for j in judges if not any(vals([(f or {}).get("score")]) for f in j["factors"].values() if isinstance(f, dict))]
    for e in empty:
        PROBLEMS.append(f"{e}: no scored factor; judge not counted toward quorum")
    judges = [j for j in judges if j.get("judge", "?") not in empty]
    mode = "full"
    bp = os.path.join(run, "brief.json")
    if os.path.exists(bp):
        mode = json.load(open(bp, encoding="utf-8")).get("mode", "full")
    need = QUORUM.get(mode, 3)
    partial = len(judges) < need
    if partial and not allow_partial:
        sys.stderr.write(f"panel.py error: {len(judges)} valid judge file(s), mode '{mode}' needs {need}. "
                         "Run the missing judges, or pass --allow-partial to mark the result PARTIAL.\n")
        sys.exit(5)

    notes = []
    known = {key(c["name"]) for c in base["competitors"]}
    for j in judges:
        stray = [x.get("name") for x in j.get("competitors", []) if isinstance(x, dict) and key(x.get("name")) not in known]
        if stray:
            notes.append(f"{j.get('judge', '?')}: competitor names not in competitors.json ignored: " + ", ".join(map(str, stray[:6])))
    for c in base["competitors"]:
        jc = [next((x for x in j.get("competitors", []) if isinstance(x, dict) and key(x.get("name")) == key(c["name"])), {}) for j in judges]
        for fld in ("closeness", "momentum", "complaint_severity"):
            v = vals((x.get(fld) for x in jc), where=f"{c['name']}.{fld}")
            if v:
                c[fld] = round(statistics.median(v), 1)
                if max(v) - min(v) >= CONTESTED_SPREAD:
                    c["contested"] = True
                    notes.append(f"{c['name']}.{fld} spread {min(v)}-{max(v)}")
        if not vals(x.get("closeness") for x in jc):
            c["closeness"] = None
            notes.append(f"{c['name']}: no judge scored closeness -> UNKNOWN (excluded from threat, not treated as no threat)")

    lt_base = base.setdefault("long_term", {})
    for k in ("problem_reality", "ai_wrapper_risk", "scalability", "durability_5y"):
        lt_base.setdefault(k, {"score": None, "uncertainty": 1.5, "evidence": "", "source": ""})
    groups = [("factors", k, f) for k, f in base["factors"].items()] + [("long_term", k, f) for k, f in lt_base.items()]
    for grp, k, f in groups:
        js = [x if isinstance(x, dict) else {} for x in ((j.get(grp) or {}).get(k, {}) for j in judges)]
        v = vals((x.get("score") for x in js), where=f"{grp} {k}")
        if not v:
            continue  # stays unknown (or auto for open_space)
        if len(v) < len(judges):
            notes.append(f"{grp} {k}: scored by {len(v)}/{len(judges)} judges (missing scores are not agreement)")
        med = statistics.median(v)
        spread = max(v) - min(v)
        stated = vals((x.get("uncertainty") for x in js), 0, 5, f"{grp} {k}.uncertainty")
        f["score"] = round(med, 1)
        f["uncertainty"] = round(max(statistics.median(stated) if stated else 1.5, spread / 2, 0.5), 1)
        closest = min((x for x in js if vals([x.get("score")])), key=lambda x: abs(float(x["score"]) - med))
        if len(v) == 1:
            f["uncertainty"] = max(f["uncertainty"], 2.0)
        f["evidence"] = closest.get("evidence", "")
        f["source"] = closest.get("source", "")
        f["judge_scores"] = v
        if spread >= CONTESTED_SPREAD:
            f["contested"] = True
            notes.append(f"{grp} {k} spread {min(v)}-{max(v)}")

    # Criteria matched case/space/underscore-insensitively so judge spelling cannot split one (external review).
    crit = (base.get("hackathon_fit") or {}).get("criteria") or {}
    display = {key(n): n for n in crit}
    for j in judges:
        for n in (j.get("hackathon_fit") or {}):
            if crit and key(n) not in display:  # brief fixed the criteria: a judge cannot add one (v2.3)
                notes.append(f"{j.get('judge', '?')}: hackathon criterion '{n}' not in brief ignored")
                continue
            display.setdefault(key(n), n)
    merged = {}
    for k, n in display.items():
        old_c = next((c for cn, c in crit.items() if key(cn) == k), None) or {"weight": 1, "score": None, "note": ""}
        entries = [e for j in judges for jn, e in (j.get("hackathon_fit") or {}).items() if key(jn) == k and isinstance(e, dict)]
        v = vals((e.get("score") for e in entries), where=f"hackathon_fit.{n}")
        c = dict(old_c)
        if v:
            c["score"] = round(statistics.median(v), 1)
            c["note"] = next((e.get("note") for e in entries if e.get("note")), "")
            if max(v) - min(v) >= CONTESTED_SPREAD:
                notes.append(f"hackathon criterion {n} spread {min(v)}-{max(v)}")
        merged[n] = c
    base.setdefault("hackathon_fit", {})["criteria"] = merged

    status, why = "PASS", []
    for j in judges:
        rc = j.get("rule_compliance")
        jid = j.get("judge", "?")
        if not isinstance(rc, dict):
            status = "UNKNOWN" if status != "FAIL" else status
            why.append(f"{jid}: no rule_compliance")
            continue
        checks = rc.get("checks") if isinstance(rc.get("checks"), dict) else {}
        for ck in RULE_CHECKS:
            val = as_bool(checks.get(ck))
            if val is False:
                status = "FAIL"
                why.append(f"{jid}: {ck} failed")
            elif val is not True and status != "FAIL":
                status = "UNKNOWN"
                why.append(f"{jid}: {ck} not checked")
        pv = as_bool(rc.get("pass"))
        if pv is False:
            status = "FAIL"
            why.append(f"{jid}: {rc.get('note', 'fail')}")
        elif pv is not True and status == "PASS":
            status = "UNKNOWN"
            why.append(f"{jid}: pass not a boolean")
    if not judges:
        status = "UNKNOWN"
    base["rule_compliance"] = {"status": status, "pass": True if status == "PASS" else False if status == "FAIL" else None,
                               "note": "; ".join(why) if why else "all judges passed all checks"}

    if partial:
        base["confidence_override"] = "low"
    base["panel"] = {"judges": len(judges), "required": need, "partial": partial, "contested": notes, "problems": PROBLEMS}
    out = os.path.join(run, "scores.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(base, fh, indent=2, ensure_ascii=False)
    print(f"wrote {out} from {len(judges)}/{need} judges" + (" PARTIAL" if partial else "") + f"; rules {status}")
    for pr in PROBLEMS + N.NOTES[:20]:
        print("INVALID:", pr)
    for n in notes:
        print(("CONTESTED: " if "spread" in n else "NOTE: ") + n)


if __name__ == "__main__":
    main()
