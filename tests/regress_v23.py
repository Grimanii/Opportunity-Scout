#!/usr/bin/env python3
"""v2.3 regression tests: long-term checks (real problem, AI wrapper, scale, 5-year
durability) and the fixes from the v2.2 code audit. Fictional data only.

Usage: python3 tests/regress_v23.py <kit-root>      (exit 0 = all pass)
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
S = os.path.join(ROOT, ".claude/skills/opportunity-scout/scripts")
T = tempfile.mkdtemp(prefix="osk23-")
RESULTS = []


def check(name, ok, info=""):
    RESULTS.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (f"  [{info}]" if info and not ok else ""))


def run(*args):
    p = subprocess.run([sys.executable, "-I", *args], capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def wj(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(obj, open(path, "w"), indent=1)


def env(agent, **payload):
    return dict({"agent": agent, "role": "x", "blocked": [], "search_queries": [], "notes": ""}, **payload)


# ---- score.py count(): no recursion, no 2.5 -> 25 ----
sys.path.insert(0, S)
sys.argv = ["x"]
import score  # noqa: E402

try:
    check("count: '1,234,567' -> 1234567 (no RecursionError)", score.count("1,234,567", "t") == 1234567)
    check("count: '1.234.567 ratings' -> 1234567", score.count("1.234.567 ratings", "t") == 1234567)
except RecursionError:
    check("count: thousands separators do not recurse", False, "RecursionError")
check("count: '2.5' is not 25", score.count("2.5", "t") is None)
check("count: '28.5k' -> 28500, '1 234' -> 1234, '12+' -> 12",
      (score.count("28.5k", "t"), score.count("1 234", "t"), score.count("12+", "t")) == (28500, 1234, 12))


# ---- merge: dedup + review source selection ----
def mk_run(name, docs, mode="compare"):
    r = os.path.join(T, name)
    wj(os.path.join(r, "brief.json"), {"idea": name, "mode": mode, "hackathon_criteria": {}})
    for k, d in docs.items():
        wj(os.path.join(r, "evidence", k + ".json"), d)
    os.makedirs(os.path.join(r, "judges"), exist_ok=True)
    return r


r1 = mk_run("dedup", {"d": env("d", competitors=[
    {"name": "Notion", "url": "https://notion.so", "sources": ["https://notion.so"]},
    {"name": "Notion", "url": "https://www.notion.com/product", "sources": ["https://www.notion.com/product"]},
    {"name": "Jira", "url": "https://www.atlassian.com/software/jira", "sources": ["https://www.atlassian.com/software/jira"]},
    {"name": "Confluence", "url": "https://www.atlassian.com/software/confluence", "sources": ["https://www.atlassian.com/software/confluence"]},
    {"name": "Acme Heartbeat (BRF offering)", "url": "https://acme-energy.se/b2b/brf", "sources": ["https://acme-energy.se/b2b/brf"]},
    {"name": "Acme° Heartbeat for BRF", "url": "https://www.acme-energy.se/b2b/brf/", "sources": ["https://acme-energy.se/b2b/brf"]},
    {"name": "App A", "url": "https://apps.apple.com/us/app/a/id1", "sources": ["https://apps.apple.com/us/app/a/id1"]},
    {"name": "App B", "url": "https://apps.apple.com/us/app/b/id2", "sources": ["https://apps.apple.com/us/app/b/id2"]}]),
    "r": env("r", reviews=[
        {"name": "Jira", "review_source_url": "https://www.g2.com/products/jira/reviews", "rating": 4.6, "review_count": 6000},
        {"name": "Jira", "review_source_url": "https://www.capterra.com/p/1/Jira/reviews", "rating": 3.1, "review_count": 12},
        {"name": "Confluence", "review_source_url": "https://www.trustpilot.com/review/confluence", "rating": 8.2, "rating_scale": 10, "rating_min": 0, "review_count": 300},
        {"name": "Confluence", "review_source_url": "https://apps.apple.com/us/app/c/id3", "rating": "unknown", "review_count": "unknown"}])})
rc, o, e = run(os.path.join(S, "merge_evidence.py"), r1)
comps = json.load(open(os.path.join(r1, "competitors.json")))["scored"]
names = sorted(c["name"] for c in comps)
check("merge: Notion on notion.so + notion.com is one row", names.count("Notion") == 1, names)
check("merge: Jira and Confluence on atlassian.com stay two rows", "Jira" in names and "Confluence" in names, names)
check("merge: same vendor page under two names is one row (live-run regression)", sum(1 for n in names if n.startswith("Acme")) == 1, names)
check("merge: 2 App Store apps stay apart", "App A" in names and "App B" in names, names)
jira = next(c for c in comps if c["name"] == "Jira")
check("merge: review source with most reviews wins (G2 6000, not Capterra 12)", jira.get("review_count") == 6000 and jira.get("rating") == 4.6, jira)
conf = next(c for c in comps if c["name"] == "Confluence")
check("merge: 0-10 Trustpilot scale not reset by a later 'unknown' entry", conf.get("rating_scale") == 10 and conf.get("rating") == 8.2, conf)

# verifier prefix matching tolerant to quotes/whitespace/ellipsis
q = "This tool keeps flagging normal night-time use as a leak which wastes hours of our time every single week honestly"
r2 = mk_run("verify", {
    "p": env("p", pains=[{"pain": "x", "quotes": [{"quote": q, "url": "https://forum.example.org/t/1"}]}]),
    "v": env("v", checks=[{"url": "https://forum.example.org/t/1", "claim_or_quote": '"' + q[:79] + ' …"', "status": "not-found"}])})
run(os.path.join(S, "merge_evidence.py"), r2)
ev = json.load(open(os.path.join(r2, "scores.base.json")))["evidence"]
check("merge: verifier rejection matches despite quotes/ellipsis/80-char cut", ev.get("unique_quotes") == 0, ev.get("unique_quotes"))


# ---- full pipeline with long-term checks ----
def judge(jid, lt, ua=6, gap=6):
    f = lambda s, u=1.0: {"score": s, "uncertainty": u, "evidence": "fixture", "source": "https://github.com/o/x"}
    return {"judge": jid,
            "competitors": [{"name": n, "closeness": 6, "momentum": 5, "complaint_severity": 5, "reason": "x"} for n in ("Repo X", "Repo Y", "Repo Z", "Repo W", "Repo V")],
            "factors": {"gap_severity": f(gap), "distribution": f(6), "unfair_advantage": f(ua), "buildability": f(7), "switching_ease": f(6), "open_space": {"score": "auto"}},
            "long_term": {k: {"score": v, "uncertainty": 1, "evidence": "fixture", "source": "https://github.com/o/x"} for k, v in lt.items()},
            "hackathon_fit": {"clarity": {"score": 7, "note": ""}},
            "rule_compliance": {"pass": True, "checks": {"challenge_match": True, "new_work_only": True, "other_rules": True}}}


def pipeline(name, lt, judges=None, **kw):
    comps = [{"name": n, "url": f"https://github.com/o/{n[-1].lower()}", "type": "open-source", "sources": [f"https://github.com/o/{n[-1].lower()}"]}
             for n in ("Repo X", "Repo Y", "Repo Z", "Repo W", "Repo V")]
    r = mk_run(name, {"d": env("d", competitors=comps)}, mode="compare")
    for j in (judges or [judge("j1", lt, **kw)]):
        wj(os.path.join(r, "judges", j["judge"] + ".json"), j)
    run(os.path.join(S, "merge_evidence.py"), r)
    rc_p, op, ep = run(os.path.join(S, "panel.py"), r)
    rc_s, os_, es = run(os.path.join(S, "score.py"), os.path.join(r, "scores.json"), "--md", os.path.join(r, "scores.md"), "--json", os.path.join(r, "out.json"))
    out = json.load(open(os.path.join(r, "out.json"))) if rc_s == 0 else {}
    return r, out, (rc_p, op + ep, rc_s, os_ + es)


good_lt = {"problem_reality": 7, "ai_wrapper_risk": 3, "scalability": 6, "durability_5y": 7}
r3, o3, _ = pipeline("lt-good", good_lt)
check("long_term: scored checks reach out.json", o3.get("long_term", {}).get("scalability", {}).get("score") == 6, o3.get("long_term"))
check("long_term: no flags for a healthy idea", o3.get("long_term_flags") == [], o3.get("long_term_flags"))
check("long_term: outlook score = mean(7, 10-3, 6, 7) x 10 = 68", o3.get("long_term_score") == 68, o3.get("long_term_score"))
check("gap-drift suggestion = closeness-weighted severity (5.0, not 3.0)", "Review-derived gap_severity suggestion: 5.0" in open(os.path.join(r3, "scores.md")).read())

r4, o4, _ = pipeline("lt-bad", {"problem_reality": 2, "ai_wrapper_risk": 8, "scalability": 2, "durability_5y": 2}, ua=8, gap=8)
check("long_term: all four flags raised", sorted(o4.get("long_term_flags", [])) == sorted(["NOT A VALIDATED PROBLEM", "AI-WRAPPER RISK", "SCALE RISK", "5-YEAR DURABILITY RISK"]), o4.get("long_term_flags"))
check("long_term: problem_reality <= 3 caps chance at 15 % (central and p90)", o4.get("chance", 1) <= 0.15 and o4.get("p90", 1) <= 0.15, (o4.get("chance"), o4.get("p90")))
check("long_term: AI-wrapper risk caps unfair_advantage at 4", o4.get("factors", {}).get("unfair_advantage") == 4.0, o4.get("factors"))

r5, o5, _ = pipeline("lt-missing", {})
check("long_term: unscored checks are reported unknown, not guessed", sorted(o5.get("long_term_unknown", [])) == sorted(good_lt), o5.get("long_term_unknown"))

# panel: a judge with no scored factor does not count toward quorum
emptyj = {"judge": "j2", "factors": {"gap_severity": {}}, "competitors": []}
r6 = mk_run("quorum", {"d": env("d", competitors=[{"name": "Repo X", "url": "https://github.com/o/x", "sources": ["https://github.com/o/x"]}])}, mode="quick")
wj(os.path.join(r6, "judges", "j1.json"), judge("j1", good_lt))
wj(os.path.join(r6, "judges", "j2.json"), emptyj)
run(os.path.join(S, "merge_evidence.py"), r6)
rc, o, e = run(os.path.join(S, "panel.py"), r6)
check("panel: empty-factors judge not counted (quick needs 2 -> exit 5)", rc == 5, (rc, o, e))


# ---- validator ----
def report(o, tldr_extra="", chance_line=None, rule="PASS", lt_line=None, sources=None):
    p = lambda x: round(x * 100)
    chance_line = chance_line or f"{p(o['chance'])} % (range {p(o['p10'])}-{p(o['p90'])} %), confidence: {o['confidence']}"
    lt_line = lt_line if lt_line is not None else "- **Long-term checks:** real problem 7/10 · AI-wrapper risk 3/10 · scale 6/10 · 5-year durability 7/10 - no flags"
    srcs = sources or ["https://github.com/o/x", "https://github.com/o/y", "https://github.com/o/z", "https://github.com/o/w", "https://github.com/o/v"]
    return f"""# Opportunity report: fixture

## TL;DR

- **Verdict:** Go-narrow - fixture (inferred).
- **Chance to take the space:** {chance_line} - foothold.
- **Rule check:** {rule}
{lt_line}
{tldr_extra}

## What to do next

1. Build plan: `/scout-build` (10 min)

## Problem brief

| | |
|---|---|
| Problem | Fixture problem |

## Similar solutions (ranked by threat)

| # | Solution | Source |
|---|---|---|
| 1 | Repo X | https://github.com/o/x |

## Top gaps

| # | Gap | Sources |
|---|---|---|
| 1 | Slow setup | https://github.com/o/x |

## Chance to take the space

See TL;DR.

## Durability and scale

Fixture answers to all four questions.

## MVP wedge

- One wedge.

## Demo script

1. Hook.

## Risks and pre-mortem

- Risk one.

## Kill criteria

- Kill one.

## Unknowns

- Unknown one.

## Sources

""" + "\n".join(f"{i}. {u}" for i, u in enumerate(srcs, 1)) + "\n"


def vcase(name, text, outp, evidence=True):
    rp = os.path.join(T, name + ".md")
    open(rp, "w").write(text)
    args = [os.path.join(S, "validate_report.py"), rp, "--scores", outp]
    if evidence:
        args += ["--evidence", os.path.join(os.path.dirname(outp), "evidence", "sources.jsonl")]
    return run(*args)


o3p = os.path.join(r3, "out.json")
rc, o, e = vcase("v-good", report(o3), o3p)
check("validator: good v2.3 report passes", rc == 0, o[-400:])
rc, o, e = vcase("v-nolt", report(o3, lt_line=""), o3p)
check("validator: TL;DR without the long-term line fails", rc == 1 and "long-term" in o, o[-300:])
o4p = os.path.join(r4, "out.json")
rc, o, e = vcase("v-flag", report(o4), o4p)
check("validator: long-term flags missing from TL;DR fail", rc == 1 and "AI-WRAPPER RISK" in o, o[-300:])
p = lambda x: round(x * 100)
wrong_central = 50 if abs(p(o3["chance"]) - 50) > 2 else 70
rc, o, e = vcase("v-endpoint", report(o3, chance_line=f"{wrong_central} % (range {p(o3['p10'])} %-{p(o3['p90'])} %), confidence: {o3['confidence']}"), o3p)
check("validator: a range endpoint cannot stand in for the central %", rc == 1, o[-300:])
rc, o, e = vcase("v-body", report(o3, tldr_extra="") .replace("See TL;DR.", "We estimate 78 % (range 70-88 %)."), o3p)
check("validator: a wrong '% (range)' outside the TL;DR fails", rc == 1 and "does not match" in o, o[-300:])
rc, o, e = vcase("v-src", report(o3, sources=["https://github.com/o/x", "https://made-up.example.net/a", "https://made-up.example.net/b", "https://made-up.example.net/c", "https://made-up.example.net/d"]), o3p)
check("validator: invented URLs under Sources are errors", rc == 1 and "not in evidence log" in o, o[-300:])
rc, o, e = vcase("v-rule", report(o3, rule="UNKNOWN"), o3p)
check("validator: rule line must match out.json (PASS vs 'UNKNOWN')", rc == 1 and "rule compliance" in o, o[-300:])
rc, o, e = vcase("v-conf", report(o3, chance_line=f"{p(o3['chance'])} % (range {p(o3['p10'])}-{p(o3['p90'])} %), {o3['confidence']} confidence"), o3p)
check("validator: 'medium confidence' word order accepted", rc == 0, o[-300:])
rc, o, e = vcase("v-todo", report(o3, tldr_extra="- Nota: todo el análisis es preliminar."), o3p)
check("validator: Spanish 'todo' is not a placeholder", rc == 0, o[-300:])

# ---- rank: long-term outlook enters the selection score ----
base = {"chance": 0.17, "p10": 0.12, "p90": 0.24, "confidence": "medium", "rule_compliance": "PASS", "buildability": 6.0}
wrap = dict(base, idea="thin wrapper", hackathon_fit=62.0, long_term_score=25, long_term_flags=["AI-WRAPPER RISK"])
dur = dict(base, idea="durable tool", hackathon_fit=58.0, long_term_score=70, long_term_flags=[])
nolt = dict(base, idea="no long-term", hackathon_fit=58.0)
for n, d in (("wrap", wrap), ("dur", dur), ("nolt", nolt)):
    wj(os.path.join(T, "rk", n, "out.json"), d)
rc, o, e = run(os.path.join(S, "rank_ideas.py"), os.path.join(T, "rk/wrap"), os.path.join(T, "rk/dur"))
rows = [l for l in o.splitlines() if l.startswith("| 1 |")]
check("rank: durable idea beats a flagged wrapper with slightly higher fit", rc == 0 and rows and "durable tool" in rows[0], o[-400:])
rc, o, e = run(os.path.join(S, "rank_ideas.py"), os.path.join(T, "rk/wrap"), os.path.join(T, "rk/dur"), "--w-long", "0")
rows = [l for l in o.splitlines() if l.startswith("| 1 |")]
check("rank: --w-long 0 restores the fit-led v2.2 order", rc == 0 and rows and "thin wrapper" in rows[0], o[-400:])
rc, o, e = run(os.path.join(S, "rank_ideas.py"), os.path.join(T, "rk/nolt"), os.path.join(T, "rk/dur"))
check("rank: missing long-term score is flagged, not treated as 0", rc == 0 and "no long-term score" in o, o[-400:])
rc, o, e = run(os.path.join(S, "rank_ideas.py"), os.path.join(T, "rk/dur"), "--w-fit", "0.9", "--w-long", "0.3")
check("rank: weights summing above 1 are rejected", rc != 0, o[-200:] + e[-200:])

print(f"\n{sum(RESULTS)}/{len(RESULTS)} passed" + ("" if all(RESULTS) else f"  (files kept for debugging: {T})"))
if all(RESULTS):
    shutil.rmtree(T, ignore_errors=True)
sys.exit(0 if all(RESULTS) else 1)
