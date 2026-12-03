#!/usr/bin/env python3
"""v2.5.2 regression tests, one or more per finding of the external audit of v2.5.1:

  F1  times with a time zone ('+01:00', 'Z', as `date -Iseconds` writes them) crashed build_plan
  F2  verifier statuses spelled 'Not found' / 'NOT_FOUND' were ignored (fail-open)
  F4  the licence named the wrong copyright holder
  F7  uninstall removed permission rules the user had before; a changed kit folder was replaced without a copy
  F8  setup pointed to references/event-*.md, which does not exist
  F11 wording and schema drift (momentum in scout-judge.md)

Fictional data only; no network needed. Usage: python3 tests/regress_v252.py <kit-root>   (exit 0 = all pass)
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True  # keep the kit folder free of __pycache__
ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
SK = os.path.join(ROOT, ".claude/skills/opportunity-scout")
S = os.path.join(SK, "scripts")
T = tempfile.mkdtemp(prefix="osk252-")
RESULTS = []
sys.path.insert(0, S)
import normalize as N  # noqa: E402


def check(name, ok, info=""):
    RESULTS.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + (f"  [{str(info)[-300:]}]" if info and not ok else ""))


def run(*args, cwd=None, env=None):
    p = subprocess.run([sys.executable, "-I", "-B", *args], capture_output=True, text=True, cwd=cwd, env=env)
    return p.returncode, p.stdout, p.stderr


def wj(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f)


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


# ---------------------------------------------------------------- F1: time zones
pt = N.parse_time
check("F1 parse_time: plain, space and zone forms all read",
      all(pt(x) for x in ("2026-12-04T19:30", "2026-12-04 19:30", "2026-12-04T19:30+01:00", "2026-12-04T18:30Z", "2026-12-04T19:30:00+0100")))
check("F1 parse_time: zoned and plain times can be compared", isinstance(pt("2026-12-04T19:30") < pt("2026-12-04T19:30+01:00"), bool))
check("F1 parse_time: 'Z' and '+01:00' name the same moment", pt("2026-12-04T18:30Z") == pt("2026-12-04T19:30+01:00"))
check("F1 parse_time: junk gives None, never an exception", all(pt(x) is None for x in ("idag 18:00", "", None, 12, [], "2026-13-40T99:00")))

PLAN = {
    "goal": "A shop manager sees how much stock waste one weekly plan would save",
    "proof_number": {"metric": "SEK saved last month", "how_computed": "replay", "baseline": "habit"},
    "timebox": {"start": "2099-01-01T18:00+01:00", "freeze": "2099-01-02T09:00+01:00", "submit": "2099-01-02T15:00+01:00"},
    "team_from_profile": True,
    "team": [{"name": "Ada", "role": "builder", "skills": ["python"], "hours": 16}, {"name": "Bo", "role": "pitch", "skills": ["pitch"], "hours": 16}],
    "stack": [{"part": "page", "choice": "Streamlit", "why": "Python"}],
    "components": [{"id": "engine", "name": "Planner", "owner": "Ada", "interface": "plan(df) -> df"}],
    "architecture": {"pattern": "One repo.", "layers": [{"name": "Planner", "tech": "Python", "components": ["engine"], "talks_to": []}],
                     "flow": ["plan"], "ai_role": "summary only", "decisions": [], "after_event": "a database"},
    "repos": [{"repo": "coin-or/pulp", "use": "planner", "when": "real", "owner": "Ada"},
              {"repo": "pbakaus/impeccable", "use": "polish", "when": "polish", "owner": "Ada"}],
    "data_sources": [], "real_vs_faked": {"real": ["planner"], "faked": []},
    "tasks": [{"id": "T1", "title": "Skeleton", "owner": "Ada", "hours": 2, "depends_on": [], "component": "engine", "milestone": "skeleton", "done_when": "runs"},
              {"id": "T2", "title": "Slides", "owner": "Bo", "hours": 2, "depends_on": [], "milestone": "demo", "done_when": "4 slides"}],
    "cut_list": [], "demo_safety": [], "rules": {"new_work_only": "after start", "libraries_declared": ["PuLP"]},
}


def mkrun(name, plan):
    d = os.path.join(T, name)
    wj(os.path.join(d, "build", "build-plan.json"), plan)
    shutil.copy(os.path.join(SK, "examples/sample-scores.json"), os.path.join(d, "scores.json"))
    run(os.path.join(S, "score.py"), os.path.join(d, "scores.json"), "--json", os.path.join(d, "out.json"))
    shutil.copy(os.path.join(SK, "examples/sample-output.md"), os.path.join(d, "report.md"))
    wj(os.path.join(d, "brief.json"), {"idea": f"Idea {name}", "mode": "full"})
    return d


r = mkrun("tz", PLAN)
for now in ("2098-12-31T12:00", "2098-12-31T12:00+01:00", "2098-12-31T11:00Z", "2099-01-01T21:00+01:00"):
    rc, o, e = run(os.path.join(S, "build_plan.py"), r, "--now", now)
    check(f"F1 build_plan: zoned plan with --now {now} runs (exit 0, no traceback)", rc == 0 and "Traceback" not in e, o + e)
mixed = json.loads(json.dumps(PLAN))
mixed["timebox"] = {"start": "2099-01-01T18:00", "freeze": "2099-01-02T08:00Z", "submit": "2099-01-02T15:00+01:00"}
rc, o, e = run(os.path.join(S, "build_plan.py"), mkrun("mixed", mixed), "--now", "2098-12-31T12:00")
check("F1 build_plan: a timebox mixing zoned and plain times runs", rc == 0 and "Traceback" not in e, o + e)
rc, o, e = run(os.path.join(S, "build_plan.py"), r, "--now", "idag 18:00")
check("F1 build_plan: an unreadable --now is a clear error, not ignored", rc != 0 and "--now must be an ISO time" in (o + e) and "Traceback" not in e, o + e)
rc, o, e = run(os.path.join(S, "build_plan.py"), r)
rc, o, e = run(os.path.join(S, "scaffold.py"), r, "--to", os.path.join(T, "starter"), "--now", "2098-12-31T12:00+01:00")
check("F1 scaffold: zoned --now before the start refuses with exit 3", rc == 3 and "Traceback" not in e, o + e)
rc, o, e = run(os.path.join(S, "scaffold.py"), r, "--to", os.path.join(T, "starter"), "--now", "2099-01-01T19:00+01:00")
check("F1 scaffold: zoned --now after the start creates the repo", rc == 0 and os.path.exists(os.path.join(T, "starter", "README.md")), o + e)
rc, o, e = run(os.path.join(S, "scaffold.py"), r, "--to", os.path.join(T, "starter2"), "--now", "tomorrow")
check("F1 scaffold: an unreadable --now is a clear error", rc != 0 and "--now must be an ISO time" in (o + e) and "Traceback" not in e, o + e)
rc, o, e = run(os.path.join(S, "render_report.py"), r)
check("F1 render_report: a zoned timebox renders the page", rc == 0 and "Traceback" not in e and os.path.exists(os.path.join(r, "report.html")), o + e)

# ---------------------------------------------------------------- F2: verifier status spelling
st = N.as_status
check("F2 as_status: 'Not found', 'NOT_FOUND', 'not found on page', '404' -> not-found",
      all(st(x) == "not-found" for x in ("Not found", "NOT_FOUND", "not found on page", "Not Found!", "unsupported", "404")))
check("F2 as_status: 'Contradicted', 'refuted', 'false' -> contradicted", all(st(x) == "contradicted" for x in ("Contradicted", "refuted", "false")))
check("F2 as_status: 'Supported', 'verified' -> supported; 'Blocked (403)', 'paywall' -> blocked",
      st("Supported") == st("verified") == "supported" and st("Blocked (403)") == st("paywall") == "blocked")
N.NOTES.clear()
check("F2 as_status: an unknown status fails closed (not-found) and is reported",
      st("weird", "verify-1.checks") == "not-found" and any("unknown verifier status" in n for n in N.NOTES))

work = os.path.join(T, "proj")
shutil.copytree(os.path.join(ROOT, ".claude"), os.path.join(work, ".claude"))
os.makedirs(os.path.join(work, "scout", "runs"))
WS = os.path.join(work, ".claude/skills/opportunity-scout/scripts")
rc, o, e = run(os.path.join(WS, "new_run.py"), "Leak detection in district heating", "--mode", "full", cwd=work)
R = os.path.join(work, o.strip())
E = os.path.join(R, "evidence")
REV = "https://www.capterra.com/p/1/reviews"
Q1, Q2, Q3 = "Too many false alarms every winter night.", "Support never answers the phone.", "Setup took us three weeks."
wj(os.path.join(E, "d-commercial.json"), {"agent": "d-commercial", "blocked": [], "competitors": [
    {"name": "Kamstrup", "url": "https://www.kamstrup.com/leak", "closeness_hint": 8, "sources": ["https://www.kamstrup.com/leak"]}]})
wj(os.path.join(E, "r-1.json"), {"agent": "r-1", "reviews": [{"name": "Kamstrup", "review_source_url": REV, "rating": 4.1, "review_count": 10,
    "complaints": [{"theme": "alarms", "quote": Q1, "url": REV}, {"theme": "support", "quote": Q2, "url": REV}, {"theme": "setup", "quote": Q3, "url": REV}]}]})
wj(os.path.join(E, "verify-1.json"), {"agent": "verify-1", "role": "verifier", "checks": [
    {"url": REV, "claim_or_quote": Q1, "status": "Not found"},
    {"url": REV, "claim_or_quote": Q2, "status": "NOT_FOUND"},
    {"url": REV, "claim_or_quote": Q3, "status": "Supported"}]})
rc, o, e = run(os.path.join(WS, "merge_evidence.py"), os.path.relpath(R, work), cwd=work)
check("F2 merge: runs with mixed-case statuses", "Traceback" not in e, e)
rej = json.load(open(os.path.join(E, "rejected.json"))) if os.path.exists(os.path.join(E, "rejected.json")) else []
rej_text = json.dumps(rej).lower()
check("F2 merge: quotes marked 'Not found' and 'NOT_FOUND' are rejected", Q1.lower() in rej_text and Q2.lower() in rej_text, rej_text[:300])
check("F2 merge: the quote marked 'Supported' is kept", Q3.lower() not in rej_text)
src = [json.loads(ln) for ln in open(os.path.join(E, "sources.jsonl"))] if os.path.exists(os.path.join(E, "sources.jsonl")) else []
check("F2 merge: the review URL is recorded as not-found (the worst verdict wins)",
      any(s.get("url", "").rstrip("/") == REV and s.get("verification") == "not-found" for s in src), src)

# ---------------------------------------------------------------- F4, F8, F11: text
for lic in ("LICENSE", ".claude/skills/opportunity-scout/LICENSE.txt"):
    t = read(os.path.join(ROOT, lic))
    check(f"F4 {lic}: copyright names OriginLMS AB, not Anthropic", "Copyright 2026 OriginLMS AB" in t and "Anthropic, PBC" not in t)
texts = {}
for d, _, fs in os.walk(os.path.join(ROOT, ".claude")):
    for f in fs:
        if f.endswith(".md"):
            p = os.path.join(d, f)
            texts[p] = read(p)
check("F8 no instruction points to references/event-*.md", not any("event-*" in t for t in texts.values()))
missing = sorted({(os.path.relpath(p, ROOT), m) for p, t in texts.items() for m in re.findall(r"references/[\w.-]+\.md", t)
                  if not os.path.exists(os.path.join(SK, m))})
check("F8 every references/*.md named in the skills exists", not missing, missing)
check("F11 the example event is not called a past event", "past event" not in read(os.path.join(SK, "references/example-event-profile.md")))
judge = read(os.path.join(ROOT, ".claude/agents/scout-judge.md"))
check("F11 scout-judge.md momentum example matches the contract ('0-10 or unknown')", '"momentum": "0-10 or unknown"' in judge)

# ---------------------------------------------------------------- versions and links
pj = json.load(open(os.path.join(ROOT, ".claude-plugin/plugin.json")))
skill_v = re.search(r'version:\s*"?([\d.]+)', read(os.path.join(SK, "SKILL.md"))).group(1)
top = re.search(r"^## ([\d.]+) ", read(os.path.join(ROOT, "CHANGELOG.md")), re.M).group(1)
check("versions: plugin.json, SKILL.md and the newest CHANGELOG entry agree", pj["version"] == skill_v == top, (pj["version"], skill_v, top))
repo_files = ["README.md", "CONTRIBUTING.md", ".claude-plugin/plugin.json", ".github/ISSUE_TEMPLATE/config.yml"]
stale = [f for f in repo_files if os.path.exists(os.path.join(ROOT, f)) and "Grimanii/ggez" in read(os.path.join(ROOT, f))]
check("links: no file points to the old repository name", not stale, stale)

# ---------------------------------------------------------------- F7: installer keeps your rules and edits
bash = shutil.which("bash")
if not bash:
    print("SKIP installer checks: bash not found")
else:
    home = os.path.join(T, "home")
    os.makedirs(home)
    env = dict(os.environ, HOME=home)

    def inst(*a):
        p = subprocess.run([bash, os.path.join(ROOT, "install.sh"), *a], capture_output=True, text=True, env=env)
        return p.returncode, p.stdout + p.stderr

    P = os.path.join(T, "p-own")
    wj(os.path.join(P, ".claude/settings.json"), {"permissions": {"allow": ["WebFetch", "Bash(ls)"]}, "model": "x"})
    inst(P)
    inst(P)
    rc, o = inst("--uninstall", P)
    s = json.load(open(os.path.join(P, ".claude/settings.json")))
    check("F7 uninstall keeps rules you had before (WebFetch) and other settings",
          s["permissions"]["allow"] == ["WebFetch", "Bash(ls)"] and s.get("model") == "x", s)
    check("F7 uninstall keeps the install backup and writes its own",
          os.path.exists(os.path.join(P, ".claude/settings.json.bak")) and os.path.exists(os.path.join(P, ".claude/settings.json.before-uninstall.bak")))
    P = os.path.join(T, "p-fresh")
    inst(P)
    inst("--uninstall", P)
    check("F7 a fresh install's rules are all removed on uninstall",
          json.load(open(os.path.join(P, ".claude/settings.json")))["permissions"]["allow"] == [])
    P = os.path.join(T, "p-edit")
    inst(P)
    with open(os.path.join(P, ".claude/skills/scout/NOTES.md"), "w") as f:
        f.write("my notes")
    rc, o = inst(P)
    kept = [os.path.join(dp, f) for dp, _, fs in os.walk(os.path.join(P, ".claude/opportunity-scout-backup")) for f in fs if f == "NOTES.md"]
    check("F7 reinstall saves a changed kit folder before replacing it", kept and "old copy" in o, o)
    rc, o = inst(P)
    check("F7 reinstall without changes makes no backup", "old copy" not in o, o)
    rc, o = inst("--uninstall", os.path.join(T, "no-such-folder"))
    check("F7 uninstall of a missing folder fails and creates nothing", rc == 2 and not os.path.exists(os.path.join(T, "no-such-folder")), o)

ok = all(RESULTS)
print(f"\n{sum(RESULTS)}/{len(RESULTS)} passed")
if ok:
    shutil.rmtree(T, ignore_errors=True)
else:
    print(f"files kept for debugging: {T}")
sys.exit(0 if ok else 1)
