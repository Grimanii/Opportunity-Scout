#!/usr/bin/env python3
"""Regression self-test for the opportunity-scout scripts (fictional data only).

Usage: python3 selftest.py        exit 0 = all checks pass

Builds throwaway runs in a temp folder and checks the fail-closed behaviour:
product-level dedup, unique evidence counting, judge quorum, invalid judge
values, unknown closeness, open-space guard, tri-state rule gate, ranking,
and the report validator (structure, numbers, evidence URLs, verification).
Run it after any change to the scripts, and once before an event.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FAILS = []


def run(*args, ok=(0,)):
    p = subprocess.run([sys.executable, "-I", os.path.join(HERE, args[0]), *args[1:]], capture_output=True, text=True)
    if p.returncode not in ok:
        FAILS.append(f"{args[0]} exit {p.returncode}: {p.stderr.strip()[:200]}")
    return p


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        FAILS.append(name)


def w(path, obj):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh)


def judge(i, rule=True, close=True):
    j = {"judge": f"j{i}",
         "competitors": [{"name": n, "closeness": c, "momentum": 6, "complaint_severity": 6}
                         for n, c in (("App A", 8), ("App B", 6), ("Repo X", 5), ("Repo Y", 4))] if close else [],
         "factors": {"gap_severity": {"score": 6 + (i == 3), "uncertainty": 1, "evidence": "false alarms", "source": "https://apps.apple.com/us/app/a/id1"},
                     "distribution": {"score": 4, "uncertainty": 1.5, "evidence": "inferred", "source": ""},
                     "unfair_advantage": {"score": 4, "uncertainty": 1.5, "evidence": "inferred", "source": ""},
                     "buildability": {"score": 7, "uncertainty": 1, "evidence": "data exists", "source": "https://github.com/o/x"},
                     "switching_ease": {"score": 6, "uncertainty": 1.5, "evidence": "side by side", "source": "https://github.com/o/y"}},
         "hackathon_fit": {"works_on_real_data": {"score": 7}, "clarity": {"score": 8}}}
    if rule:
        j["rule_compliance"] = {"pass": True, "checks": {"challenge_match": True, "new_work_only": True, "other_rules": True}, "note": "ok"}
    return j


def make_run(root, mode="full"):
    r = run("new_run.py", "Fictional leak detection", "--mode", mode, "--root", root).stdout.strip()
    w(os.path.join(r, "evidence", "d.json"), {"agent": "d", "competitors": [
        {"name": "App A", "url": "https://apps.apple.com/us/app/a/id1", "closeness_hint": 8, "sources": ["https://apps.apple.com/us/app/a/id1"]},
        {"name": "App B", "url": "https://apps.apple.com/us/app/b/id2", "closeness_hint": 7, "sources": ["https://apps.apple.com/us/app/b/id2"]},
        {"name": "Repo X", "url": "https://github.com/o/x", "closeness_hint": 6, "sources": ["https://github.com/o/x"]},
        {"name": "Repo Y", "url": "https://github.com/o/y", "closeness_hint": 5, "sources": ["https://github.com/o/y"]},
        {"name": "Repo X", "url": "https://github.com/o/x/issues/2", "sources": []}]})
    w(os.path.join(r, "evidence", "r.json"), {"agent": "r", "reviews": [{"name": "App A", "review_source_url": "https://apps.apple.com/us/app/a/id1",
        "rating": "4,2", "rating_scale": 5, "review_count": "1,234", "reviews_read": 99,
        "complaints": [{"theme": "false alarms", "quote": "Too many false alarms.", "url": "https://apps.apple.com/us/app/a/id1", "relates_to_our_job": True},
                       {"theme": "false alarms", "quote": "Too many false alarms.", "url": "https://apps.apple.com/us/app/a/id1/", "relates_to_our_job": True}]}]})
    w(os.path.join(r, "evidence", "v.json"), {"agent": "v", "checks": [
        {"url": "https://github.com/o/y", "claim_or_quote": "x", "status": "contradicted"},
        {"url": "https://apps.apple.com/us/app/a/id1", "claim_or_quote": "Too many false alarms.", "status": "supported"}]})
    return r


def main():
    tmp = tempfile.mkdtemp(prefix="scout-selftest-")
    root = os.path.join(tmp, "runs")
    r = make_run(root)
    out = run("merge_evidence.py", r).stdout
    comps = json.load(open(os.path.join(r, "competitors.json")))["scored"]
    check("dedup keeps 2 App Store apps and 2 GitHub repos apart (4 competitors)", len(comps) == 4)
    base = json.load(open(os.path.join(r, "scores.base.json")))
    check("unique evidence: duplicate quote counted once; agent's claimed 99 not used", base["evidence"]["unique_quotes"] == 1 and base["evidence"]["reviews_read"] == 1)
    check("researcher closeness hint not used as score", all(c["closeness"] is None for c in base["competitors"]))
    check("verification status recorded", base["evidence"]["verified_failed"] == 1 and base["evidence"]["verified_supported"] == 1)

    w(os.path.join(r, "judges", "j1.json"), judge(1))
    p = run("panel.py", r, ok=(5,))
    check("quorum: full mode with 1 judge exits 5", p.returncode == 5)
    w(os.path.join(r, "judges", "j2.json"), judge(2))
    w(os.path.join(r, "judges", "j3.json"), judge(3, rule=False))
    run("panel.py", r)
    s = json.load(open(os.path.join(r, "scores.json")))
    check("rule gate: one judge without checks -> UNKNOWN", s["rule_compliance"]["status"] == "UNKNOWN")
    run("score.py", os.path.join(r, "scores.json"), "--json", os.path.join(r, "out.json"), "--md", os.path.join(r, "scores.md"))
    rk = run("rank_ideas.py", r).stdout
    check("rank: RULE UNKNOWN -> selection 0", "RULE UNKNOWN" in rk and "| 0.0 |" in rk)

    w(os.path.join(r, "judges", "j3.json"), judge(3))
    run("panel.py", r)
    run("score.py", os.path.join(r, "scores.json"), "--json", os.path.join(r, "out.json"), "--md", os.path.join(r, "scores.md"))
    o = json.load(open(os.path.join(r, "out.json")))
    check("rule gate: all checks true -> PASS", o["rule_compliance"] == "PASS")
    check("p10 <= chance <= p90", o["p10"] <= o["chance"] <= o["p90"])

    # open space must not become 10 when no judge scored competitors
    r2 = make_run(root, "quick")
    run("merge_evidence.py", r2)
    for i in (1, 2):
        j = judge(i, close=False)
        j["factors"]["buildability"]["score"] = 12      # invalid -> dropped
        j["factors"]["distribution"]["score"] = "high"  # invalid -> dropped
        w(os.path.join(r2, "judges", f"j{i}.json"), j)
    pr = run("panel.py", r2).stdout
    check("invalid judge values reported", "INVALID" in pr)
    sc = run("score.py", os.path.join(r2, "scores.json"), "--json", os.path.join(r2, "out.json")).stdout
    o2 = json.load(open(os.path.join(r2, "out.json")))
    check("no scored competitors -> open_space unknown (5), not 10", o2["factors"]["open_space"] == 5.0 and "INSUFFICIENT COMPETITIVE EVIDENCE" in sc)

    # validator
    md = open(os.path.join(r, "scores.md")).read()
    head = md.splitlines()[0]
    comp_tbl = md.split("## Similar solutions, ranked by threat")[1].split("\n## ")[0]
    pct = lambda x: round(x * 100)
    rep = f"""# Opportunity report: fictional

## TL;DR

- **Verdict:** Go-narrow - false alarms recur (inferred wording).
- **Chance to take the space:** {pct(o['chance'])} % (range {pct(o['p10'])}-{pct(o['p90'])} %), confidence: {o['confidence']} - foothold.
- **Rule check:** PASS
- **Long-term checks:** real problem unknown · AI-wrapper risk unknown · scale unknown · 5-year durability unknown (not scored in this fixture)

## What to do next

1. Build plan: `/scout-build` (10 min)

## Problem brief

| | |
|---|---|
| Problem | Leaks found late |

## Similar solutions (ranked by threat)
{comp_tbl}
## Top gaps

| # | Gap | Evidence | Sources | Who |
|---|---|---|---|---|
| 1 | False alarms | "Too many false alarms." | https://apps.apple.com/us/app/a/id1 | App A |

## Chance to take the space

{head}

## MVP wedge

- Alert triage on meter data.

## Demo script

1. Hook: false alarms every winter.

## Risks and pre-mortem

- API limits on stage.

## Kill criteria

- No data by hour 10.

## Unknowns

- Distribution: ask one operator.

## Durability and scale

- Not scored in this fixture: all four long-term checks are unknown.

## Sources

1. https://apps.apple.com/us/app/a/id1 2. https://apps.apple.com/us/app/b/id2 3. https://github.com/o/x 4. https://github.com/o/y 5. https://github.com/o/x/issues/2
"""
    rp = os.path.join(r, "report.md")
    open(rp, "w").write(rep)
    ev = os.path.join(r, "evidence", "sources.jsonl")
    v = run("validate_report.py", rp, "--scores", os.path.join(r, "out.json"), "--evidence", ev, ok=(0, 1))
    check("validator: good report passes", v.returncode == 0)
    if v.returncode:
        print(v.stdout)
    open(rp, "w").write(rep.replace("| App A |\n", "| App A |\n| 2 | Invented | x | https://invented.example.org/a | none |\n"))
    v = run("validate_report.py", rp, "--scores", os.path.join(r, "out.json"), "--evidence", ev, ok=(0, 1))
    check("validator: URL not in evidence log fails", v.returncode == 1 and "not in evidence log" in v.stdout)
    open(rp, "w").write(rep.replace("| App A |\n", "| App A |\n| 2 | Refuted | x | https://github.com/o/y | Repo Y |\n"))
    v = run("validate_report.py", rp, "--scores", os.path.join(r, "out.json"), "--evidence", ev, ok=(0, 1))
    check("validator: failed-verification URL used as gap evidence fails", v.returncode == 1 and "failed verification" in v.stdout)
    open(rp, "w").write(rep.replace(f"{pct(o['p10'])}-{pct(o['p90'])} %", f"{pct(o['p90'])}-{pct(o['p10'])} %"))
    v = run("validate_report.py", rp, "--scores", os.path.join(r, "out.json"), ok=(0, 1))
    check("validator: inverted range fails", v.returncode == 1 and "inverted" in v.stdout)
    empty = "\n".join(l for l in rep.splitlines() if l.startswith("#"))
    open(rp, "w").write(empty)
    v = run("validate_report.py", rp, ok=(0, 1))
    check("validator: headings-only report fails", v.returncode == 1)

    print(f"\n{'ALL PASS' if not FAILS else 'FAILED: ' + str(len(FAILS))}" + ("" if not FAILS else f"  (files kept for debugging: {tmp})"))
    if not FAILS:
        shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
