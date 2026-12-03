#!/usr/bin/env python3
"""Create the starter repo for a checked build plan (references/build-handoff.md section 8).

Usage:
    python3 scaffold.py <RUN> --to <folder> [--now 2026-12-04T19:45] [--build-started]

Writes README.md, docs/PLAN.md, docs/TASKS.md, docs/DEMO.md, data/README.md,
.env.example, .gitignore and one folder per component (with a README stating its
owner, interface and tasks). Never overwrites a file: existing files are listed as kept.
Refuses (exit 3) before timebox.start, because many events allow only work done during
the event; pass --build-started if the build has officially started.
Run build_plan.py first (it must exit 0). Standard library only; writes no code.
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime

sys.dont_write_bytecode = True  # keep the installed skill folder free of __pycache__
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from normalize import parse_time  # noqa: E402



def lst(x):
    return x if isinstance(x, list) else []


def dct(x):
    return x if isinstance(x, dict) else {}

def load(p, default=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f) if p.endswith(".json") else f.read()
    except (OSError, ValueError):
        return default


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")[:40] or "part"


def section(md, pat):
    m = re.search(rf"^## [^\n]*{pat}[^\n]*\n(.*?)(?=^## |\Z)", md or "", re.S | re.M | re.I)
    return m.group(1).strip() if m else ""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--to", required=True)
    ap.add_argument("--now")
    ap.add_argument("--build-started", action="store_true")
    a = ap.parse_args()
    plan = load(os.path.join(a.run, "build", "build-plan.json"))
    sched = load(os.path.join(a.run, "build", "schedule.json"))
    if not isinstance(plan, dict) or not isinstance(sched, dict):
        sys.exit("run build_plan.py first: build/build-plan.json and build/schedule.json are needed")
    if sched.get("errors"):
        sys.exit("build_plan.py reported errors; fix the plan first")
    tb = dct(plan.get("timebox"))
    start = parse_time(tb.get("start"))
    now = parse_time(a.now) if a.now else datetime.now()
    if not now:
        sys.exit(f"--now must be an ISO time such as 2026-12-04T19:45 (got {a.now!r})")
    if start and now < start and not a.build_started:
        print(f"WAIT: the build starts {start.strftime('%a %d %b %H:%M')}. Many events allow only work done during the event, "
              "so the starter repo is created after that. Re-run then, or pass --build-started if it has started.")
        sys.exit(3)

    report = load(os.path.join(a.run, "report.md"), "") or ""
    team = [p for p in lst(plan.get("team")) if isinstance(p, dict)]
    tasks = {t["id"]: t for t in lst(plan.get("tasks")) if isinstance(t, dict) and "id" in t}
    rows = [t for t in lst(sched.get("tasks")) if isinstance(t, dict)]
    rvf = dct(plan.get("real_vs_faked"))
    rules = dct(plan.get("rules"))
    pn = dct(plan.get("proof_number"))
    data = [d for d in lst(plan.get("data_sources")) if isinstance(d, dict)]
    comps = [c for c in lst(plan.get("components")) if isinstance(c, dict)]
    arch = sched.get("architecture") if isinstance(sched.get("architecture"), dict) else {}
    repos = [r for r in lst(sched.get("repos")) if isinstance(r, dict) and r.get("repo")]
    li = lambda xs: "\n".join(f"- {x}" for x in xs) or "- none"

    files = {}
    files["README.md"] = f"""# {plan.get('goal', 'Project')}

Built during the event, starting {tb.get('start', 'unknown')}. All code in this repository was written during the event.

## The problem

{section(report, 'Problem brief') or 'See docs/PLAN.md.'}

## What it does

The demo shows **{pn.get('metric', 'unknown')}**, compared with {pn.get('baseline', 'unknown')}.

## How to run

```
# fill in the one command that starts the demo
```

## Real vs. mocked

Real:
{li(lst(rvf.get('real')))}

Mocked or simulated:
{li(lst(rvf.get('faked')))}

## Data and licences

{li(f"{d.get('name')}: {d.get('url', '')} ({d.get('licence', 'licence unknown')})" for d in data)}

## How it fits together

{arch.get('pattern', 'See docs/PLAN.md.')}

```
{chr(10).join(lst(sched.get('diagram'))) or 'see docs/PLAN.md'}
```

## Libraries used

{li(lst(rules.get('libraries_declared')))}

## Open-source we build on

{li(f"[{r.get('repo')}](https://github.com/{r.get('repo')}): {r.get('use', '')} ({r.get('licence', 'licence unchecked')})" for r in repos)}

## Team

{li(f"{p.get('name')}: {p.get('role', '')}" for p in team)}
"""
    md = load(os.path.join(a.run, "build", "build-plan.md"), "") or ""
    files["docs/PLAN.md"] = md or "# Plan\n\nRun build_plan.py to generate this file.\n"
    tl = ["# Tasks", "", "Tick a box when the task's 'done when' is true. /scout-build replan reads these boxes.", ""]
    for p in team:
        mine = [r for r in rows if r.get("owner") in (p.get("name"), "all")]
        tl += [f"## {p.get('name')} ({p.get('role', '')})", ""]
        tl += [f"- [ ] {r['id']} {r.get('title', '')}: done when {tasks.get(r['id'], {}).get('done_when', '')}" for r in mine] or ["- (no tasks)"]
        tl.append("")
    files["docs/TASKS.md"] = "\n".join(tl)
    files["docs/DEMO.md"] = "# Demo script\n\n" + (section(report, "Demo script") or "Write the 2-3 minute script here (playbook section 7).") + "\n"
    files["data/README.md"] = "# Data\n\n| Source | Use | Status | Licence | Fallback |\n|---|---|---|---|---|\n" + "\n".join(
        f"| {d.get('name', '')} {d.get('url', '')} | {d.get('use', '')} | {d.get('status', '')} | {d.get('licence', '')} | {d.get('fallback', '')} |" for d in data) + \
        "\n\nKeep cached demo files here so the demo works without the network.\n"
    keys = [slug(d.get("name")).upper().replace("-", "_") + "_API_KEY=" for d in data if d.get("access") == "key" or d.get("status") == "needs-key"]
    files[".env.example"] = "# Copy to .env and fill in. Never commit .env.\n" + "\n".join(keys + ["AI_API_KEY="]) + "\n"
    files[".gitignore"] = ".env\n.venv/\n__pycache__/\nnode_modules/\n.DS_Store\ndata/raw/\n"
    for c in comps:
        d = slug(c.get("id") or c.get("name"))
        mine = [t for t in tasks.values() if t.get("component") == c.get("id")]
        files[f"{d}/README.md"] = (f"# {c.get('name', d)}\n\nOwner: {c.get('owner', 'unknown')}\n\nInterface (keep it stable; others build against it):\n\n```\n{c.get('interface', 'unknown')}\n```\n\nTasks:\n\n"
                                   + (li(f"{t['id']} {t.get('title', '')}" for t in mine)) + "\n")

    root = os.path.abspath(a.to)
    made, kept = [], []
    for rel, body in files.items():
        p = os.path.join(root, rel)
        if os.path.exists(p):
            kept.append(rel)
            continue
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(body)
        made.append(rel)
    print(f"starter repo in {root}: {len(made)} files created" + (f", {len(kept)} existing files kept: {', '.join(kept)}" if kept else ""))
    for m in made:
        print("  +", m)


if __name__ == "__main__":
    main()
