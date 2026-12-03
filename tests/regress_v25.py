#!/usr/bin/env python3
"""v2.5 regression tests: the build hand-off (build_plan.py, architecture and repo checks,
scaffold.py), the checked repo catalogue, "What to do next" everywhere, and the highlighted
/scout-build step on the visual page. Fictional data only; no network needed.

Usage: python3 tests/regress_v25.py <kit-root>      (exit 0 = all pass)
"""
import copy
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
T = tempfile.mkdtemp(prefix="osk25-")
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


BASE = {
    "goal": "A shop manager sees how much stock waste one weekly plan would save",
    "proof_number": {"metric": "SEK saved last month", "how_computed": "replay with and without the plan", "baseline": "ordering by habit"},
    "timebox": {"start": "2099-01-01T18:00", "freeze": "2099-01-02T09:00", "submit": "2099-01-02T15:00"},
    "team_from_profile": True,
    "team": [{"name": "Ada", "role": "builder", "skills": ["python"], "hours": 16, "rest": [6, 9]},
             {"name": "Bo", "role": "pitch lead", "skills": ["pitch"], "hours": 16}],
    "stack": [{"part": "page", "choice": "Streamlit", "why": "Ada writes Python"}],
    "components": [{"id": "engine", "name": "Planner", "owner": "Ada", "interface": "plan(df) -> df"},
                   {"id": "app", "name": "Page", "owner": "Ada", "interface": "streamlit run app.py"}],
    "architecture": {"pattern": "One repo, one process.",
                     "layers": [{"name": "Page", "tech": "Streamlit", "components": ["app"], "talks_to": ["Planner"]},
                                {"name": "Planner", "tech": "Python + PuLP", "components": ["engine"], "talks_to": []}],
                     "flow": ["pick a month", "plan", "show SEK"], "ai_role": "No AI in the number; the model only writes the summary, cached.",
                     "decisions": [{"choice": "LP", "why": "exact", "instead_of": "an LLM"}], "after_event": "add a database and a weekly job"},
    "repos": [{"repo": "coin-or/pulp", "use": "the planner", "when": "real", "owner": "Ada"},
              {"repo": "streamlit/streamlit", "use": "the page", "when": "skeleton", "owner": "Ada"},
              {"repo": "pbakaus/impeccable", "use": "polish pass", "when": "polish", "owner": "Ada"}],
    "data_sources": [{"name": "Sales CSV", "url": "https://example.com/a.csv", "use": "sales", "access": "synthetic", "status": "synthetic", "licence": "own"}],
    "real_vs_faked": {"real": ["planner"], "faked": ["sales (synthetic)"]},
    "tasks": [{"id": "T1", "title": "Skeleton", "owner": "Ada", "hours": 2, "depends_on": [], "component": "engine", "milestone": "skeleton", "done_when": "runs"},
              {"id": "T2", "title": "Real planner", "owner": "Ada", "hours": 3, "depends_on": ["T1"], "component": "engine", "milestone": "real", "done_when": "LP solves"},
              {"id": "T3", "title": "Proof check", "owner": "Ada", "hours": 1, "depends_on": ["T2"], "component": "engine", "milestone": "proof", "done_when": "checked by hand"},
              {"id": "T4", "title": "Slides", "owner": "Bo", "hours": 2, "depends_on": [], "milestone": "demo", "done_when": "4 slides"},
              {"id": "T5", "title": "Polish", "owner": "Ada", "hours": 1, "depends_on": ["T3"], "component": "app", "milestone": "polish", "done_when": "critique done"}],
    "milestones": [{"id": "skeleton", "name": "Ugly end-to-end", "due_h": 3}],
    "cut_list": ["T5 polish"],
    "demo_safety": ["backup video recorded"],
    "rules": {"new_work_only": "all code after the start", "libraries_declared": ["PuLP", "Streamlit"]},
    "expert_questions": ["Is weekly ordering realistic?"],
}


def mkrun(name, plan, report=None, verdict=None):
    d = os.path.join(T, name)
    os.makedirs(os.path.join(d, "build"), exist_ok=True)
    if plan is not None:
        wj(os.path.join(d, "build", "build-plan.json"), plan)
    shutil.copy(os.path.join(SK, "examples/sample-scores.json"), os.path.join(d, "scores.json"))
    run(os.path.join(S, "score.py"), os.path.join(d, "scores.json"), "--json", os.path.join(d, "out.json"))
    rep = report if report is not None else read(os.path.join(SK, "examples/sample-output.md"))
    if verdict is not None:
        rep = re.sub(r"\*\*Verdict:\*\* [A-Za-z-]+\.", f"**Verdict:** {verdict}." if verdict else "**Verdict:** -.", rep)
    with open(os.path.join(d, "report.md"), "w", encoding="utf-8") as f:
        f.write(rep)
    wj(os.path.join(d, "brief.json"), {"idea": f"Idea {name}", "mode": "full"})
    return d


def bp(d, *extra):
    return run(os.path.join(S, "build_plan.py"), d, *extra)


# ---- catalogue ----
cat = json.load(open(os.path.join(SK, "assets/repo-catalog.json")))
repos = cat.get("repos", [])
names = [r.get("repo") for r in repos]
check("catalogue: every entry has repo, kind, licence, use", all(all(r.get(k) for k in ("repo", "kind", "licence", "use")) for r in repos))
check("catalogue: repo names are owner/name and unique", all(re.match(r"^[\w.-]+/[\w.-]+$", n or "") for n in names) and len(set(names)) == len(names))
check("catalogue: at least 5 design skills incl. impeccable and an Apple one",
      sum(r["kind"] == "design-skill" for r in repos) >= 5 and "pbakaus/impeccable" in names and any("apple" in n for n in names))
check("catalogue: AGPL entries are marked copyleft", all(r.get("copyleft") for r in repos if "GPL" in r["licence"]))
check("catalogue: says when it was checked", re.match(r"\d{4}-\d\d-\d\d", str(cat.get("checked", ""))))

sys.dont_write_bytecode = True  # keep the kit folder free of __pycache__
sys.path.insert(0, S)
import check_repos  # noqa: E402
lo = check_repos.licence_of
check("check_repos: reads MIT, Apache, AGPL, ISC, BSD-3", lo("Permission is hereby granted, free of charge") == "MIT" and lo("Apache License Version 2.0") == "Apache-2.0"
      and lo("GNU AFFERO GENERAL PUBLIC LICENSE ... GNU General Public License") == "AGPL-3.0" and lo("Permission to use, copy, modify, and/or distribute") == "ISC"
      and lo("Redistribution and use in source and binary forms ... Neither the name") == "BSD-3-Clause")
check("check_repos: main licence first, bundled notices listed", lo("Redistribution and use in source and binary forms. Neither the name. Permission is hereby granted, free of charge").startswith("BSD-3-Clause (file also has MIT"))
rc, o, e = run(os.path.join(S, "check_repos.py"), "bad..name/x/y")
check("check_repos: invalid name is MISS, exit 1, no network needed", rc == 1 and "MISS" in o, o + e)

# ---- build_plan: OK plan ----
r1 = mkrun("ok", BASE)
rc, o, e = bp(r1, "--now", "2098-12-31T12:00")
md1 = read(os.path.join(r1, "build", "build-plan.md")) if os.path.exists(os.path.join(r1, "build", "build-plan.md")) else ""
sj = json.load(open(os.path.join(r1, "build", "schedule.json"))) if os.path.exists(os.path.join(r1, "build", "schedule.json")) else {}
check("build_plan: good plan exits 0", rc == 0, o + e)
check("build_plan: before the start it notes 'new work only'", "BEFORE BUILD START" in o)
check("build_plan: md has Architecture, diagram and Open-source sections", "## Architecture" in md1 and "└─▶ Planner" in md1 and "## Open-source to use" in md1)
check("build_plan: repos resolved with licence and install from the catalogue",
      any(x.get("repo") == "coin-or/pulp" and x.get("licence") == "MIT" and x.get("install") for x in sj.get("repos", [])))
check("build_plan: schedule.json carries architecture and diagram", isinstance(sj.get("architecture"), dict) and sj.get("diagram"))
check("build_plan: good plan has no architecture/repo warnings",
      not any(re.match(r"(NO ARCHITECTURE|TOO HEAVY|REPO NOT|COPYLEFT|NO DESIGN SKILL|declare )", w) for w in sj.get("warnings", [])), sj.get("warnings"))


def warns_for(name, mutate, *extra):
    p = copy.deepcopy(BASE)
    mutate(p)
    d = mkrun(name, p)
    rc, o, e = bp(d, *extra)
    return rc, o, d


rc, o, _ = warns_for("noarch", lambda p: p.pop("architecture"))
check("architecture: missing -> NO ARCHITECTURE warning", rc == 0 and "NO ARCHITECTURE" in o, o)
rc, o, _ = warns_for("heavy", lambda p: p["architecture"].update(pattern="Microservices on Kubernetes"))
check("architecture: microservices/Kubernetes -> TOO HEAVY", "TOO HEAVY" in o, o)
rc, o, _ = warns_for("unk", lambda p: p["architecture"]["layers"][0]["components"].append("ghost"))
check("architecture: unknown component in a layer is flagged", "unknown component 'ghost'" in o, o)
rc, o, _ = warns_for("uncov", lambda p: p["architecture"]["layers"][1].update(components=[]))
check("architecture: component in no layer is flagged", "component 'engine' is in no architecture layer" in o, o)
rc, o, _ = warns_for("noai", lambda p: (p["architecture"].pop("ai_role"), p["stack"].append({"part": "summary", "choice": "Claude SDK", "why": "x"})))
check("architecture: AI in the stack without ai_role is flagged", "ai_role is missing" in o, o)
rc, o, _ = warns_for("noscale", lambda p: p["architecture"].pop("after_event"))
check("architecture: missing after_event (scale path) is flagged", "after_event is missing" in o, o)
rc, o, _ = warns_for("unchecked", lambda p: p["repos"].append({"repo": "someone/unknown-lib", "use": "x"}))
check("repos: repo outside the catalogue -> REPO NOT CHECKED", "REPO NOT CHECKED: someone/unknown-lib" in o, o)


def missing(p):
    p["repos"].append({"repo": "someone/gone", "use": "x"})


rc0, o0, d0 = warns_for("gone", missing)
wj(os.path.join(d0, "build", "repos-checked.json"), [{"repo": "someone/gone", "exists": False, "licence": None, "copyleft": False}])
rc, o, e = bp(d0)
check("repos: check_repos result 'not found' -> REPO NOT FOUND", "REPO NOT FOUND: someone/gone" in o, o)
rc, o, _ = warns_for("agpl", lambda p: p["repos"].append({"repo": "open-meteo/open-meteo", "use": "weather API"}))
check("repos: AGPL repo -> COPYLEFT warning", "COPYLEFT: open-meteo/open-meteo" in o, o)
rc, o, _ = warns_for("nodesign", lambda p: p.update(repos=[r for r in p["repos"] if r["repo"] != "pbakaus/impeccable"]))
check("repos: UI without a design skill -> NO DESIGN SKILL", "NO DESIGN SKILL" in o, o)
rc, o, _ = warns_for("undeclared", lambda p: p["rules"].update(libraries_declared=["Streamlit"]))
check("repos: library not declared for the event -> declare warning", "declare coin-or/pulp" in o, o)

# ---- build_plan: scheduling rules ----
rc, o, _ = warns_for("cycle", lambda p: p["tasks"][0].update(depends_on=["T3"]))
check("schedule: dependency cycle -> exit 1", rc == 1 and "cycle" in o, o)
rc, o, _ = warns_for("late", lambda p: [t.update(hours=3) for t in p["tasks"]] and p["tasks"].extend(
    [{"id": f"X{i}", "title": f"extra {i}", "owner": "Ada", "hours": 3, "depends_on": ["T3"], "milestone": "real", "done_when": "x"} for i in range(4)]))
check("schedule: pre-freeze work after the freeze -> error with a hint", rc == 1 and "after the feature freeze" in o and "rest" in o, o[-400:])
rc, o, _ = warns_for("nohelp", lambda p: (p.update(cut_list=["T4 slides"]), p["tasks"].extend(
    [{"id": f"Y{i}", "title": f"more {i}", "owner": "Ada", "hours": 3, "depends_on": ["T3"], "milestone": "real", "done_when": "x"} for i in range(4)])))
check("schedule: a cut that would not help is not applied", "not cut: T4 slides" in o and "CUT: T4" not in o, o[-400:])


def doing(p):
    p["tasks"][1].update(status="doing", hours_left=0.5)
    p["tasks"][0].update(status="done")


rc, o, d = warns_for("doing", doing, "--now", "2099-01-01T20:00")
sj = json.load(open(os.path.join(d, "build", "schedule.json")))
t2 = next(t for t in sj["tasks"] if t["id"] == "T2")
check("schedule: a task in progress uses hours_left from now", abs(t2["start_h"] - 2) < 1e-6 and abs(t2["end_h"] - 2.5) < 1e-6, t2)

# ---- scaffold ----
dst = os.path.join(T, "repo")
rc, o, e = run(os.path.join(S, "scaffold.py"), r1, "--to", dst, "--now", "2098-12-31T12:00")
check("scaffold: refuses before the build start (exit 3)", rc == 3 and not os.path.exists(dst), o + e)
rc, o, e = run(os.path.join(S, "scaffold.py"), r1, "--to", dst, "--now", "2098-12-31T12:00", "--build-started")
rd = read(os.path.join(dst, "README.md")) if os.path.exists(os.path.join(dst, "README.md")) else ""
check("scaffold: --build-started creates the starter repo", rc == 0 and all(os.path.exists(os.path.join(dst, f)) for f in ("docs/PLAN.md", "docs/TASKS.md", ".env.example", "engine/README.md")), o + e)
check("scaffold: README has architecture and the open-source list", "## How it fits together" in rd and "## Open-source we build on" in rd and "coin-or/pulp" in rd)
with open(os.path.join(dst, "README.md"), "w") as f:
    f.write("mine")
rc, o, e = run(os.path.join(S, "scaffold.py"), r1, "--to", dst, "--build-started")
check("scaffold: never overwrites an existing file", read(os.path.join(dst, "README.md")) == "mine" and "kept" in o, o)

# ---- validator: What to do next ----
rep = read(os.path.join(SK, "examples/sample-output.md"))
no_next = re.sub(r"## What to do next\n.*?(?=\n## )", "", rep, flags=re.S)
four = rep.replace("3. Check the kill", "3. Third\n4. Check the kill")
for nm, txt, want in (("missing", no_next, 1), ("four steps", four, 1), ("three steps", rep, 0)):
    p = os.path.join(T, f"v-{nm.replace(' ', '')}.md")
    with open(p, "w") as f:
        f.write(txt)
    rc, o, e = run(os.path.join(S, "validate_report.py"), p)
    check(f"validator: 'What to do next' {nm} -> {'FAIL' if want else 'PASS'}", (rc != 0) == bool(want), o[-300:])

# ---- render: next step + build plan ----
rc, o, e = run(os.path.join(S, "render_report.py"), r1)
h = read(os.path.join(r1, "report.html"))
check("render: build plan sections on the page", all(x in h for x in ("Build plan", "Who does what, when", "How it fits together", "Open-source to use", "The demo must prove")))
check("render: one timeline bar per task", h.count('class="seg ') == len(BASE["tasks"]))
check("render: feature freeze marker and table fallback", 'class="fz"' in h and "All tasks as a table" in h)
check("render: before the start the next step is /scout-build start", '<p class="cmd"><code>/scout-build start</code>' in h)
check("render: report's own next steps are shown", "Turn the wedge into a build plan" in h)
check("render: design skill card highlighted", 'class="repo ds"' in h and "pbakaus/impeccable" in h)
check("render: still no scripts", "<script" not in h.lower())

evil = copy.deepcopy(BASE)
evil["tasks"][0]["title"] = "<script>alert(1)</script>"
evil["repos"][0]["url"] = "javascript:alert(1)"
evil["architecture"]["layers"][0]["name"] = "<img src=x onerror=alert(1)>"
evil["architecture"]["layers"][1]["talks_to"] = []
re_ = mkrun("evil", evil)
bp(re_)
run(os.path.join(S, "render_report.py"), re_)
he = read(os.path.join(re_, "report.html"))
check("render: plan text is escaped and javascript: links dropped", "<script>alert" not in he and "<img src=x" not in he and 'href="javascript:' not in he)

bad = copy.deepcopy(BASE)
bad["tasks"][0]["depends_on"] = ["T3"]
rb = mkrun("badplan", bad)
bp(rb)
wj(os.path.join(rb, "build", "schedule.json"), {"errors": ["x"], "tasks": []})
run(os.path.join(S, "render_report.py"), rb)
check("render: a plan with errors is not shown", "Build plan" not in read(os.path.join(rb, "report.html")))

nop = re.sub(r"## What to do next\n.*?(?=\n## )", "", rep, flags=re.S)
for nm, verdict, want_cmd, want_first in (("go", "Go", "/scout-build", False), ("pivot", "Pivot", "/scout-build", False), ("compare", "", "/scout-build", True)):
    d = mkrun("v-" + nm, None, report=nop, verdict=verdict)
    run(os.path.join(S, "render_report.py"), d)
    hv = read(os.path.join(d, "report.html"))
    check(f"render: {nm} without a plan highlights {want_cmd}" + (" after the full check" if want_first else ""),
          f'<p class="cmd"><code>{want_cmd}</code>' in hv and (("First, the full check" in hv) == want_first) and "What to do next" in hv)
d = mkrun("v-kill", None, report=nop, verdict="Kill")
run(os.path.join(S, "render_report.py"), d)
hk = read(os.path.join(d, "report.html"))
check("render: Kill has no build banner but still says what to do next", 'class="next"' not in hk and "What to do next" in hk and "/scout-compare" in hk)
rc, o, e = run(os.path.join(S, "render_report.py"), r1, d, "--out", os.path.join(T, "ov.html"))
ho = read(os.path.join(T, "ov.html"))
check("render: overview header has one highlighted next step", ho.split("</header>")[0].count('class="next"') == 1)

# ---- skill text ----
sk = read(os.path.join(SK, "SKILL.md"))
ho_ = read(os.path.join(SK, "references/build-handoff.md"))
check("SKILL: highlights /scout-build after the report link", "Highlight the build step" in sk and "**Next step → /scout-build**" in sk)
check("SKILL: build mode uses the catalogue, check_repos and a design skill", "repo-catalog.json" in sk and "check_repos.py" in sk and "design skill" in sk)
check("handoff: architecture rules and repo rules documented", "## 3. Architecture" in ho_ and "Deterministic core, AI at the edges" in ho_ and "Never recommend a repository you have not checked" in ho_)
check("handoff: section numbers referenced by SKILL exist", all(f"## {n}." in ho_ for n in (6, 8)))
check("wrapper: /scout-build exists and ends with What to do next", os.path.exists(os.path.join(ROOT, ".claude/skills/scout-build/SKILL.md"))
      and "What to do next" in read(os.path.join(ROOT, ".claude/skills/scout-build/SKILL.md")))
m = re.search(r"^description:\s*(.+)$", sk, re.M)
desc = json.loads(m.group(1)) if m and m.group(1).startswith('"') else (m.group(1) if m else "")
check("SKILL: description within 1024 characters (as parsed)", m and len(desc) <= 1024, len(desc))
check("SKILL: description mentions architecture and open-source repos", "architecture" in desc and "open-source" in desc)

shutil.rmtree(T, ignore_errors=True)
print(f"\n{sum(RESULTS)}/{len(RESULTS)} passed")
sys.exit(0 if all(RESULTS) else 1)
