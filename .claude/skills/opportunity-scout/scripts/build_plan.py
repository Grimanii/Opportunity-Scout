#!/usr/bin/env python3
"""Check and schedule a build hand-off plan (references/build-handoff.md).

Usage:
    python3 build_plan.py <RUN> [--now 2026-12-04T19:30] [--md <RUN>/build/build-plan.md]

Reads <RUN>/build/build-plan.json, checks it, schedules every open task (dependencies,
one task at a time per person, rest windows), and writes <RUN>/build/build-plan.md and
<RUN>/build/schedule.json. With --now during the event, done tasks are skipped and the
rest is scheduled from now; if the work no longer fits before the feature freeze, the
cut list is applied in order and the cuts are reported. Before the build start it notes
that code must wait (event rule: new work only).

Exit 0 = plan OK (warnings allowed), 1 = errors to fix, 2 = cannot read the plan.
Standard library only.
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime, timedelta

sys.dont_write_bytecode = True  # keep the installed skill folder free of __pycache__
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from normalize import parse_time  # noqa: E402

MILESTONES = ["skeleton", "real", "proof", "freeze", "polish", "demo"]
AFTER_FREEZE_OK = {"polish", "demo"}
DATA_STATUS = {"verified", "needs-key", "partner", "blocked", "unchecked", "synthetic"}
CATALOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "repo-catalog.json")
HEAVY = re.compile(r"(?i)\b(micro-?services?|kubernetes|k8s|kafka|service mesh|event sourcing|multi-region|graphql federation)\b")
UI_WORDS = re.compile(r"(?i)\b(streamlit|gradio|react|next(\.js)?|vite|svelte|vue|html|web|ui|page|dashboard|app)\b")
AI_WORDS = re.compile(r"(?i)\b(ai|llm|claude|gpt|model|agent|sdk|embedding|vision)\b")



def lst(x):
    return x if isinstance(x, list) else []


def dct(x):
    return x if isinstance(x, dict) else {}

def load_json(p, default=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def check_architecture(plan, comps, warns):
    """Light checks: the architecture is written down, simple, and covers every component."""
    arch = plan.get("architecture") if isinstance(plan.get("architecture"), dict) else None
    if not arch:
        warns.append("NO ARCHITECTURE: add 'architecture' (pattern, layers, flow, ai_role, decisions, after_event); see build-handoff.md section 3")
        return {}
    layers = [x for x in lst(arch.get("layers")) if isinstance(x, dict) and str(x.get("name") or "").strip()]
    names = {x["name"] for x in layers}
    if not layers:
        warns.append("architecture.layers is empty: name the 2-5 parts and what each runs on")
    elif len(layers) > 5:
        warns.append(f"architecture has {len(layers)} layers: more than 5 is a lot for one event; merge some")
    covered = set()
    for x in layers:
        if not str(x.get("tech") or "").strip():
            warns.append(f"layer '{x['name']}' has no tech")
        for c in lst(x.get("components")):
            if c not in comps:
                warns.append(f"layer '{x['name']}' lists unknown component '{c}'")
            covered.add(c)
        for t in lst(x.get("talks_to")):
            if t not in names:
                warns.append(f"layer '{x['name']}' talks to unknown layer '{t}'")
    for c in comps:
        if layers and c not in covered:
            warns.append(f"component '{c}' is in no architecture layer")
    if not [f for f in lst(arch.get("flow")) if str(f).strip()]:
        warns.append("architecture.flow is empty: write the happy path as 3-6 steps (input -> ... -> proof number on screen)")
    text = json.dumps(arch, ensure_ascii=False) + json.dumps(lst(plan.get("stack")), ensure_ascii=False)
    if AI_WORDS.search(text) and not str(arch.get("ai_role") or "").strip():
        warns.append("architecture.ai_role is missing: say what the AI does, what stays deterministic, and what happens if the AI call fails")
    for d in lst(arch.get("decisions")):
        if isinstance(d, dict) and not str(d.get("why") or "").strip():
            warns.append(f"decision '{d.get('choice')}' has no why")
    if not str(arch.get("after_event") or "").strip():
        warns.append("architecture.after_event is missing: judges ask how it scales; say what changes after the event")
    m = HEAVY.search(text)
    if m:
        warns.append(f"TOO HEAVY: '{m.group(0)}' in the architecture; one repo, one process and one command start is safer for a timed build")
    return arch


def check_repos(plan, bdir, warns):
    """Resolve recommended repos against the checked catalogue and check_repos.py results."""
    cat = {r["repo"].lower(): r for r in (load_json(CATALOG, {}) or {}).get("repos", []) if isinstance(r, dict) and r.get("repo")}
    checked = {r["repo"].lower(): r for r in load_json(os.path.join(bdir, "repos-checked.json"), []) or [] if isinstance(r, dict) and r.get("repo")}
    out = []
    for r in lst(plan.get("repos")):
        if not isinstance(r, dict) or not isinstance(r.get("repo"), str):
            continue
        key = r["repo"].strip().lower()
        base = dict(dct(cat.get(key)))
        ch = checked.get(key)
        if ch:
            base["licence"] = ch.get("licence") or base.get("licence")
            base["copyleft"] = ch.get("copyleft", base.get("copyleft", False))
            if not ch.get("exists"):
                warns.append(f"REPO NOT FOUND: {r['repo']} did not answer; remove it or fix the name")
        elif key not in cat:
            warns.append(f"REPO NOT CHECKED: {r['repo']} is not in the checked catalogue; run check_repos.py <RUN> before recommending it")
            base["licence"] = base.get("licence") or "unchecked"
        merged = dict(base, **{k: v for k, v in r.items() if v not in (None, "")})
        merged["url"] = "https://github.com/" + r["repo"].strip()
        if merged.get("copyleft") or re.match(r"(AGPL|GPL|LGPL)", str(merged.get("licence") or "")):
            warns.append(f"COPYLEFT: {r['repo']} is {merged.get('licence')}; call it as a service or use it as a reference, do not copy its code into a closed product")
        out.append(merged)
    ui = UI_WORDS.search(json.dumps(lst(plan.get("stack")), ensure_ascii=False) + json.dumps(dct(plan.get("architecture")), ensure_ascii=False))
    if ui and not any(x.get("kind") == "design-skill" for x in out):
        warns.append("NO DESIGN SKILL: the demo has a UI; add one design skill for the coding agent (e.g. pbakaus/impeccable or anthropics/skills frontend-design) and a polish task that uses it")
    declared = " ".join(map(str, lst(((dct(plan.get("rules"))) if isinstance(plan.get("rules"), dict) else {}).get("libraries_declared")))).lower()
    for x in out:
        short = x["repo"].split("/")[-1].lower().replace("-python", "").replace("-sdk", "")
        if x.get("kind") not in ("design-skill", "demo") and short not in declared and x["repo"].lower() not in declared:
            warns.append(f"declare {x['repo']} in rules.libraries_declared and the README (event rule: libraries are fine, but list them)")
    return out


def cmd(s):
    s = str(s or "")
    return f"`{s}`" if re.match(r"(npx|pip|npm|uv|brew|/plugin|git) ", s) and " or " not in s and " then " not in s else s


def tree(arch):
    """Plain-text diagram of the layers, following talks_to from the layers nothing points at."""
    layers = [x for x in lst(arch.get("layers")) if isinstance(x, dict) and x.get("name")]
    by = {x["name"]: x for x in layers}
    targets = {t for x in layers for t in lst(x.get("talks_to"))}
    roots = [x["name"] for x in layers if x["name"] not in targets] or [x["name"] for x in layers[:1]]
    lines, seen = [], set()

    def walk(n, depth):
        x = by.get(n)
        if not x:
            return
        label = f"{n} ({x.get('tech', '?')})"
        if n in seen:
            lines.append("      " * depth + ("└─▶ " if depth else "") + label + " ↺")
            return
        seen.add(n)
        lines.append("      " * depth + ("└─▶ " if depth else "") + label)
        for t in lst(x.get("talks_to")):
            walk(t, depth + 1)
    for r in roots:
        walk(r, 0)
    for x in layers:
        if x["name"] not in seen:
            walk(x["name"], 0)
    return lines


def num(x):
    if isinstance(x, bool):
        return None
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def when(s):
    return parse_time(s)  # time zones allowed: '+01:00' and 'Z' are converted to local time


def clock(start, h):
    return (start + timedelta(hours=h)).strftime("%a %H:%M") if start else f"h{h:.1f}"


def schedule(tasks, team, now_h):
    """List scheduling: topological order, each owner does one task at a time, skips rest."""
    free = {p["name"]: now_h for p in team}
    rest = {p["name"]: p.get("rest") for p in team}
    end, out = {}, {}
    done = {t["id"] for t in tasks if t.get("status") == "done"}
    pending = [t for t in tasks if t["id"] not in done]
    order, seen = [], set()
    while pending:
        ready = [t for t in pending if all(d in seen or d in done for d in t.get("depends_on", []))]
        if not ready:
            return None  # cycle
        for t in ready:
            order.append(t)
            seen.add(t["id"])
            pending.remove(t)
    for t in order:
        owners = list(free) if t["owner"] == "all" else [t["owner"]]
        dep_end = max([end.get(d, now_h) for d in t.get("depends_on", [])] + [now_h])
        s = max([dep_end] + [free[o] for o in owners])
        nb = num(t.get("not_before_h"))
        if nb is not None:
            s = max(s, nb)
        h = num(t.get("hours")) or 0
        if t.get("status") == "doing" and num(t.get("hours_left")) is not None:
            h = num(t.get("hours_left"))
        for o in owners:
            r = rest.get(o)
            if isinstance(r, list) and len(r) == 2 and num(r[0]) is not None and num(r[1]) is not None:
                if s < num(r[1]) and s + h > num(r[0]):
                    s = max(s, num(r[1]))
        e = s + h
        for o in owners:
            free[o] = e
        end[t["id"]] = e
        out[t["id"]] = (s, e)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--now")
    ap.add_argument("--md")
    a = ap.parse_args()
    bdir = os.path.join(a.run, "build")
    try:
        with open(os.path.join(bdir, "build-plan.json"), encoding="utf-8") as f:
            plan = json.load(f)
    except (OSError, ValueError) as e:
        print(f"ERROR: cannot read {bdir}/build-plan.json: {e}")
        sys.exit(2)
    if not isinstance(plan, dict):
        print("ERROR: build-plan.json must be an object")
        sys.exit(2)
    errors, warns, notes = [], [], []

    tb = plan.get("timebox") if isinstance(plan.get("timebox"), dict) else {}
    start, freeze, submit = when(tb.get("start")), when(tb.get("freeze")), when(tb.get("submit"))
    if not (start and freeze and submit):
        errors.append("timebox needs start, freeze and submit as ISO times (e.g. 2026-12-04T19:30)")
    elif not start < freeze <= submit:
        errors.append("timebox must satisfy start < freeze <= submit")
    total_h = (submit - start).total_seconds() / 3600 if start and submit else None
    freeze_h = (freeze - start).total_seconds() / 3600 if start and freeze else None

    team = [p for p in lst(plan.get("team")) if isinstance(p, dict) and isinstance(p.get("name"), str) and p["name"].strip()]
    if not team:
        errors.append("team must list at least one person with a name")
    names = {p["name"] for p in team}
    if not plan.get("team_from_profile", False):
        warns.append("TEAM GUESSED: scout/team.md is empty, so owners are placeholders. Fill it in and re-plan.")

    for k in ("goal",):
        if not str(plan.get(k) or "").strip():
            errors.append(f"'{k}' is missing")
    pn = plan.get("proof_number") if isinstance(plan.get("proof_number"), dict) else {}
    if not str(pn.get("metric") or "").strip():
        errors.append("proof_number.metric is missing: the demo must show one number")
    if not str(pn.get("baseline") or "").strip():
        warns.append("proof_number.baseline is missing: say what the number is compared with")

    raw = plan.get("tasks") if isinstance(plan.get("tasks"), list) else []
    tasks, ids = [], set()
    for i, t in enumerate(raw):
        if not isinstance(t, dict) or not isinstance(t.get("id"), str):
            errors.append(f"task #{i + 1} needs an id")
            continue
        if t["id"] in ids:
            errors.append(f"duplicate task id {t['id']}")
            continue
        ids.add(t["id"])
        t = dict(t)
        t["depends_on"] = [d for d in lst(t.get("depends_on")) if isinstance(d, str)] if isinstance(t.get("depends_on"), list) else []
        h = num(t.get("hours"))
        if h is None or h <= 0:
            errors.append(f"{t['id']}: hours must be a positive number")
            t["hours"] = 0
        elif h > 3:
            warns.append(f"{t['id']}: {h:g} h is too big for one task; split it into pieces of 3 h or less")
        if not isinstance(t.get("owner"), str) or (t["owner"] not in names and t["owner"] != "all"):
            errors.append(f"{t['id']}: owner '{t.get('owner')}' is not in team (or 'all')")
        if t.get("milestone") not in MILESTONES:
            errors.append(f"{t['id']}: milestone must be one of {', '.join(MILESTONES)}")
        if not str(t.get("done_when") or "").strip():
            warns.append(f"{t['id']}: add done_when (how someone else can check it is done)")
        t["status"] = t.get("status") if t.get("status") in ("todo", "doing", "done") else "todo"
        tasks.append(t)
    for t in tasks:
        for d in t["depends_on"]:
            if d not in ids:
                errors.append(f"{t['id']}: depends on unknown task {d}")
    if not tasks:
        errors.append("tasks is empty")
    if errors:
        for e in errors:
            print("ERROR:", e)
        sys.exit(1)

    now = when(a.now) if a.now else None
    if a.now and not now:
        sys.exit(f"--now must be an ISO time such as 2026-12-04T21:30 (got {a.now!r})")
    now_h = 0.0
    if now and start:
        now_h = (now - start).total_seconds() / 3600
        if now_h < 0:
            notes.append(f"BEFORE BUILD START: planning is fine, but write code only after {start.strftime('%a %H:%M')} (event rule: new work only). scaffold.py waits until then.")
            now_h = 0.0

    cut = []
    cut_list = [c for c in lst(plan.get("cut_list")) if isinstance(c, str)]
    sched = schedule(tasks, team, now_h)
    if sched is None:
        print("ERROR: task dependencies form a cycle")
        sys.exit(1)

    def late_tasks(sc):
        return [t for t in tasks if t["id"] in sc and t["milestone"] not in AFTER_FREEZE_OK and freeze_h is not None and sc[t["id"]][1] > freeze_h + 1e-9]

    # apply the cut list in order, but only cuts that make pre-freeze work finish earlier
    def lateness(sc):
        return max([sc[t["id"]][1] for t in late_tasks(sc)] or [0])

    skipped = []
    while late_tasks(sched) and cut_list:
        item = cut_list.pop(0)
        hit = [t for t in tasks if t["status"] != "done" and (re.search(rf"(?<![\w-]){re.escape(t['id'])}(?![\w-])", item)
               or (t.get("title") and str(t["title"]).lower() in item.lower()))]
        if not hit:
            skipped.append((item, "no matching task"))
            continue
        trial = [dict(t, status="done") if t in hit else dict(t, depends_on=[d for d in t["depends_on"] if d not in {x["id"] for x in hit}]) for t in tasks]
        tsched = schedule(trial, team, now_h)
        late_before = (len(late_tasks(sched)), lateness(sched))
        tasks_backup, tasks[:] = list(tasks), trial
        if tsched is not None and (len(late_tasks(tsched)), lateness(tsched)) < late_before:
            for t in tasks:
                if t["id"] in {x["id"] for x in hit}:
                    t["_cut"] = True
            cut.append((item, [t["id"] for t in hit]))
            sched = tsched
        else:
            tasks[:] = tasks_backup
            skipped.append((item, "would not help: the late work is on another person or path"))
    for i, why in skipped:
        notes.append(f"not cut: {i} ({why})")
    restmap = {p["name"]: p.get("rest") for p in team}
    for t in late_tasks(sched):
        hint = "cut scope, split it, or give part of it to someone with free time"
        r = restmap.get(t["owner"])
        if isinstance(r, list) and len(r) == 2 and num(r[0]) is not None and sched[t["id"]][0] >= num(r[1]) - 1e-9 and num(r[0]) >= now_h:
            hint += f"; or move {t['owner']}'s rest ({clock(start, num(r[0]))}-{clock(start, num(r[1]))[-5:]}) to after the freeze"
        errors.append(f"{t['id']} ({t['milestone']}, {t['owner']}) ends at {clock(start, sched[t['id']][1])}, after the feature freeze {clock(start, freeze_h)}: {hint}")

    ms = {m.get("id"): num(m.get("due_h")) for m in lst(plan.get("milestones")) if isinstance(m, dict)}
    for mid, due in ms.items():
        ts = [sched[t["id"]][1] for t in tasks if t["milestone"] == mid and t["id"] in sched]
        if due is not None and ts and max(ts) > due + 1e-9:
            warns.append(f"milestone '{mid}' is due at {clock(start, due)} but its last task ends at {clock(start, max(ts))}")
    if not any(t["milestone"] == "skeleton" for t in tasks):
        warns.append("no 'skeleton' tasks: plan an ugly end-to-end version on fake data first")
    if not any(t["milestone"] == "demo" for t in tasks):
        warns.append("no 'demo' tasks: plan README, backup video and 3 timed rehearsals")
    for p in team:
        load = sum(num(t["hours"]) or 0 for t in tasks if t["owner"] in (p["name"], "all") and not t.get("_cut"))
        cap = num(p.get("hours"))
        if cap is not None and load > 0.8 * cap + 1e-9:
            warns.append(f"{p['name']} has {load:g} h of tasks for {cap:g} h available; keep 20 % free")
    for d in lst(plan.get("data_sources")):
        if not isinstance(d, dict):
            continue
        st = d.get("status")
        if st not in DATA_STATUS:
            warns.append(f"data source '{d.get('name')}': status must be one of {', '.join(sorted(DATA_STATUS))}")
        elif st in ("unchecked", "blocked"):
            warns.append(f"DATA NOT CHECKED: '{d.get('name')}' is {st}; open it before relying on it, and keep the fallback ({d.get('fallback') or 'none given'})")
        elif st == "needs-key":
            warns.append(f"get an API key for '{d.get('name')}' at kickoff")
        if st != "synthetic" and not str(d.get("fallback") or "").strip():
            warns.append(f"data source '{d.get('name')}' has no fallback")
    comps = [c.get("id") for c in lst(plan.get("components")) if isinstance(c, dict) and c.get("id")]
    arch = check_architecture(plan, comps, warns)
    repos = check_repos(plan, bdir, warns)
    rvf = plan.get("real_vs_faked") if isinstance(plan.get("real_vs_faked"), dict) else {}
    if not rvf.get("faked"):
        warns.append("real_vs_faked.faked is empty: say what is simulated, or confirm nothing is")
    if not plan.get("cut_list"):
        warns.append("cut_list is empty: decide now what to drop first if you fall behind")
    if not any("video" in str(x).lower() for x in lst(plan.get("demo_safety"))):
        warns.append("demo_safety has no backup video")

    # ---- write schedule.json and build-plan.md ----
    rows = sorted(((sched[t["id"]][0], sched[t["id"]][1], t) for t in tasks if t["id"] in sched), key=lambda x: (x[0], x[2]["id"]))
    sj = {"total_h": total_h, "freeze_h": freeze_h, "now_h": now_h, "start": tb.get("start"),
          "tasks": [{"id": t["id"], "title": t.get("title", ""), "owner": t["owner"], "milestone": t["milestone"], "start_h": round(s, 2), "end_h": round(e, 2)} for s, e, t in rows],
          "cut": [{"item": i, "tasks": ts} for i, ts in cut], "warnings": warns, "errors": errors, "notes": notes,
          "architecture": arch, "diagram": tree(arch) if arch else [], "repos": repos}
    with open(os.path.join(bdir, "schedule.json"), "w", encoding="utf-8") as f:
        json.dump(sj, f, indent=1, ensure_ascii=False)
    L = [f"# Build plan: {plan.get('goal')}", ""]
    L += [f"**The demo must prove:** {pn.get('metric')} (compared with: {pn.get('baseline') or 'unknown'}). How: {pn.get('how_computed') or 'unknown'}.", ""]
    L += [f"**Time:** build starts {clock(start, 0)}, feature freeze {clock(start, freeze_h)}, submit {clock(start, total_h)}.", ""]
    for n in notes:
        L += [f"> {n}", ""]
    if cut:
        L += ["## Cut to fit before the freeze", ""] + [f"- {i}" + (f" (tasks {', '.join(ts)})" if ts else " (no matching task)") for i, ts in cut] + [""]
    L += ["## Who does what " + ("next" if now_h > 0 else "first"), ""]
    for p in team:
        mine = [r for r in rows if r[2]["owner"] in (p["name"], "all")]
        if mine:
            s, e, t = mine[0]
            L.append(f"- **{p['name']}** ({p.get('role', '')}): {t.get('title')} ({clock(start, s)}-{clock(start, e)[-5:]}), done when {t.get('done_when', '')}")
    L += ["", "## Schedule", "", "| Start | End | Task | Owner | Milestone | Done when |", "|---|---|---|---|---|---|"]
    for s, e, t in rows:
        L.append(f"| {clock(start, s)} | {clock(start, e)} | {t['id']} {t.get('title', '')} | {t['owner']} | {t['milestone']} | {t.get('done_when', '')} |")
    if arch:
        L += ["", "## Architecture", "", f"**Pattern:** {arch.get('pattern') or 'unknown'}", "", "```"] + tree(arch) + ["```"]
        if arch.get("flow"):
            L += ["", "Happy path:", ""] + [f"{i}. {f}" for i, f in enumerate(arch["flow"], 1)]
        if arch.get("ai_role"):
            L += ["", f"**What the AI does (and what it does not):** {arch['ai_role']}"]
        dec = [d for d in lst(arch.get("decisions")) if isinstance(d, dict)]
        if dec:
            L += ["", "| Decision | Why | Instead of |", "|---|---|---|"] + [f"| {d.get('choice', '')} | {d.get('why', '')} | {d.get('instead_of', '')} |" for d in dec]
        if arch.get("after_event"):
            L += ["", f"**After the event (how it scales):** {arch['after_event']}"]
    if repos:
        L += ["", "## Open-source to use", "", "Checked: each repository exists and its licence was read from the repository. Design skills are instructions for your coding agent; read one before installing it.", "",
              "| Repository | What for | When | Who | Licence | Install |", "|---|---|---|---|---|---|"]
        L += [f"| [{x['repo']}]({x['url']}) | {x.get('use', '')} | {x.get('when', '')} | {x.get('owner', '')} | {x.get('licence', 'unchecked')} | {cmd(x.get('install', ''))} |" for x in repos]
    L += ["", "## Stack", "", "| Part | Choice | Why |", "|---|---|---|"]
    L += [f"| {x.get('part', '')} | {x.get('choice', '')} | {x.get('why', '')} |" for x in lst(plan.get("stack")) if isinstance(x, dict)]
    L += ["", "## Data", "", "| Source | Use | Status | Licence | Fallback |", "|---|---|---|---|---|"]
    L += [f"| {d.get('name', '')} {d.get('url', '')} | {d.get('use', '')} | {d.get('status', '')} | {d.get('licence', '')} | {d.get('fallback', '')} |" for d in lst(plan.get("data_sources")) if isinstance(d, dict)]
    L += ["", "## Real vs. faked (say this in the demo)", "", f"- Real: {', '.join(map(str, lst(rvf.get('real')))) or 'unknown'}", f"- Faked: {', '.join(map(str, lst(rvf.get('faked')))) or 'nothing'}"]
    L += ["", "## If you fall behind, drop in this order", ""] + [f"{i}. {c}" for i, c in enumerate(lst(plan.get("cut_list")), 1)]
    L += ["", "## Demo safety", ""] + [f"- {x}" for x in lst(plan.get("demo_safety"))]
    rules = plan.get("rules") if isinstance(plan.get("rules"), dict) else {}
    L += ["", "## Event rules", "", f"- New work only: {rules.get('new_work_only', 'unknown')}", f"- Libraries declared: {', '.join(map(str, lst(rules.get('libraries_declared')))) or 'none'}"]
    if plan.get("expert_questions"):
        L += ["", "## Questions for the experts", ""] + [f"- {q}" for q in plan["expert_questions"]]
    if warns:
        L += ["", "## Warnings", ""] + [f"- {w}" for w in warns]
    with open(a.md or os.path.join(bdir, "build-plan.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    for n in notes:
        print("NOTE:", n)
    for i, ts in cut:
        print(f"CUT: {i}" + (f" -> tasks {', '.join(ts)}" if ts else " (no matching task)"))
    for w in warns:
        print("WARNING:", w)
    for e in errors:
        print("ERROR:", e)
    last = max((e for s, e, t in rows if t["milestone"] not in AFTER_FREEZE_OK), default=0)
    print(f"{'FAIL' if errors else 'OK'}: {len(rows)} tasks scheduled; pre-freeze work ends {clock(start, last)}, freeze {clock(start, freeze_h)}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
