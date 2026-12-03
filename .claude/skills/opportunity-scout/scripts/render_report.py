#!/usr/bin/env python3
"""Turn one or more scout runs into a single, self-contained visual report page (HTML).

Usage:
    python3 render_report.py <RUN> [--out <RUN>/report.html] [--title "Opportunity report"]
    python3 render_report.py <RUN1> <RUN2> ... --out scout/overview.html [--title "Idea ranking"]
    add --artifact to write page content only, for publishing as a Claude artifact

One run gives a one-idea page. Several runs give a ranking page with every idea's
findings below it. Reads out.json (required), and when present report.md, brief.json,
competitors.json and evidence/*.json. Writes plain-language HTML with no scripts and no
external files except optional Google Fonts (it falls back to system fonts offline), so
the page can be opened in a browser or published as an artifact. All text from the run
is HTML-escaped; only http(s) links are kept. Standard library only.
"""
import argparse
import glob
from datetime import datetime, timedelta
import html
import json
import os
import re
import sys

sys.dont_write_bytecode = True  # keep the installed skill folder free of __pycache__
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from rank_ideas import selection  # same formula as the ranking table
except Exception:  # pragma: no cover - rank_ideas missing or broken
    selection = None

VERDICT = {
    "Go": ("Build it", "go", "The evidence supports building this as described."),
    "Go-narrow": ("Build a narrower version", "narrow", "Worth building, but only for the narrow wedge below."),
    "Pivot": ("Change direction", "pivot", "The idea as stated is weak; the wedge below is the better bet."),
    "Kill": ("Drop it", "kill", "The evidence says this is not worth the time."),
}
FACTORS = {
    "gap_severity": ("How big the unmet need is", "Do users complain about what exists today?"),
    "distribution": ("Can you reach the buyers", "Do you have a warm way in to the people who pay?"),
    "open_space": ("Room left by competitors", "How much space the closest competitors leave open."),
    "unfair_advantage": ("Your edge", "Something you have that others cannot easily copy."),
    "buildability": ("Can you build it in time", "Can a working demo be built in the timebox?"),
    "switching_ease": ("How easy it is to switch to you", "Can a customer try it without ripping out what they use?"),
}
LONG = [  # key, question, answers for (high, mid, low), higher_is_good
    ("problem_reality", "Is this a real problem?", ("Yes, people pay to solve it", "Partly", "Not proven"), True),
    ("ai_wrapper_risk", "Is it just an AI wrapper?", ("Mostly a wrapper", "Partly", "No, there is real substance"), False),
    ("scalability", "Will it scale?", ("Likely", "Maybe", "Doubtful"), True),
    ("durability_5y", "Still valuable in 5 years?", ("Likely", "Uncertain", "Unlikely"), True),
]
URL = re.compile(r"https?://[^\s<>\"')\]|]+")
E = lambda s: html.escape(str(s if s is not None else ""), quote=True)



def lst(x):
    return x if isinstance(x, list) else []


def dct(x):
    return x if isinstance(x, dict) else {}

def jload(p, default=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def pct(x):
    v = num(x)
    return "unknown" if v is None else f"{round(v * 100)} %"


def fmtn(x):
    v = num(x)
    return "n/a" if v is None else f"{v:.0f}"


def safe_url(u):
    u = str(u or "").strip()
    return u if re.match(r"^https?://[^\s<>\"']+$", u) else ""


def link(u, text=None):
    u = safe_url(u)
    if not u:
        return E(text or "")
    if not text:
        host, _, path = re.sub(r"^https?://(www\.)?", "", u).partition("/")
        text = host + ("/…" if path.strip("/") else "")
    return f'<a href="{E(u)}" rel="noopener" title="{E(u)}">{E(text)}</a>'


def inline(s):
    """Escape, then apply **bold**, `code`, [text](url) and bare URLs."""
    out, pos = [], 0
    pat = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)|(https?://[^\s<>\"')\]|]+)")
    for m in pat.finditer(s):
        out.append(_fmt(s[pos:m.start()]))
        out.append(link(m.group(2), m.group(1)) if m.group(1) else link(m.group(3).rstrip(".,;:")) + E(m.group(3)[len(m.group(3).rstrip(".,;:")):]))
        pos = m.end()
    out.append(_fmt(s[pos:]))
    return "".join(out)


def _fmt(t):
    t = E(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    return t


def md(text):
    """Small Markdown subset -> HTML: paragraphs, lists, tables, ### headings."""
    lines, out, i = (text or "").splitlines(), [], 0
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln.strip() or ln.strip().startswith("<!--"):
            i += 1
            continue
        if ln.lstrip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                    rows.append(cells)
                i += 1
            if rows:
                head, body = rows[0], rows[1:]
                if not any(head):
                    head = [""] * len(head)
                th = "".join(f"<th>{inline(c)}</th>" for c in head)
                tb = "".join("<tr>" + "".join(f'<td data-l="{E(head[k] if k < len(head) else "")}">{inline(c)}</td>' for k, c in enumerate(r)) + "</tr>" for r in body)
                out.append(f'<div class="scroll"><table class="stack"><thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table></div>')
            continue
        m = re.match(r"^\s*(?:[-*]|(\d+)[.)])\s+(.*)", ln)
        if m:
            tag = "ol" if m.group(1) else "ul"
            items = []
            while i < len(lines):
                m2 = re.match(r"^\s*(?:[-*]|(\d+)[.)])\s+(.*)", lines[i])
                if not m2:
                    break
                if m2.group(2).strip():
                    items.append(f"<li>{inline(m2.group(2).strip())}</li>")
                i += 1
            if items:
                out.append(f"<{tag}>{''.join(items)}</{tag}>")
            continue
        h = re.match(r"^#{3,6}\s+(.*)", ln)
        if h:
            out.append(f"<h4>{inline(h.group(1))}</h4>")
            i += 1
            continue
        para = []
        while i < len(lines) and lines[i].strip() and not re.match(r"^\s*([-*]|\d+[.)]|\||#)", lines[i]):
            para.append(lines[i].strip().lstrip("> ").strip("_"))
            i += 1
        if para:
            out.append(f"<p>{inline(' '.join(para))}</p>")
        else:
            i += 1
    return "\n".join(out)


def sections(report):
    secs, cur, buf = {}, None, []
    for ln in (report or "").splitlines():
        if ln.startswith("## "):
            if cur is not None:
                secs[cur] = "\n".join(buf).strip()
            cur, buf = ln[3:].strip(), []
        elif cur is not None:
            buf.append(ln)
    if cur is not None:
        secs[cur] = "\n".join(buf).strip()
    return secs


def find(secs, pattern):
    for h, b in secs.items():
        if re.search(pattern, h, re.I):
            return b
    return ""


def tldr_items(secs):
    items = {}
    for ln in find(secs, r"tl;?dr|summary|sammanfattning").splitlines():
        for m in re.finditer(r"\*\*([^*]+?):?\*\*:?\s*(.*?)(?=\s·\s\*\*|$)", ln):
            items[m.group(1).strip().rstrip(":").lower()] = m.group(2).strip().lstrip("—-– ").strip()
    return items


def clean_out(o):
    """Coerce out.json fields to the types the page expects (junk becomes unknown, never a crash)."""
    c = num(o.get("chance"))
    d = dict(o)
    d["chance"] = c
    for k in ("p10", "p90"):
        d[k] = num(o.get(k)) if num(o.get(k)) is not None else c
    for k in ("factors", "sensitivity", "long_term"):
        d[k] = o.get(k) if isinstance(o.get(k), dict) else {}
    d["long_term"] = {k: v for k, v in d["long_term"].items() if isinstance(v, dict)}
    d["factors"] = {k: v for k, v in d["factors"].items() if not isinstance(v, (dict, list))}
    d["sensitivity"] = {k: num(v) or 0 for k, v in d["sensitivity"].items()}
    d["competitors"] = [x for x in o.get("competitors") if isinstance(x, dict)] if isinstance(o.get("competitors"), list) else []
    d["long_term_flags"] = [str(x) for x in o.get("long_term_flags") if isinstance(x, str)] if isinstance(o.get("long_term_flags"), list) else []
    d["confidence"] = o.get("confidence") if isinstance(o.get("confidence"), str) else "unknown"
    d["hackathon_fit"] = num(o.get("hackathon_fit"))
    d["long_term_score"] = num(o.get("long_term_score"))
    rc = o.get("rule_compliance")
    d["rule_compliance"] = rc if isinstance(rc, (str, bool)) else "UNKNOWN"
    d["idea"] = o.get("idea") if isinstance(o.get("idea"), str) else ""
    return d


def load_run(path):
    run = path if os.path.isdir(path) else os.path.dirname(path) or "."
    out = jload(os.path.join(run, "out.json"))
    if not isinstance(out, dict) or num(out.get("chance")) is None:
        sys.exit(f"{run}: out.json missing or has no chance (run score.py first)")
    out = clean_out(out)
    report = ""
    try:
        report = open(os.path.join(run, "report.md"), encoding="utf-8").read()
    except OSError:
        pass
    ev = {}
    for f in sorted(glob.glob(os.path.join(run, "evidence", "*.json"))):
        d = jload(f)
        if isinstance(d, dict):
            for k in ("kill_arguments", "pains"):
                if k in d and not isinstance(d[k], list):
                    d[k] = []
            ev[os.path.basename(f)[:-5]] = d
    comp = jload(os.path.join(run, "competitors.json"), {}) or {}
    brief = jload(os.path.join(run, "brief.json"), {})
    brief = {k: v for k, v in brief.items() if isinstance(v, (str, int, float))} if isinstance(brief, dict) else {}
    app = comp.get("appendix") if isinstance(comp, dict) else []
    app = [a for a in app if isinstance(a, dict)] if isinstance(app, list) else []
    plan = jload(os.path.join(run, "build", "build-plan.json"))
    sched = jload(os.path.join(run, "build", "schedule.json"))
    if not isinstance(plan, dict) or not isinstance(sched, dict) or sched.get("errors"):
        plan, sched = None, None  # only show a plan that build_plan.py accepted
    return {"dir": run, "out": out, "brief": brief, "report": report, "secs": sections(report), "ev": ev, "appendix": app,
            "plan": plan, "sched": sched}


def verdict_of(r):
    t = tldr_items(r["secs"]).get("verdict", "")
    m = re.search(r"(?<![\w-])(Go-narrow|Go|Pivot|Kill)(?![\w-])", t)
    if m:
        why = re.sub(r"^\W*(Go-narrow|Go|Pivot|Kill)\W*", "", t).strip()
        return m.group(1), why
    return None, ""


def plain(t):
    """Strip internal tokens from judge text so a non-technical reader can follow it."""
    t = str(t or "")
    t = re.sub(r"\bSkeptic (wrapper_test|five_year_test|scale_test)( verdict)?:?\s*", "", t)
    t = re.sub(r"\s*Flag [A-Z0-9-]+(?: [A-Z0-9-]+)*\.", "", t)
    t = re.sub(r"^inferred:\s*", "Estimate, no direct source: ", t)
    t = re.sub(r"\bskeptic FPC verdict\s*=\s*", "the critic's verdict: ", t, flags=re.I)
    t = re.sub(r"\bFPC\b", "feature, product or company", t)
    t = re.sub(r"\b[Ss]keptic\b", "critic", t)
    t = re.sub(r"\b([a-z]+)_([a-z0-9]+)\b", lambda m: m.group(1) + " " + m.group(2), t)
    return t.strip()


def bar(v, mx=10, cls=""):
    v = num(v)
    w = 0 if v is None else max(0, min(100, v / mx * 100))
    return f'<span class="bar {cls}"><i style="width:{w:.1f}%"></i></span>'


def answer(key, v, labels, good_high):
    if v is None:
        return "Unknown", "unk"
    hi, mid, lo = labels
    if v >= 7:
        return hi, ("good" if good_high else "bad")
    if v >= 4:
        return mid, "mid"
    return lo, ("bad" if good_high else "good")


def meter(o):
    c, a, b = num(o.get("chance")) or 0, num(o.get("p10")) or 0, num(o.get("p90")) or 0
    mx = max(0.5, min(1.0, (int(b * 10) + 2) / 10))
    pos = lambda x: max(0, min(100, x / mx * 100))
    ticks = "".join(f'<span style="left:{pos(t / 10):.1f}%">{t * 10} %</span>' for t in range(0, int(mx * 10) + 1))
    return (f'<div class="meter" role="img" aria-label="Chance {pct(c)}, likely range {pct(a)} to {pct(b)}">'
            f'<div class="track"><i class="rng" style="left:{pos(a):.1f}%;width:{max(1, pos(b) - pos(a)):.1f}%"></i>'
            f'<i class="dot" style="left:{pos(c):.1f}%"></i><i class="base" style="left:{pos(0.10):.1f}%"></i></div>'
            f'<div class="ticks">{ticks}</div></div>'
            f'<p class="small">The dot is the best estimate, the shaded band the likely range. The thin line marks 10 %, a typical new idea.</p>')


MS_ORDER = ["skeleton", "real", "proof", "freeze", "polish", "demo"]
MS_LABEL = {"skeleton": "Ugly end-to-end", "real": "Real data", "proof": "Proof number", "freeze": "Freeze", "polish": "Polish", "demo": "Demo prep"}
KIND_LABEL = {"design-skill": "Design skill (for your coding agent)", "ui": "Interface", "app": "App framework", "charts": "Charts",
              "maps": "Maps", "ai": "AI", "backend": "Back end", "data": "Data", "domain-energy": "Domain library", "demo": "Demo and testing"}


def when(s):
    try:
        return datetime.fromisoformat(str(s).strip())
    except (TypeError, ValueError):
        return None


def clock(start, h):
    return (start + timedelta(hours=h)).strftime("%a %H:%M") if start else f"hour {h:g}"


def next_steps(r):
    """Numbered steps from the report's 'What to do next' section, else defaults from the verdict."""
    body = find(r["secs"], r"what to do next|next steps?|nästa steg")
    steps = [m.group(1).strip() for m in re.finditer(r"(?m)^\s*\d+[.)]\s+(.+)$", body)]
    if steps:
        return steps[:3]
    v = verdict_of(r)[0]
    idea = r["brief"].get("idea") or r["out"].get("idea") or "this idea"
    if v in ("Go", "Go-narrow", "Pivot"):
        return ["Make the build plan: `/scout-build` (10 min)", "Test the most sensitive factor with the people who would pay (today)", "Write the pitch: `/scout-pitch` (after the feature freeze)"]
    if v == "Kill":
        return ["Check other ideas instead: `/scout-compare \"idea A\" | \"idea B\"` (15 min)", "Note what to keep from this one (5 min)"]
    return [f'Run the full check: `/scout "{idea}"` (about 20 min)', "Then make the build plan: `/scout-build` (10 min)"]


def next_banner(r, now=None):
    """The one highlighted next step: (command, explanation[, command to run first]), or None for Kill."""
    v = verdict_of(r)[0]
    idea = r["brief"].get("idea") or r["out"].get("idea") or "this idea"
    if r.get("plan"):
        tb = dct(r["plan"].get("timebox"))
        start, submit = when(tb.get("start")), when(tb.get("submit"))
        now = now or datetime.now()
        if start and now < start:
            return ("/scout-build start", f"The build plan is ready. Start the build {start.strftime('%a %d %b %H:%M')}: this creates the starter repo and the first runnable version.")
        if submit and now > submit:
            return ("/scout-pitch", "The build window is over: polish the pitch and the judge answers.")
        return ("/scout-build replan", "During the build: tick done tasks in docs/TASKS.md, then re-plan to see what is late and what to cut.")
    if v in ("Go", "Go-narrow", "Pivot"):
        return ("/scout-build", "Turns this report into a build plan: architecture, checked open-source repos (design skills included) and who does what first. About 10 minutes.")
    if v == "Kill":
        return None
    return ("/scout-build", "Then /scout-build turns it into a build plan: architecture, checked open-source repos (design skills included) and who does what first.", f'/scout "{idea}"')


def next_html(r, full=True):
    b = next_banner(r)
    banner = ""
    if b:
        first = (f'<p class="first">First, the full check{" on the top idea" if not full else ""} (about 20 min): <code>{E(b[2])}</code></p>' if len(b) > 2 else "")
        banner = f'<div class="next"><p class="eyebrow">Next step</p><p class="cmd"><code>{E(b[0])}</code></p>{first}<p>{E(b[1])}</p></div>'

    if not full:
        return banner
    steps = "".join(f"<li>{inline(x)}</li>" for x in next_steps(r))
    return f'<section class="todo">{banner}<h3>What to do next</h3><ol class="steps">{steps}</ol></section>'


def arch_html(arch):
    layers = [x for x in lst(arch.get("layers")) if isinstance(x, dict) and x.get("name")]
    if not layers:
        return ""
    by = {x["name"]: x for x in layers}
    targets = {t for x in layers for t in lst(x.get("talks_to")) if isinstance(t, str)}
    order, seen = [], set()

    def walk(n, depth, parent):
        if n in seen or n not in by:
            return
        seen.add(n)
        order.append((by[n], depth, parent))
        for t in lst(by[n].get("talks_to")):
            if isinstance(t, str):
                walk(t, depth + 1, n)
    for x in layers:
        if x["name"] not in targets:
            walk(x["name"], 0, None)
    for x in layers:
        walk(x["name"], 0, None)
    callers = {}
    for x in layers:
        for t in lst(x.get("talks_to")):
            if isinstance(t, str):
                callers.setdefault(t, []).append(x["name"])
    boxes = []
    for x, d, parent in order:
        comps = ", ".join(map(str, lst(x.get("components"))))
        by_ = lst(callers.get(x["name"]))
        boxes.append(f'<div class="layer{" sub" if d else ""}" style="margin-left:{min(d, 3) * 28}px"><b>{E(x["name"])}</b><span>{E(x.get("tech", ""))}</span>'
                     + (f'<span class="small">used by {E(", ".join(by_))}</span>' if by_ else "")
                     + (f'<span class="small">parts: {E(comps)}</span>' if comps else "") + "</div>")
    flow = "".join(f"<li>{inline(str(f))}</li>" for f in lst(arch.get("flow")))
    dec = [d for d in lst(arch.get("decisions")) if isinstance(d, dict)]
    dec_t = ("<div class=\"scroll\"><table class=\"stack\"><thead><tr><th>Decision</th><th>Why</th><th>Instead of</th></tr></thead><tbody>"
             + "".join(f'<tr><td data-l="Decision">{E(d.get("choice"))}</td><td data-l="Why">{E(d.get("why"))}</td><td data-l="Instead of">{E(d.get("instead_of"))}</td></tr>' for d in dec)
             + "</tbody></table></div>") if dec else ""
    return (f'<h4>How it fits together</h4><p>{inline(str(arch.get("pattern") or ""))}</p>'
            f'<div class="archgrid"><div class="layers" role="img" aria-label="Architecture: {E(", ".join(x["name"] for x, _, _ in order))}">{"".join(boxes)}</div>'
            + (f'<div><p class="small">The happy path</p><ol>{flow}</ol></div>' if flow else "") + "</div>"
            + (f'<p class="callout"><b>What the AI does, and what it does not:</b> {inline(str(arch["ai_role"]))}</p>' if arch.get("ai_role") else "")
            + dec_t
            + (f'<p><b>After the event:</b> {inline(str(arch["after_event"]))}</p>' if arch.get("after_event") else ""))


def repos_html(repos):
    repos = [x for x in repos or [] if isinstance(x, dict) and x.get("repo")]
    if not repos:
        return ""
    groups = {}
    for x in repos:
        groups.setdefault(x.get("kind") or "other", []).append(x)
    keys = sorted(groups, key=lambda k: (k != "design-skill", list(KIND_LABEL).index(k) if k in KIND_LABEL else 99))
    out = ['<h4>Open-source to use</h4><p class="small">Each repository was checked: it exists and its licence was read from the repository itself. '
           'Design skills are instructions for your coding agent (for example Claude Code); read one before you install it.</p>']
    cards = []
    for k in keys:
        for x in groups[k]:
            lic = str(x.get("licence") or "unchecked")
            cl = x.get("copyleft") or re.match(r"(AGPL|GPL|LGPL)", lic)
            meta = " · ".join(E(v) for v in (MS_LABEL.get(x.get("when"), x.get("when")), x.get("owner")) if v)
            cards.append(f'<div class="repo{" ds" if k == "design-skill" else ""}"><p class="chip">{E(KIND_LABEL.get(k, k.title()))}</p>'
                         f'<p><b>{link(x.get("url") or "https://github.com/" + str(x["repo"]), str(x["repo"]))}</b></p>'
                         f'<p>{E(x.get("use", ""))}</p>'
                         + (f'<p class="small">{meta}</p>' if meta else "")
                         + f'<p class="small">Licence: <span class="{"bad" if cl else ""}">{E(lic)}</span>{" (use as a service, do not copy the code)" if cl else ""}</p>'
                         + (f'<p class="small">Install: <code>{E(x["install"])}</code></p>' if x.get("install") else "") + "</div>")
    out.append(f'<div class="repos">{"".join(cards)}</div>')
    return "".join(out)


def timeline_html(plan, sched):
    tasks = [t for t in lst(sched.get("tasks")) if isinstance(t, dict) and num(t.get("start_h")) is not None and num(t.get("end_h")) is not None]
    total = num(sched.get("total_h")) or max([num(t["end_h"]) for t in tasks] + [1])
    freeze, now_h = num(sched.get("freeze_h")), num(sched.get("now_h")) or 0
    start = when(sched.get("start"))
    if not tasks or total <= 0:
        return ""
    pos = lambda h: max(0.0, min(100.0, h / total * 100))
    team = [p for p in lst(plan.get("team")) if isinstance(p, dict) and p.get("name")]
    rows = []
    for p in team:
        segs = []
        for t in tasks:
            if t.get("owner") not in (p["name"], "all"):
                continue
            a, b = num(t["start_h"]), num(t["end_h"])
            ms = t.get("milestone") if t.get("milestone") in MS_ORDER else "real"
            tip = f'{t.get("id")} {t.get("title", "")}: {clock(start, a)}-{clock(start, b)[-5:]}'
            segs.append(f'<i class="seg m-{ms}" style="left:{pos(a):.2f}%;width:{max(.6, pos(b) - pos(a)):.2f}%" title="{E(tip)}"><span>{E(t.get("id"))}</span></i>')
        r = p.get("rest")
        if isinstance(r, list) and len(r) == 2 and num(r[0]) is not None and num(r[1]) is not None:
            segs.insert(0, f'<i class="rest" style="left:{pos(num(r[0])):.2f}%;width:{pos(num(r[1])) - pos(num(r[0])):.2f}%" title="rest"></i>')
        rows.append(f'<div class="trow"><div class="who"><b>{E(p["name"])}</b><span class="small">{E(p.get("role", ""))}</span></div><div class="lane">{"".join(segs)}</div></div>')
    step = 3 if total > 12 else 1
    ticks = "".join(f'<span style="left:{pos(h):.2f}%">{E(clock(start, h)[-5:] if h else clock(start, h))}</span>' for h in range(0, int(total) + 1, step))
    marks = (f'<i class="fz" style="left:{pos(freeze):.2f}%" title="feature freeze"></i>' if freeze is not None else "") + \
            (f'<i class="nowl" style="left:{pos(now_h):.2f}%" title="now"></i>' if now_h > 0 else "")
    legend = "".join(f'<span><i class="sw m-{m}"></i>{E(MS_LABEL[m])}</span>' for m in MS_ORDER if m != "freeze" and any(t.get("milestone") == m for t in tasks))
    legend += '<span><i class="sw rest"></i>Rest</span><span><i class="sw fzk"></i>Feature freeze</span>'
    table = "".join(f'<tr><td data-l="When">{E(clock(start, num(t["start_h"])))}-{E(clock(start, num(t["end_h"]))[-5:])}</td><td data-l="Task">{E(t.get("id"))} {E(t.get("title", ""))}</td>'
                    f'<td data-l="Who">{E(t.get("owner"))}</td><td data-l="Stage">{E(MS_LABEL.get(t.get("milestone"), t.get("milestone")))}</td></tr>' for t in tasks)
    return (f'<h4>Who does what, when</h4><p class="small">Each bar is one task (hover for the name). The dark line is the feature freeze ({E(clock(start, freeze) if freeze is not None else "unknown")}); only polish and demo work comes after it.</p>'
            f'<div class="scroll"><div class="tl" role="img" aria-label="Timeline of {len(tasks)} tasks for {len(team)} people">{"".join(rows)}'
            f'<div class="trow"><div></div><div class="lane axis"><div class="tticks">{ticks}</div></div></div>'
            f'<div class="ov">{marks}</div></div></div><p class="legend">{legend}</p>'
            f'<details><summary>All tasks as a table</summary><div class="scroll"><table class="stack"><thead><tr><th>When</th><th>Task</th><th>Who</th><th>Stage</th></tr></thead><tbody>{table}</tbody></table></div></details>')


def build_html(r):
    plan, sched = r.get("plan"), r.get("sched")
    if not plan or not sched:
        return ""
    pn = plan.get("proof_number") if isinstance(plan.get("proof_number"), dict) else {}
    tb = plan.get("timebox") if isinstance(plan.get("timebox"), dict) else {}
    start = when(tb.get("start"))
    team = {p.get("name"): p for p in lst(plan.get("team")) if isinstance(p, dict)}
    tasks = {t.get("id"): t for t in lst(plan.get("tasks")) if isinstance(t, dict)}
    firsts = []
    for name, p in team.items():
        mine = [t for t in lst(sched.get("tasks")) if isinstance(t, dict) and t.get("owner") in (name, "all")]
        if mine:
            t = mine[0]
            firsts.append(f'<li><b>{E(name)}</b> ({E(p.get("role", ""))}): {E(t.get("title"))}, {E(clock(start, num(t.get("start_h")) or 0))}. '
                          f'<span class="small">Done when {E((tasks.get(t.get("id")) or {}).get("done_when", ""))}</span></li>')
    sk = [num(t.get("end_h")) for t in lst(sched.get("tasks")) if isinstance(t, dict) and t.get("milestone") == "skeleton"]
    data = [d for d in lst(plan.get("data_sources")) if isinstance(d, dict)]
    st_cls = {"verified": "good", "synthetic": "mid", "partner": "mid", "needs-key": "mid", "blocked": "bad", "unchecked": "bad"}
    data_rows = "".join(f'<tr><td data-l="Source">{link(d.get("url"), str(d.get("name"))) if safe_url(d.get("url")) else E(d.get("name"))}</td><td data-l="Status"><span class="{st_cls.get(d.get("status"), "")}">{E(d.get("status"))}</span></td>'
                        f'<td data-l="If it fails">{E(d.get("fallback") or "-")}</td></tr>' for d in data)
    notes = []
    for n in lst(sched.get("notes")):
        if not isinstance(n, str) or n.startswith("not cut"):
            continue
        if n.startswith("BEFORE BUILD START"):
            n = f"Planning now is fine, but write code only after the build starts ({clock(start, 0)}): the event allows only new work. The starter repo is created then."
        notes.append(n)
    warn = [w for w in lst(sched.get("warnings")) if isinstance(w, str)]
    team_guess = any(w.startswith("TEAM GUESSED") for w in warn)
    cut = "".join(f"<li>{E(c)}</li>" for c in lst(plan.get("cut_list")) if isinstance(c, str))
    eq = "".join(f"<li>{E(q)}</li>" for q in lst(plan.get("expert_questions")) if isinstance(q, str))
    rules = plan.get("rules") if isinstance(plan.get("rules"), dict) else {}
    return ('<section class="build"><h3>Build plan</h3>'
            f'<p class="lead">{E(plan.get("goal", ""))}</p>'
            f'<div class="proof"><p class="eyebrow">The demo must prove</p><p><b>{E(pn.get("metric", "unknown"))}</b></p>'
            f'<p class="small">Compared with: {E(pn.get("baseline", "unknown"))}. How: {E(pn.get("how_computed", "unknown"))}</p></div>'
            f'<p class="small">Build starts {E(clock(start, 0))} · ugly end-to-end version by {E(clock(start, max(sk)) if sk else "hour 3")} · feature freeze {E(clock(start, num(sched.get("freeze_h")) or 0))} · submit {E(clock(start, num(sched.get("total_h")) or 0))}</p>'
            + "".join(f'<p class="callout">{E(n)}</p>' for n in notes)
            + (f'<p class="callout">The team was guessed (placeholders). Fill in scout/team.md and run /scout-build again to get real names and skills.</p>' if team_guess else "")
            + (f'<h4>Who starts with what</h4><ul>{"".join(firsts)}</ul>' if firsts else "")
            + timeline_html(plan, sched)
            + (arch_html(sched["architecture"]) if isinstance(sched.get("architecture"), dict) and sched["architecture"] else "")
            + repos_html(sched.get("repos"))
            + (f'<h4>Data: what is real and what is the backup</h4><div class="scroll"><table class="stack"><thead><tr><th>Source</th><th>Status</th><th>If it fails</th></tr></thead><tbody>{data_rows}</tbody></table></div>' if data_rows else "")
            + (f'<h4>If you fall behind, drop in this order</h4><ol>{cut}</ol>' if cut else "")
            + (f'<h4>Ask the experts</h4><ul>{eq}</ul>' if eq else "")
            + (f'<p class="small">Event rule: {E(rules.get("new_work_only"))}</p>' if rules.get("new_work_only") else "")
            + '</section>')


def idea_sections(r, full=True):
    o, secs, ev, t = r["out"], r["secs"], r["ev"], tldr_items(r["secs"])
    parts = []
    lt = o.get("long_term") if isinstance(o.get("long_term"), dict) else {}
    cards = []
    for key, q, labels, good_high in LONG:
        d = lt.get(key) if isinstance(lt.get(key), dict) else {}
        v = num(d.get("score"))
        ans, cls = answer(key, v, labels, good_high)
        src = link(d.get("source") or d.get("url"), "source") if safe_url(d.get("source") or d.get("url")) else ""
        cards.append(f'<div class="card"><h4>{E(q)}</h4><p class="ans {cls}">{E(ans)}</p>'
                     f'<div class="score">{bar(v, cls=cls)}<b>{"?" if v is None else f"{v:g}"}/10</b></div>'
                     f'<p class="small">{E(plain(d.get("evidence", "Not scored.")))} {src}</p></div>')
    flags = lst(o.get("long_term_flags"))
    parts.append(next_html(r, full))
    parts.append('<section><h3>The four big questions</h3>'
                 + (f'<p>Warnings: {", ".join(f"<b>{E(f)}</b>" for f in flags)}.</p>' if flags else '<p>No long-term warnings.</p>')
                 + f'<div class="cards">{"".join(cards)}</div></section>')

    wedge = next((v for k, v in t.items() if "wedge" in k), "")
    mvp = find(secs, r"\bmvp\b|\bwedge\b")
    if wedge or mvp:
        parts.append(f'<section><h3>What to build</h3>{f"<p class=lead>{inline(wedge)}</p>" if wedge else ""}{md(mvp) if full else ""}</section>')

    comps = [c for c in (lst(o.get("competitors"))) if isinstance(c, dict)]
    n_app = f", {len(r['appendix'])} more listed at the end" if full and r["appendix"] else ""
    if comps:
        rows = []
        for c in comps if full else comps[:3]:
            th = num(c.get("threat"))
            srcl = link(c.get("source"), "source") if safe_url(c.get("source")) else ""
            why = E(c.get("top_complaint") or "")
            price = " · " + E(c.get("price")) if full and c.get("price") not in (None, "", "unknown") else ""
            inline_src = " · " + srcl if srcl and not why else ""
            comp_line = f'<p class="small cwhy">Top complaint: {why} {srcl}</p>' if why else ""
            val = "?" if th is None else f"{th:.1f}"
            rows.append(f'<div class="crow"><div class="cname"><b>{E(c.get("name"))}</b><span>{E(c.get("type", ""))}{price}{inline_src}</span></div>'
                        f'<div class="cbar">{bar(th)}</div><div class="cval">{val}</div>{comp_line}</div>')
        parts.append(f'<section><h3>Who is already doing this</h3><p class="small">Threat 0-10: how close they are to the idea, how happy their users are and how fast they move.'
                     f' {len(comps)} scored{n_app}.</p>'
                     f'<div class="crows">{"".join(rows)}</div></section>')

    gaps = find(secs, r"\bgaps?\b|\bluck")
    pains = [p for d in ev.values() for p in (lst(d.get("pains"))) if isinstance(p, dict)]
    if gaps and full:
        parts.append(f'<section><h3>Where the gaps are</h3>{md(gaps)}</section>')
    elif pains:
        items = []
        for p in pains[:6 if full else 3]:
            qs = p.get("quotes") if isinstance(p.get("quotes"), list) else []
            q = next((x for x in qs if isinstance(x, dict) and x.get("quote")), None)
            items.append(f'<li><b>{E(p.get("pain"))}</b>' + (f'<br><span class="small">"{E(q["quote"])}" {link(q.get("url"), "source")}</span>' if q else "") + "</li>")
        parts.append(f'<section><h3>What users complain about</h3><ul>{"".join(items)}</ul></section>')

    if full:
        f, sens = dct(o.get("factors")), dct(o.get("sensitivity"))
        top = max(sens, key=lambda k: num(sens.get(k)) or 0) if sens else None
        rows = "".join(f'<div class="frow"><div><b>{E(FACTORS.get(k, (k,))[0])}</b><span class="small">{E(FACTORS.get(k, ("", ""))[1])}</span></div>'
                       f'{bar(v)}<div class="cval">{"?" if num(v) is None else f"{num(v):.1f}"}</div></div>' for k, v in f.items())
        parts.append(f'<section><h3>What drives the chance</h3><p class="small">Each factor is scored 0-10 by independent judges from the evidence.'
                     + (f' The one that would move the result most: <b>{E(FACTORS.get(top, (top,))[0])}</b>.' if top else "")
                     + f'</p><div class="frows">{rows}</div></section>')

    kills = (dct(ev.get("skeptic"))).get("kill_arguments") or []
    red = find(secs, r"red-?team")
    if red and full:
        parts.append(f'<section><h3>The strongest reasons it could fail</h3>{md(red)}</section>')
    elif kills:
        items = "".join(f'<li>{E(k.get("argument"))} {link(k.get("evidence_url"), "source") if safe_url(k.get("evidence_url")) else ""}</li>'
                        for k in kills[:6 if full else 3] if isinstance(k, dict))
        parts.append(f'<section><h3>The strongest reasons it could fail</h3><ul>{items}</ul></section>')

    if full:
        parts.append(build_html(r))
        for title, pat in (("Before you commit: stop if", r"\bkill\b|stoppkriter"), ("Open questions and the fastest way to answer them", r"unknown|okänd"),
                           ("Demo script", r"demo"), ("Risks", r"risk|pre-?mortem"), ("The problem in one table", r"problem")):
            b = find(secs, pat)
            if b:
                parts.append(f'<section><h3>{E(title)}</h3>{md(b)}</section>')
        src = [u for u in URL.findall(find(secs, r"sources|källor"))]
        if not src:
            src = sorted({k.get("evidence_url") for k in kills if isinstance(k, dict) and safe_url(k.get("evidence_url"))})
        extra = "".join(f'<li><b>{E(a.get("name"))}</b> {link(a.get("url"))}</li>' for a in r["appendix"] if isinstance(a, dict))
        if src or extra:
            parts.append('<section><details><summary>Sources and other solutions found</summary>'
                         + (f'<ol>{"".join(f"<li>{link(u)}</li>" for u in src)}</ol>' if src else "")
                         + (f'<h4>Other solutions</h4><ul>{extra}</ul>' if extra else "") + '</details></section>')
    return "\n".join(parts)


MODES = {"full": "Full check", "quick": "Quick check", "compare": "Comparison check", "theme": "Comparison check"}


def headline(r):
    o, t = r["out"], tldr_items(r["secs"])
    v, why = verdict_of(r)
    plain, cls, explain = VERDICT.get(v, ("Quick comparison only", "unk", "This idea was only compared, not checked in depth. Run a full check before deciding."))
    rc = o.get("rule_compliance")
    rc = {True: "PASS", False: "FAIL"}[rc] if isinstance(rc, bool) else str(rc or "UNKNOWN").upper()
    rule = {"PASS": "Allowed by the event rules", "FAIL": "Breaks an event rule"}.get(rc, "Event rules not checked yet")
    fit = o.get("hackathon_fit")
    sentence = why or explain
    return v, plain, cls, sentence, rule, rc, fit


def idea_block(r, full=True, rank=None):
    o, b = r["out"], r["brief"]
    v, plain, cls, sentence, rule, rc, fit = headline(r)
    idea = b.get("idea") or o.get("idea") or "Idea"
    figs = (f'<div class="figs"><div><span class="small">Hackathon fit</span><b>{"n/a" if fit is None else f"{num(fit):.0f}"}<small>/100</small></b></div>'
            f'<div><span class="small">Confidence</span><b class="word">{E(o.get("confidence", "unknown")).capitalize()}</b></div>'
            f'<div><span class="small">Event rules</span><b class="word {"good" if rc == "PASS" else "bad"}">{E(rc.title())}</b><span class="small">{E(rule)}</span></div></div>')
    head = (f'<div class="idea-head"><div><p class="eyebrow">{"#" + str(rank) + " · " if rank else ""}{E(MODES.get(b.get("mode"), "Check"))}{" · " + E(str(b.get("created", ""))[:10]) if b.get("created") else ""}</p>'
            f'<h2>{E(idea)}</h2><p class="verdict {cls}"><span>{E(plain)}</span>{" · " + E(v) if v else ""}</p><p class="lead">{inline(sentence)}</p></div>'
            f'<div><p class="small">Chance of 10+ paying customers or 3 pilots within a year</p><p class="big">{pct(o.get("chance"))}</p>'
            f'<p class="small">likely {pct(o.get("p10"))} to {pct(o.get("p90"))}</p></div></div>{meter(o)}{figs}')
    return f'<article class="idea" id="{E(re.sub(r"[^a-z0-9-]", "", os.path.basename(r["dir"].rstrip("/")).lower()))}">{head}{idea_sections(r, full)}</article>'


CSS = """
:root{--bg:#ffffff;--ink:#141414;--mute:#5d5d5d;--rule:#e4e4e4;--panel:#f5f5f4;--accent:#ff4a1c;--good:#0f7b3f;--mid:#a86400;--bad:#c4262e;
--m-skeleton:#257de0;--m-real:#00b894;--m-proof:#6a4ce2;--m-polish:#ee7fac;--m-demo:#f2a600}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#120d0b;--ink:#f3eee9;--mute:#b4aaa2;--rule:#3a2f2a;--panel:#1d1612;--accent:#ff6a43;--good:#52c98a;--mid:#e0a34a;--bad:#ff6b6b;
--m-skeleton:#338ced;--m-real:#00a888;--m-proof:#9887ef;--m-polish:#e24d8b;--m-demo:#d28e05}}
:root[data-theme="dark"]{--bg:#120d0b;--ink:#f3eee9;--mute:#b4aaa2;--rule:#3a2f2a;--panel:#1d1612;--accent:#ff6a43;--good:#52c98a;--mid:#e0a34a;--bad:#ff6b6b;
--m-skeleton:#338ced;--m-real:#00a888;--m-proof:#9887ef;--m-polish:#e24d8b;--m-demo:#d28e05}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 "Instrument Sans",system-ui,-apple-system,"Segoe UI",sans-serif;overflow-x:clip}
.band{padding-block:clamp(24px,4vw,52px);padding-left:max(5vw,16px,env(safe-area-inset-left,0px));padding-right:max(5vw,16px,env(safe-area-inset-right,0px))}
.wrap{max-width:1100px;margin:0 auto}
h1,h2,.big,.figs b{font-family:"Sofia Sans Condensed","Arial Narrow",system-ui,sans-serif;font-weight:800;letter-spacing:-.02em;line-height:1.05;margin:0}
h1{font-size:clamp(34px,5vw,52px)}
h2{font-size:clamp(28px,4vw,42px)}
h3{font-size:20px;margin:0 0 10px}
h4{font-size:16px;margin:14px 0 6px}
p{margin:0 0 10px;max-width:70ch}
a{overflow-wrap:anywhere;color:inherit;text-decoration-color:var(--accent);text-underline-offset:3px}
.small{font-size:14px;color:var(--mute)}
.lead{font-size:18px}
.eyebrow{font-size:14px;color:var(--mute);margin-bottom:8px}
.idea{border-top:3px solid var(--ink);padding-top:22px;margin-top:40px}
.idea:first-of-type{margin-top:8px}
.idea-head{display:grid;grid-template-columns:minmax(0,1.6fr) minmax(0,1fr);gap:28px;align-items:end}
.big{font-size:clamp(64px,9vw,104px);color:var(--accent)}
.verdict{font-weight:600;font-size:18px;margin:12px 0 8px}
.verdict span{display:inline-block;padding:2px 10px;border-radius:4px;color:#fff;background:var(--mute)}
.verdict.go span{background:var(--good)}.verdict.narrow span{background:#1f6fb2}.verdict.pivot span{background:var(--mid)}.verdict.kill span{background:var(--bad)}
.meter{margin:18px 0 6px}
.track{position:relative;height:22px;background:var(--panel);border-radius:3px}
.track i{position:absolute;top:0;bottom:0}
.track .rng{background:color-mix(in srgb,var(--accent) 35%,transparent)}
.track .dot{width:14px;height:14px;top:4px;margin-left:-7px;border-radius:50%;background:var(--ink)}
.track .base{width:2px;margin-left:-1px;top:-5px;bottom:-5px;background:var(--mute)}
.ticks{position:relative;height:18px;font-size:13px;color:var(--mute)}
.ticks span{position:absolute;transform:translateX(-50%);white-space:nowrap}
.ticks span:first-child{transform:none}
.ticks span:last-child{transform:translateX(-100%)}
.figs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));border-top:1px solid var(--rule);margin-top:10px}
.figs>div{padding:12px 14px 12px 0;display:flex;flex-direction:column;gap:2px}
.figs>div+div{border-left:1px solid var(--rule);padding-left:14px}
.figs b{font-size:34px}.figs b small{font-size:.5em;color:var(--mute)}
.figs b.word{font-family:"Instrument Sans",system-ui,sans-serif;font-size:20px;font-weight:600;letter-spacing:0}
.good{color:var(--good)}.bad{color:var(--bad)}.mid{color:var(--mid)}.unk{color:var(--mute)}
section{margin-top:30px}
.cards{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}
.card{background:var(--panel);padding:14px 16px;border-radius:4px}
.card h4{margin:0 0 4px}
.ans{font-weight:600;margin-bottom:6px}
.score{display:flex;align-items:center;gap:10px;margin-bottom:8px}
.bar{flex:1;display:block;height:10px;background:color-mix(in srgb,var(--ink) 10%,transparent);border-radius:2px;position:relative;overflow:hidden}
.bar i{position:absolute;inset:0 auto 0 0;background:var(--accent)}
.bar.good i{background:var(--good)}.bar.bad i{background:var(--bad)}.bar.mid i{background:var(--mid)}
.crows,.frows{border-top:1px solid var(--rule)}
.crow,.frow{display:grid;grid-template-columns:minmax(140px,1.2fr) minmax(0,1.4fr) 3em;gap:12px;align-items:center;padding:9px 0;border-bottom:1px solid var(--rule)}
.cname span,.frow span{display:block;font-size:14px;color:var(--mute)}
.cval{text-align:right;font-weight:600;font-variant-numeric:tabular-nums}
.cwhy{grid-column:1/-1;margin:0}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:15px;margin:6px 0 10px}
th{text-align:left;border-bottom:2px solid var(--ink);padding:7px 10px 7px 0;font-weight:600}
td{border-bottom:1px solid var(--rule);padding:7px 10px 7px 0;vertical-align:top}
ul,ol{padding-left:20px;margin:0 0 10px}li{margin-bottom:6px}
code{font-size:14px;overflow-wrap:anywhere}
details{border-top:1px solid var(--rule);padding-top:10px}summary{cursor:pointer;font-weight:600}
.rank{border-top:3px solid var(--ink)}
.rrow{display:grid;grid-template-columns:2em minmax(0,2fr) minmax(0,1.5fr) 4em;gap:12px;align-items:center;padding:12px 0;border-bottom:1px solid var(--rule)}
.rrow a{text-decoration:none}.rrow .small{display:block}
.rrow .n{font-family:"Sofia Sans Condensed",sans-serif;font-weight:800;font-size:28px}
.rrow .bar{height:18px}
.next{border:2px solid var(--accent);border-radius:6px;padding:14px 18px;margin:14px 0;background:color-mix(in srgb,var(--accent) 7%,var(--bg))}
.next .eyebrow{margin:0 0 2px;color:var(--accent);font-weight:600;text-transform:uppercase;letter-spacing:.06em;font-size:13px}
.next .cmd{margin:0 0 4px}.next .cmd code{font-size:clamp(20px,3vw,26px);font-weight:600;color:var(--ink)}
.next p:last-child{margin:0}.next .first{font-weight:600}
.steps li{margin-bottom:8px}
.build{border-top:1px solid var(--rule);padding-top:20px}
.proof{background:var(--panel);border-left:4px solid var(--accent);padding:12px 16px;margin:10px 0 12px;border-radius:0 4px 4px 0}
.proof .eyebrow{margin:0}.proof p{margin:0 0 4px}
.callout{background:var(--panel);padding:10px 14px;border-radius:4px}
.archgrid{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:24px;align-items:start;margin:8px 0 12px}
.layer{position:relative;border:1px solid var(--rule);border-radius:6px;padding:9px 12px;margin-bottom:12px;background:var(--bg);display:flex;flex-direction:column;gap:1px}
.layer.sub::before{content:"";position:absolute;left:-17px;top:-13px;height:32px;width:14px;border-left:2px solid var(--mute);border-bottom:2px solid var(--mute);border-bottom-left-radius:4px}
.layer span{font-size:14px}
.chip{font-size:12px;font-weight:600;text-transform:uppercase;letter-spacing:.05em;color:var(--mute)}
.repo.ds{border-left:4px solid var(--accent)}.repo.ds .chip{color:var(--accent)}
.repos{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:12px}
.repo{background:var(--panel);border-radius:4px;padding:12px 14px}.repo p{margin:0 0 4px}
.tl{min-width:640px}
.trow{display:grid;grid-template-columns:150px minmax(0,1fr);gap:10px;align-items:center;margin-bottom:6px}
.who{display:flex;flex-direction:column;line-height:1.2}
.lane{position:relative;height:28px;background:var(--panel);border-radius:3px}
.lane.axis{background:none;height:22px}
.seg{position:absolute;top:2px;bottom:2px;border-radius:3px;box-shadow:0 0 0 1px var(--bg);overflow:hidden;display:flex;align-items:center;justify-content:center}
.seg span{font-size:11px;font-weight:600;color:#fff;white-space:nowrap;font-style:normal}
.m-skeleton{background:var(--m-skeleton)}.m-real{background:var(--m-real)}.m-proof{background:var(--m-proof)}.m-polish{background:var(--m-polish)}.m-demo{background:var(--m-demo)}
.m-demo span{color:#0b0b0b}
.rest{position:absolute;top:0;bottom:0;background:repeating-linear-gradient(45deg,transparent 0 4px,color-mix(in srgb,var(--ink) 14%,transparent) 4px 6px)}
.ov{position:absolute;left:160px;right:0;top:0;bottom:28px;pointer-events:none}
.fz,.nowl{position:absolute;top:-4px;bottom:0;width:2px;margin-left:-1px;background:var(--ink)}
.nowl{background:var(--accent)}
.tl{position:relative}
.tticks{position:absolute;inset:0;font-size:12px;color:var(--mute)}
.tticks span{position:absolute;transform:translateX(-50%);top:4px;white-space:nowrap}
.tticks span:first-child{transform:none}
.legend{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:14px;color:var(--mute)}
.legend span{display:inline-flex;align-items:center;gap:6px}
.sw{display:inline-block;width:14px;height:12px;border-radius:2px;position:relative}
.sw.fzk{width:2px;background:var(--ink)}
.glossary{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:4px 32px}
footer{border-top:1px solid var(--rule)}
@media(max-width:820px){.archgrid{grid-template-columns:1fr}.idea-head{grid-template-columns:1fr;gap:6px}.cards{grid-template-columns:repeat(2,minmax(0,1fr))}.glossary{grid-template-columns:1fr}}
@media(max-width:560px){.cards{grid-template-columns:1fr}.figs{grid-template-columns:1fr}.figs>div+div{border-left:0;border-top:1px solid var(--rule);padding-left:0}
.crow,.frow{grid-template-columns:minmax(0,1fr) 3em}.crow .cbar,.frow .bar{grid-column:1/-1;grid-row:2}
.rrow{grid-template-columns:2em minmax(0,1fr) 3.5em}.rrow .cval{grid-column:3;grid-row:1}.rrow .rb{grid-column:2/-1;grid-row:2}
table{font-size:13px}.stack thead{display:none}.stack tr{display:grid;padding-block:8px;border-bottom:1px solid var(--rule)}.stack td{display:flex;justify-content:space-between;gap:12px;border:0;padding:3px 0}.stack td::before{content:attr(data-l);color:var(--mute);font-size:13px}}
"""

GLOSSARY = [
    ("Chance to take the space", "A model estimate of how likely the idea reaches 10 paying customers or 3 committed pilots within a year if you work on it full-time. It is not a guarantee and has not been checked against real outcomes."),
    ("Likely range", "Where the chance probably lies once the uncertainty in the evidence is taken into account."),
    ("Confidence", "How solid the evidence is: high needs checked sources, many reviews and a filled-in team profile."),
    ("Hackathon fit", "How well a demo of this idea matches the event's judging criteria, out of 100. Separate from the market chance."),
    ("Threat", "How dangerous an existing solution is to you, 0-10."),
    ("AI wrapper", "A product that is mostly a call to an AI model; anyone with the same model can copy it."),
    ("Wedge", "The narrow first version: one type of user, one moment, one clear promise."),
    ("Reported", "Seen in a search result or page but not double-checked by the verifier."),
]


def page(runs, title, out_dir, fragment=False):
    fonts = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Instrument+Sans:wght@400;600'
             '&family=Sofia+Sans+Condensed:wght@800&display=swap" rel="stylesheet">')
    body = []
    if len(runs) == 1:
        body.append(f'<header class="band" style="padding-bottom:0"><div class="wrap"><p class="eyebrow">{E(title)}</p></div></header>')
        body.append(f'<main class="band" style="padding-top:0"><div class="wrap">{idea_block(runs[0])}</div></main>')
    else:
        scored = []
        for r in runs:
            s = selection(r["out"]) if selection else (num(r["out"].get("chance")) * 100, None, [])
            scored.append((s[0], r))
        scored.sort(key=lambda x: -x[0])
        top = scored[0][1]
        tie = len(scored) > 1 and scored[0][0] - scored[1][0] < 5
        best = top["brief"].get("idea") or top["out"].get("idea")
        vs = [verdict_of(r)[0] for _, r in scored]
        if not any(v in ("Go", "Go-narrow") for v in vs):
            finding = "No idea is a clear go yet"
        else:
            finding = "One idea stands out" if not tie else "Two ideas are neck and neck"
        sub = ("The top two are within 5 points, so treat them as a tie and decide on data access and team energy. " if tie else "")
        mx = max(50, max(s for s, _ in scored))
        rows = "".join(f'<div class="rrow"><span class="n">{i}</span><div><b><a href="#{E(re.sub(r"[^a-z0-9-]", "", os.path.basename(r["dir"].rstrip("/")).lower()))}">{E(r["brief"].get("idea") or r["out"].get("idea"))}</a></b>'
                       f'<span class="small">{E(headline(r)[1])} · chance {pct(r["out"].get("chance"))} · hackathon fit {E(fmtn(r["out"].get("hackathon_fit")))}/100</span></div>'
                       f'<div class="rb">{bar(s, mx)}</div><div class="cval">{s:.1f}</div></div>' for i, (s, r) in enumerate(scored, 1))
        body.append(f'<header class="band"><div class="wrap"><p class="eyebrow">{E(title)} · {len(runs)} ideas</p><h1>{finding}</h1>'
                    f'<p class="lead">{sub}Ranked by hackathon fit (50 %), chance of real customers (30 %) and the four long-term questions (20 %). Everything found for each idea is below.</p>'
                    f'<div class="rank">{rows}</div>{next_html(top, full=False)}</div></header>')
        body.append('<main class="band" style="padding-top:0"><div class="wrap">' + "".join(idea_block(r, full=True, rank=i) for i, (_, r) in enumerate(scored, 1)) + "</div></main>")
    gl = "".join(f"<p><b>{E(a)}.</b> {E(b)}</p>" for a, b in GLOSSARY)
    body.append(f'<footer class="band"><div class="wrap"><h3>How to read this page</h3><div class="glossary">{gl}</div>'
                f'<p class="small">Made by Opportunity Scout. Every fact links to the page it came from; anything without a link is marked as a guess.</p></div></footer>')
    head = f'<meta name="claude:viewport-fit-sides" content="cover"><title>{E(title)}</title>{fonts}<style>{CSS}</style>'
    if fragment:  # artifact hosts add doctype, html, head and body themselves
        return head + "\n" + "".join(body) + "\n"
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            f'{head}</head><body>{"".join(body)}</body></html>\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--out")
    ap.add_argument("--title")
    ap.add_argument("--artifact", action="store_true", help="write page content only (no doctype/html/body) for hosts that wrap it, e.g. Claude artifacts")
    a = ap.parse_args()
    runs = [load_run(p) for p in a.runs]
    out = a.out or (os.path.join(runs[0]["dir"], "report.html") if len(runs) == 1 else "scout/overview.html")
    title = a.title or ("Opportunity report" if len(runs) == 1 else "Idea ranking")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(page(runs, title, os.path.dirname(out), fragment=a.artifact))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
