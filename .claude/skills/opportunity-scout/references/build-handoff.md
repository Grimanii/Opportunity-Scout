# Build hand-off: from report to a team that is building

Read with [hackathon-mvp-playbook.md](hackathon-mvp-playbook.md) sections 3-5, 9, 10 and 13. `scripts/build_plan.py` checks and schedules the plan; `scripts/check_repos.py` checks recommended repositories; `scripts/scaffold.py` creates the starter repo.

Contents: 1 What the hand-off must produce · 2 build-plan.json · 3 Architecture · 4 Stack and open-source repos · 5 Tasks and milestones · 6 Data check · 7 Event rules · 8 Starter repo and walking skeleton · 9 Re-plan during the event

## 1. What the hand-off must produce

A team that reads it for five minutes knows: the one thing the demo must prove, how the parts fit together, which open-source pieces to use, who does what first, when the ugly end-to-end version must run, which data is real, what to drop if behind, and what to ask the experts. Everything else stays in the report.

## 2. build-plan.json (in `<RUN>/build/`)

```json
{
  "goal": "<user> <moment> <promise>, from the report's wedge",
  "proof_number": {"metric": "what the demo shows as a number", "how_computed": "formula or method, in plain words", "baseline": "what it is compared with"},
  "timebox": {"start": "2026-12-04T19:30", "freeze": "2026-12-05T09:00", "submit": "2026-12-05T16:00", "demo": "2026-12-05T16:30"},
  "team_from_profile": true,
  "team": [{"name": "Ada", "role": "builder (backend + AI)", "skills": ["python", "sql"], "hours": 16, "rest": [6, 10]}],
  "stack": [{"part": "core logic", "choice": "Python 3.12 + PuLP", "why": "Ada and Linus write Python; PuLP solves the schedule in seconds"}],
  "architecture": {"pattern": "one sentence", "layers": [{"name": "Page", "tech": "Streamlit", "components": ["app"], "talks_to": ["Engine"]}], "flow": ["input", "...", "proof number on screen"], "ai_role": "what the AI does, what stays deterministic, what happens if it fails", "decisions": [{"choice": "...", "why": "...", "instead_of": "..."}], "after_event": "what changes to run it for real"},
  "repos": [{"repo": "owner/name", "use": "what for, in this build", "when": "skeleton|real|proof|polish|demo", "owner": "Ada"}],
  "components": [{"id": "engine", "name": "Scheduler", "owner": "Ada", "interface": "schedule(prices, tariff, load) -> hourly plan + SEK"}],
  "data_sources": [{"name": "Day-ahead prices SE3", "url": "https://...", "use": "price per hour", "access": "public", "status": "verified", "licence": "check terms", "fallback": "cached CSV in data/"}],
  "real_vs_faked": {"real": ["prices", "tariff"], "faked": ["building load (synthetic, labelled)"]},
  "tasks": [{"id": "T1", "title": "Load prices into a table", "owner": "Ada", "hours": 1.5, "depends_on": [], "component": "engine", "milestone": "skeleton", "done_when": "prices.csv for one month loads in a notebook", "status": "todo"}],
  "milestones": [{"id": "skeleton", "name": "Ugly end-to-end on fake data", "due_h": 3}],
  "cut_list": ["first thing to drop if behind", "second"],
  "demo_safety": ["cached model answers for the demo inputs", "backup video recorded before the deadline"],
  "rules": {"new_work_only": "how we comply", "libraries_declared": ["PuLP"]},
  "expert_questions": ["one question per open unknown, answerable in one sentence"]
}
```

Hours are relative to `timebox.start`. `rest` is an optional [from_h, to_h] window when that person sleeps. A task can have `not_before_h` for fixed-time events (an expert session, a check-in). `status` is `todo`, `doing` or `done`. `access` is `public`, `key`, `partner` or `synthetic`; `status` is `verified` (a sample was fetched in this session), `needs-key`, `partner` (comes at kickoff), `blocked`, `unchecked` or `synthetic`.

If `scout/team.md` is empty, set `team_from_profile` to false and use the four playbook roles as placeholders ("Person 1 (backend + AI)", ...), 16 hours each. Say so in the final message.

## 3. Architecture

The best architecture for a timed build is the simplest one that shows the proof number reliably and can grow afterwards. Judges reward a clear picture of the parts and a believable path to production; they do not reward infrastructure.

Rules:
- **One repo, one process, one command.** 2-5 layers. No microservices, queues, Kubernetes or custom auth; `build_plan.py` flags them.
- **Deterministic core, AI at the edges.** The proof number comes from code you can check (rules, optimisation, statistics, a trained model you evaluated). The language model reads messy input, explains, or drafts; it never produces the number on its own. Write this in `ai_role`, with what happens if the call fails (cached answer or fixed text).
- **Interfaces first.** Each component has one function or endpoint signature (`components[].interface`) agreed in the first hour; people build against it with fake data.
- **Adapters for data.** Every source sits behind a function that returns the same shape whether the data is real, cached or synthetic, so a blocked source never stops the build.
- **Cache what the demo needs.** Model answers, API responses and data for the demo inputs live in `data/`; the demo works offline.
- **Write the path after the event** (`after_event`): what you would add to run it for real (a database, scheduled jobs, auth, more adapters). One or two sentences; this answers "will it scale?".

Common shapes (pick the closest and adapt):

| Idea shape | Layers | Core |
|---|---|---|
| Optimiser or calculator with a report | page -> engine -> data adapters (+ explainer) | linear programme, rules or simulation |
| Assistant over documents or data | chat page -> orchestrator with tools -> retrieval/index + adapters | retrieval and tools; the model plans and writes, citations shown |
| Vision or inspection | capture/upload page -> model inference -> rules -> report | an evaluated model plus thresholds |
| Workflow or marketplace | web app -> API -> database | state machine of the workflow; AI drafts steps |
| Hardware or IoT | simulator -> ingest -> engine -> page | recorded or simulated signals; no live hardware needed for the demo |

`build_plan.py` checks that every component sits in a layer, that layers name their tech, that `flow`, `ai_role` and `after_event` exist, and draws the layers as a diagram in build-plan.md and on the report page.

## 4. Stack and open-source repos

- Start from the team's skills in team.md. One language end to end beats the best tool nobody knows. Every `why` names a team skill, or says `inferred: team unknown`.
- Boring and fast: a notebook or script for the core logic, then the quickest UI the team knows (Streamlit or Gradio in Python, Vite or Next.js with shadcn/ui and Tailwind in JavaScript).
- AI calls: one provider through its official SDK, model name pinned, key in `.env`, answers for the demo inputs cached (playbook section 9). Never let the demo depend on a live call alone.
- Use the libraries the report found (open-source competitors are often the fastest building blocks), declared in the README. Never fork a whole existing product: the rule check fails.
- The demo runs on one laptop with one command, and there is a recorded backup video.

**Recommend 5-10 repositories** in `repos`, picked from `assets/repo-catalog.json` (each one was checked: it exists and its licence was read from the repository). For each, say what it is for in this build, when it is used and who uses it. Always include:
- the core library for the engine (for example PuLP for optimisation);
- the UI framework the team knows;
- **one design skill** for the coding agent when the demo has a UI, so the page looks considered rather than generic: `pbakaus/impeccable` (critique and polish pass; works on any running page), `anthropics/skills` frontend-design (distinctive UI from the start), `dickwu/apple-design-skill` (Apple-style clarity, framework-agnostic), `ehmo/platform-design-skills` (Apple HIG, Material 3, WCAG 2.2), `nextlevelbuilder/ui-ux-pro-max-skill` (pick a coherent palette and type), `vercel-labs/agent-skills` web-design-guidelines (UI review), `raintree-technology/apple-hig-skills` (native iOS/macOS). Pick one or two, not all; add a polish task that uses it;
- the official AI SDK, if the AI is used;
- a smoke test or recording tool for the demo (Playwright, VHS).

A repository not in the catalogue must be checked first: `python3 <scripts>/check_repos.py <RUN>` (uses git only; writes `build/repos-checked.json`). Never recommend a repository you have not checked. Copyleft licences (AGPL, GPL) are flagged: calling the service or reading the code is fine; copying it into a closed product is not. Design skills are instruction files for the coding agent: tell the team to read one before installing it.

## 5. Tasks and milestones

- Tasks are 0.5-3 hours. Anything bigger gets split. Each has one owner and a `done_when` that someone else could check.
- Milestones, in order: `skeleton` (the whole happy path runs, ugly, on fake data: due by hour 3 of a 24 h event), `real` (the core flow works on the real or partner data), `proof` (the proof number is on screen and checked), `freeze` (no new features), `polish`, `demo` (README, slides, backup video, 3 timed rehearsals). Only `polish` and `demo` tasks may end after the freeze.
- Leave 20 % of each person's hours unplanned. Things break.
- The product or pitch lead owns scope, the cut list, the expert questions and the rehearsals.
- The cut list is ordered: the first item is what you drop first. Never cut the proof number or the backup video.

## 6. Data check (before writing the plan)

For each data source the wedge needs (at most 6), open the URL once in this session and look for a sample, the access method and the licence. Record the status honestly: a page that did not load is `blocked`, not `verified`. Partner data announced for kickoff is `partner`, with a synthetic fallback planned. Do not download large files or anything behind a login.

## 7. Event rules

If the event says "new work only" (for example: "You and your team can't work on existing projects or startups"), planning before the start is fine but code is not. `scaffold.py` refuses to create the starter repo before `timebox.start` unless the user confirms the build has started. Libraries are allowed and must be listed in `rules.libraries_declared` and the README.

## 8. Starter repo and walking skeleton

`scaffold.py` writes the structure: README (problem, what it does, how to run, real vs mocked, data and licences, libraries, team), `docs/PLAN.md`, `docs/TASKS.md` (one checklist per person), `docs/DEMO.md`, `data/README.md`, `.env.example`, `.gitignore` and one folder per component with its interface and tasks. It never overwrites a file.

Then write the walking skeleton yourself, in the chosen stack: the smallest program that runs the whole happy path with fake data and prints or shows the proof number, started with one command, about 200 lines at most, with the interfaces from `components` as function signatures. Run it once and fix it until it runs. Each person then replaces fake parts with real ones in their own folder.

## 9. Re-plan during the event (`/scout-build replan`)

Ask which tasks are done (or read `docs/TASKS.md` checkboxes), update `status`, and run `build_plan.py <RUN> --now <current time>`. It schedules the remaining tasks from now. If they no longer fit before the freeze, it lists cut-list items to drop, in order, until they fit. Tell the team in at most 5 lines: what is late, what to cut, who does what next.
