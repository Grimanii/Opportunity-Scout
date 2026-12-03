#!/usr/bin/env python3
"""v2.4 regression tests: plain-language chat rules, welcome-first docs and the visual
report page (render_report.py). Fictional data only.

Usage: python3 tests/regress_v24.py <kit-root>      (exit 0 = all pass)
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
SK = os.path.join(ROOT, ".claude/skills/opportunity-scout")
S = os.path.join(SK, "scripts")
T = tempfile.mkdtemp(prefix="osk24-")
RESULTS = []


def check(name, ok, info=""):
    RESULTS.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + (f"  [{info}]" if info and not ok else ""))


def run(*args):
    p = subprocess.run([sys.executable, "-I", *args], capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def wj(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f)


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


# ---- fixture 1: the worked example, scored by score.py ----
r1 = os.path.join(T, "r1")
os.makedirs(r1)
shutil.copy(os.path.join(SK, "examples/sample-scores.json"), os.path.join(r1, "scores.json"))
rc, o, e = run(os.path.join(S, "score.py"), os.path.join(r1, "scores.json"), "--json", os.path.join(r1, "out.json"))
check("fixture: score.py scores the worked example", rc == 0 and os.path.exists(os.path.join(r1, "out.json")), e[-300:])
shutil.copy(os.path.join(SK, "examples/sample-output.md"), os.path.join(r1, "report.md"))
wj(os.path.join(r1, "brief.json"), {"idea": "Sample idea one", "mode": "full", "created": "2026-12-03T10:00"})

rc, o, e = run(os.path.join(S, "render_report.py"), r1)
h1 = read(os.path.join(r1, "report.html")) if os.path.exists(os.path.join(r1, "report.html")) else ""
check("render: one run writes <RUN>/report.html", rc == 0 and h1.startswith("<!doctype html>"), e[-300:])
out1 = json.load(open(os.path.join(r1, "out.json")))
check("render: page shows the scripted central chance", f"{round(out1['chance'] * 100)} %" in h1)
check("render: page shows the four big questions", all(q in h1 for q in ("Is this a real problem?", "Is it just an AI wrapper?", "Will it scale?", "Still valuable in 5 years?")))
check("render: page has no scripts at all", "<script" not in h1.lower())
check("render: light and dark themes are defined", "prefers-color-scheme:dark" in h1 and ':root[data-theme="dark"]' in h1)
check("render: plain-language verdict shown", any(w in h1 for w in ("Build it", "Build a narrower version", "Change direction", "Drop it")))
check("render: glossary explains the numbers", "How to read this page" in h1 and "not a guarantee" in h1)

# ---- fixture 2: hostile text and no report.md (compare-style run) ----
r2 = os.path.join(T, "r2")
o2 = dict(out1)
o2["idea"] = "Second <b>idea</b>"
o2["competitors"] = [{"name": "<script>alert(1)</script>", "type": "direct", "threat": 5, "source": "javascript:alert(1)",
                      "top_complaint": "<img src=x onerror=alert(1)>"}]
o2["long_term"] = {"ai_wrapper_risk": {"score": 8, "evidence": "Skeptic wrapper_test: only a prompt remains. Flag AI-WRAPPER RISK.", "source": "https://example.org/x"}}
wj(os.path.join(r2, "out.json"), o2)
wj(os.path.join(r2, "evidence/skeptic.json"), {"kill_arguments": [{"argument": "Incumbent ships it free", "evidence_url": "https://example.org/k", "strength": "strong"}]})
rc, o, e = run(os.path.join(S, "render_report.py"), r2)
h2 = read(os.path.join(r2, "report.html")) if os.path.exists(os.path.join(r2, "report.html")) else ""
check("render: works without report.md (compare run)", rc == 0 and "Quick comparison only" in h2, e[-300:])
check("render: run text is escaped, never markup", "<script>alert" not in h2 and "&lt;script&gt;" in h2 and "<img src=x" not in h2)
check("render: only http(s) links are kept", "javascript:" not in h2.split("<style>")[0] + h2.split("</style>")[-1])
check("render: internal judge tokens are cleaned up", "wrapper_test" not in h2 and "Flag AI-WRAPPER RISK." not in h2 and "only a prompt remains" in h2)
check("render: skeptic kill arguments shown when no report", "Incumbent ships it free" in h2)

# ---- overview of several runs ----
ov = os.path.join(T, "overview.html")
rc, o, e = run(os.path.join(S, "render_report.py"), r1, r2, "--out", ov, "--title", "Test ideas")
hv = read(ov) if os.path.exists(ov) else ""
check("render: several runs give one ranking page", rc == 0 and "<title>Test ideas</title>" in hv and hv.count('<article class="idea"') == 2, e[-300:])
check("render: ranking uses the same formula as rank_ideas.py", "hackathon fit (50 %)" in hv)

# ---- artifact fragment ----
fa = os.path.join(T, "frag.html")
rc, o, e = run(os.path.join(S, "render_report.py"), r1, "--artifact", "--out", fa)
hf = read(fa) if os.path.exists(fa) else ""
check("render: --artifact writes page content only", rc == 0 and hf.startswith('<meta name="claude:viewport-fit-sides"') and "<html" not in hf and "<body" not in hf and "<title>" in hf)

# ---- failure mode ----
os.makedirs(os.path.join(T, "empty"), exist_ok=True)
rc, o, e = run(os.path.join(S, "render_report.py"), os.path.join(T, "empty"))
check("render: missing out.json stops with a clear message", rc != 0 and "out.json" in (o + e))

# ---- junk out.json never crashes the page ----
import random
random.seed(24)
J = [None, "x", 5, -3, 1e9, [], {}, [1, "a"], {"a": 1}, "<b>", True]
tbs = 0
for i in range(40):
    r = os.path.join(T, "junk", str(i))
    o = {"chance": random.choice([0.2, 0.0, 1.0, "0.3"]), "p10": random.choice(J), "p90": random.choice(J)}
    for k in ("factors", "sensitivity", "competitors", "long_term", "long_term_flags", "confidence", "hackathon_fit", "rule_compliance", "idea", "long_term_score"):
        o[k] = random.choice(J)
    wj(os.path.join(r, "out.json"), o)
    wj(os.path.join(r, "evidence/skeptic.json"), random.choice(J + [{"kill_arguments": random.choice(J)}, {"pains": [{"pain": 1, "quotes": random.choice(J)}]}]))
    wj(os.path.join(r, "brief.json"), random.choice(J))
    rc, o_, e = run(os.path.join(S, "render_report.py"), r)
    tbs += "Traceback" in e
check("render: 40 junk runs, no crash", tbs == 0, str(tbs))

# ---- chat rules in SKILL.md ----
sk = read(os.path.join(SK, "SKILL.md"))
fm = sk.split("---")[1]
desc = re.search(r'description: "(.*?)"\n', fm, re.S).group(1).replace('\\"', '"')
check("skill: description within 1024 characters", len(desc) <= 1024, str(len(desc)))
check("skill: body under 500 lines", sk.count("\n") < 500)
check("skill: has the 'Talking to the user' rules before the non-negotiables", 0 < sk.find("## Talking to the user") < sk.find("## Non-negotiables"))
check("skill: fixed progress line format with a 10-cell bar", "▰▰▰▱▱▱▱▱▱▱ 30 %" in sk and "10 cells" in sk)
check("skill: milestones for full, quick, compare and redteam", all(re.search(rf"^\| {m} ", sk, re.M) for m in ("full", "quick", "compare / theme", "redteam")))
check("skill: welcome text lists the main commands", all(c in sk for c in ('`/scout "your idea"`', '`/scout-quick "your idea"`', "/scout-compare", "/scout-setup")))
check("skill: no-spam rule bans JSON, paths and jargon in chat", "Never paste JSON" in sk and '"wave"' in sk)
check("skill: step 9 renders and publishes the visual report", "### 9. Visual report" in sk and "render_report.py <RUN>" in sk)
for w in ("scout", "scout-quick", "scout-compare"):
    check(f"wrapper {w}: follows 'Talking to the user'", "Talking to the user" in read(os.path.join(ROOT, f".claude/skills/{w}/SKILL.md")))

# ---- welcome-first docs ----
rd = read(os.path.join(ROOT, "README.md"))
heads = re.findall(r"^## (.+)$", rd, re.M)
check("readme: starts with Quick welcome, then How to use it", heads[:2] == ["Quick welcome", "How to use it"], str(heads[:3]))
check("readme: technical material is under 'For technical users'", "For technical users" in heads and heads.index("For technical users") == 2)
sh = os.path.join(ROOT, "START-HERE.html")
check("kit: START-HERE.html welcome page exists and has no scripts", os.path.exists(sh) and "<script" not in read(sh).lower() and "How to use it" in read(sh))

print(f"\n{sum(RESULTS)}/{len(RESULTS)} passed" + ("" if all(RESULTS) else f"  (files kept for debugging: {T})"))
if all(RESULTS):
    shutil.rmtree(T, ignore_errors=True)
sys.exit(0 if all(RESULTS) else 1)
