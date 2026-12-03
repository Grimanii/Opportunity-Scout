#!/usr/bin/env python3
"""Fuzz the build hand-off: random and broken build-plan.json files must never crash
build_plan.py, scaffold.py or render_report.py (exit codes only, no tracebacks).

Usage: python3 tests/fuzz_build.py <kit-root> [n=200]
"""
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
N = int(sys.argv[2]) if len(sys.argv) > 2 else 200
SK = os.path.join(ROOT, ".claude/skills/opportunity-scout")
S = os.path.join(SK, "scripts")
T = tempfile.mkdtemp(prefix="oskfb-")
rnd = random.Random(25)
JUNK = [None, 0, -1, 3.5, "", "x", "<script>", [], {}, [1, "a"], {"a": 1}, True, "2099-01-01T18:00", "javascript:alert(1)"]


def sh(*a):
    return subprocess.run([sys.executable, "-I", os.path.join(S, a[0]), *a[1:]], capture_output=True, text=True)


def junk():
    return rnd.choice(JUNK)


def t(base):
    """The same clock time written the ways agents and `date -Iseconds` write it (v2.5.2: zones crashed build_plan)."""
    return rnd.choice([base, base + "+01:00", base + ":00+01:00", base + "Z", base + "+0100", base.replace("T", " ")])


def plan():
    team = [{"name": rnd.choice(["Ada", "Bo", junk()]), "role": junk(), "hours": rnd.choice([16, junk()]), "rest": rnd.choice([[6, 9], junk()])} for _ in range(rnd.randint(0, 3))]
    tasks = []
    for i in range(rnd.randint(0, 8)):
        tasks.append({"id": rnd.choice([f"T{i}", junk()]), "title": rnd.choice(["task", junk()]), "owner": rnd.choice(["Ada", "Bo", "all", junk()]),
                      "hours": rnd.choice([1, 2.5, 4, junk()]), "depends_on": rnd.choice([[], [f"T{max(0, i - 1)}"], junk()]),
                      "milestone": rnd.choice(["skeleton", "real", "proof", "polish", "demo", junk()]), "done_when": junk(),
                      "status": rnd.choice(["todo", "doing", "done", junk()]), "hours_left": junk(), "not_before_h": junk()})
    p = {"goal": rnd.choice(["g", junk()]), "proof_number": rnd.choice([{"metric": "m", "baseline": "b"}, junk()]),
         "timebox": rnd.choice([{"start": "2099-01-01T18:00", "freeze": "2099-01-02T09:00", "submit": "2099-01-02T15:00"},
                                {"start": t("2099-01-01T18:00"), "freeze": rnd.choice([t("2099-01-02T09:00"), junk()]), "submit": t("2099-01-02T15:00")}, junk()]),
         "team": rnd.choice([team, junk()]), "tasks": rnd.choice([tasks, junk()]), "cut_list": rnd.choice([["T1"], junk()]),
         "architecture": rnd.choice([{"pattern": junk(), "layers": rnd.choice([[{"name": "A", "tech": junk(), "components": junk(), "talks_to": rnd.choice([["A"], ["B"], junk()])}], junk()]),
                                      "flow": junk(), "decisions": rnd.choice([[{"choice": junk(), "why": junk()}], junk()]), "ai_role": junk(), "after_event": junk()}, junk()]),
         "repos": rnd.choice([[{"repo": rnd.choice(["coin-or/pulp", "x/y", junk()]), "use": junk(), "url": junk(), "kind": junk()}], junk()]),
         "components": rnd.choice([[{"id": "A", "name": junk(), "owner": junk(), "interface": junk()}], junk()]),
         "data_sources": rnd.choice([[{"name": junk(), "status": junk(), "fallback": junk(), "url": junk()}], junk()]),
         "rules": rnd.choice([{"libraries_declared": junk(), "new_work_only": junk()}, junk()]),
         "real_vs_faked": junk(), "demo_safety": junk(), "expert_questions": junk(), "milestones": junk(), "team_from_profile": junk()}
    for k in list(p):
        if rnd.random() < 0.1:
            del p[k]
    return p if rnd.random() > 0.03 else junk()


tb = 0
base_out = os.path.join(T, "base")
os.makedirs(base_out)
shutil.copy(os.path.join(SK, "examples/sample-scores.json"), os.path.join(base_out, "scores.json"))
sh("score.py", os.path.join(base_out, "scores.json"), "--json", os.path.join(base_out, "out.json"))
for i in range(N):
    r = os.path.join(T, f"r{i}")
    os.makedirs(os.path.join(r, "build"))
    shutil.copy(os.path.join(base_out, "out.json"), os.path.join(r, "out.json"))
    shutil.copy(os.path.join(SK, "examples/sample-output.md"), os.path.join(r, "report.md"))
    with open(os.path.join(r, "build", "build-plan.json"), "w") as f:
        json.dump(plan(), f)
    for name, args in (("build_plan.py", [r, "--now", rnd.choice(["2099-01-01T20:00", "2098-01-01T00:00", t("2099-01-01T20:00"), "idag 18:00"])]),
                       ("scaffold.py", [r, "--to", os.path.join(r, "repo"), "--build-started", "--now", t("2099-01-01T20:00")]),
                       ("render_report.py", [r])):
        p = sh(name, *args)
        if "Traceback" in p.stderr:
            tb += 1
            print(name, " / ".join(l.strip() for l in p.stderr.strip().splitlines()[-3:]))
    h = os.path.join(r, "report.html")
    if os.path.exists(h):
        s = open(h).read().lower()
        if "<script" in s or 'href="javascript:' in s:
            tb += 1
            print("UNSAFE HTML in", r)
shutil.rmtree(T, ignore_errors=True)
print("problems:", tb, "of", N)
sys.exit(1 if tb else 0)
