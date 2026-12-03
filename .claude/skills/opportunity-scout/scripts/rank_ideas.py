#!/usr/bin/env python3
"""Rank several scored ideas for a hackathon decision.

Usage:
    python3 rank_ideas.py <run_dir_or_out.json> [...] [--w-fit 0.6] [--md ranking.md]

Each input is a run folder containing out.json (from score.py --json) or the
out.json path itself. Selection score (0-100) =
    gate x (w_fit x hackathon_fit/100 + w_chance x chance/0.90 + w_long x long_term/100) x 100
with defaults w_fit 0.5, w_long 0.2 and w_chance = 1 - w_fit - w_long (0.3)
where gate = 1 only if rule compliance is PASS (FAIL and UNKNOWN = 0: fail-closed).
A second, risk-adjusted score uses p10 instead of the central chance and
multiplies by a confidence factor (high 1.0, medium 0.85, low 0.6); ideas with
low confidence, insufficient evidence or a partial judge panel are flagged as
not reliably comparable. Ideas without a hackathon fit use the market chance
alone and are flagged. Ties break on buildability.
The Long-term column (v2.3) is the mean of the four long-term checks (real problem,
10 - AI-wrapper risk, scale, 5-year durability). It enters the selection score with
weight w_long (default 0.2; --w-long 0 restores the v2.2 formula), so a thin AI
wrapper cannot top the ranking on demo appeal alone. An idea without a long-term
score is scored without that term (weights renormalised) and flagged. The selection score is a decision aid, not a probability.
Standard library only.
"""
import argparse
import json
import os
import sys

CONF = {"high": 1.0, "medium": 0.85, "low": 0.6}


def load(p):
    f = os.path.join(p, "out.json") if os.path.isdir(p) else p
    try:
        d = json.load(open(f, encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        sys.exit(f"cannot read {f}: {e}")
    d["_path"] = os.path.dirname(f) or "."
    return d


def _num(x):
    if isinstance(x, bool):
        return None
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def selection(d, w_fit=0.5, w_long=0.2):
    """(selection score, risk-adjusted score, flags) for one out.json dict."""
    w_ch = 1 - w_fit - w_long
    rc = d.get("rule_compliance")
    if isinstance(rc, str):
        rc = {"false": "FAIL", "fail": "FAIL", "no": "FAIL", "true": "PASS", "pass": "PASS"}.get(rc.strip().lower(), rc.strip().upper())
    else:
        rc = {True: "PASS", False: "FAIL"}[rc] if isinstance(rc, bool) else "UNKNOWN"
    fit = _num(d.get("hackathon_fit"))
    gate = 1 if rc == "PASS" else 0
    lt = _num(d.get("long_term_score"))

    def mix(ch):
        parts = [(w_ch, ch)]
        if fit is not None:
            parts.append((w_fit, fit / 100))
        if lt is not None:
            parts.append((w_long, lt / 100))
        tw = sum(w for w, _ in parts)
        return sum(w * v for w, v in parts) / tw if tw else ch
    ch = _num(d.get("chance")) or 0.0
    p10 = _num(d.get("p10"))
    score = gate * mix(ch / 0.90) * 100
    risk = gate * mix((ch if p10 is None else p10) / 0.90) * CONF.get(d.get("confidence") if isinstance(d.get("confidence"), str) else None, 0.6) * 100
    flags = []
    if rc == "FAIL":
        flags.append("RULE FAIL")
    elif rc != "PASS":
        flags.append("RULE UNKNOWN: not eligible until checked")
    if d.get("confidence") == "low" or d.get("insufficient") or d.get("partial_panel"):
        flags.append("not reliably comparable")
    if d.get("partial_panel"):
        flags.append("partial panel")
    if fit is None:
        flags.append("no hackathon fit")
    if d.get("insufficient"):
        flags.append("insufficient evidence")
    for fl in d.get("long_term_flags") or []:
        flags.append(fl)
    if lt is None and w_long > 0:
        flags.append("no long-term score: ranked without it")
    if d.get("long_term_unknown"):
        flags.append("long-term unknown: " + ",".join(d["long_term_unknown"]))
    if d.get("contested"):
        flags.append("contested: " + ",".join(d["contested"]))
    return round(score, 1), round(risk, 1), flags


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--w-fit", type=float, default=0.5, help="weight of hackathon fit (0-1)")
    ap.add_argument("--w-long", type=float, default=0.2, help="weight of the long-term outlook (0-1); 0 = v2.2 formula")
    ap.add_argument("--md")
    a = ap.parse_args()
    if not (0 <= a.w_fit <= 1 and 0 <= a.w_long <= 1 and a.w_fit + a.w_long <= 1):
        sys.exit("--w-fit and --w-long must be in [0, 1] and sum to at most 1")
    w_ch = 1 - a.w_fit - a.w_long
    rows = []
    for p in a.inputs:
        d = load(p)
        score, risk, flags = selection(d, a.w_fit, a.w_long)
        rows.append((score, d.get("buildability", 0), d, flags, risk))
    mixed = any(r[2].get("hackathon_fit") is None for r in rows) and any(r[2].get("hackathon_fit") is not None for r in rows)
    rows.sort(key=lambda r: ((mixed and r[2].get("hackathon_fit") is None), -r[0], -r[1]))  # v2.3: no-fit ideas are not ranked above scored ones
    pct = lambda x: f"{round(x * 100)} %"
    out = [f"## Idea ranking (selection score = {a.w_fit:.0%} hackathon fit + {w_ch:.0%} market chance + {a.w_long:.0%} long-term outlook, gated by rules)\n",
           "| # | Idea | Selection | Risk-adjusted | Hackathon fit | Chance (p10-p90) | Confidence | Long-term | Buildability | Flags | Run |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, (s, b, d, flags, risk) in enumerate(rows, 1):
        fit = "n/a" if d.get("hackathon_fit") is None else f"{d['hackathon_fit']}/100"
        out.append(f"| {i} | {str(d.get('idea', '?')).replace('|', '/')} | {s} | {risk} | {fit} | {pct(d['chance'])} ({pct(d['p10'])}-{pct(d['p90'])}) | "
                   f"{d['confidence']} | {'n/a' if d.get('long_term_score') is None else str(d['long_term_score']) + '/100'} | {b:.1f} | {'; '.join(flags) or '-'} | {d['_path']} |")
    by_risk = sorted(rows, key=lambda r: -r[4])
    if len(rows) > 1 and by_risk[0][2] is not rows[0][2]:
        out.append(f"\nRisk-adjusted order differs: '{by_risk[0][2].get('idea')}' leads when uncertainty is penalised. Decide which you are optimising for.")
    if len(rows) > 1 and rows[0][0] > 0 and rows[0][0] - rows[1][0] < 5:
        out.append("\nTop two are within 5 points: treat as a tie and decide on team energy, data access and demo wow.")
    md = "\n".join(out) + "\n"
    if a.md:
        open(a.md, "w", encoding="utf-8").write(md)
    print(md)


if __name__ == "__main__":
    main()
