# Opportunity Scout

**Is your idea worth building?** A skill kit for Claude Code: research agents find who already does it and what their users complain about, independent judges score it, and you get an honest verdict, a build plan and a pitch. Made for Jessie and Team, <3

[![Tests](https://github.com/Grimanii/Opportunity-Scout/actions/workflows/tests.yml/badge.svg)](https://github.com/Grimanii/Opportunity-Scout/actions/workflows/tests.yml)
[![Release](https://img.shields.io/badge/release-v2.5.2-ff5a1f)](https://github.com/Grimanii/Opportunity-Scout/releases/latest)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.8%2B-3776ab)](#what-you-need)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-skill%20%2B%20plugin-d97757)](https://code.claude.com/docs)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/report-dark.png">
  <img alt="The report page: an idea gets a verdict (Change direction), a 17 % chance of real customers within a year with its likely range, a hackathon fit score, the rule check, and the next step /scout-build." src="docs/images/report-light.png" width="820">
</picture>

<sub>A real quick check from the kit: a ChatGPT-style electricity bill chatbot, judged "a feature, not a company".</sub>

## Quick welcome

Opportunity Scout checks an idea before you spend a weekend building it. You describe the idea in one sentence, and about 30 minutes later you get:

- **Who already does it**, and what their users complain about (with links to the reviews)
- **Your chance of real customers** within a year, as a range, plus how well it fits the hackathon
- **Four honest answers:** Is this a real problem? Is it just an AI wrapper? Will it scale? Will it still be valuable in 5 years?
- **What to build first**, a 2-minute demo script and the reasons to stop
- **A build plan for the team** (`/scout-build`): how the parts fit together, 5-10 checked open-source repos (including design skills such as Impeccable and Apple-style design for your coding agent), who does what first, and what to drop if you fall behind

While it works, the chat stays quiet apart from short progress lines (`▰▰▰▱▱▱▱▱▱▱ 30 %`). At the end you get a short summary and a **visual report page** that shows everything it found. **Every check ends with "What to do next"**: at most 3 steps with the exact command, and the next build step highlighted (`Next step → /scout-build`).

**Start here:** 1. `/scout-setup` · 2. `/scout-compare theme: <your challenge>` · 3. `/scout "<the winner>"`, then `/scout-build`.

Prefer a page? Open `START-HERE.html` in your browser.

## How to use it

1. **Install it once** (see Install below).
2. **Tell it about your team (10 min, once).** Type `/scout-setup` and answer the questions: who is on the team, who you know, what data you have, which challenge you signed up for. Add the event page with `/scout-setup event <url>`.
3. **Find or check an idea.** Type one of the commands below, or just write *"Is this worth building: an app that ..."*.
4. **Follow "What to do next"** at the end of each answer. Results are saved in `scout/runs/`; each check has a `report.html` you can open in any browser.

### What you need

- [Claude Code](https://code.claude.com/docs) (CLI, desktop app or IDE extension), with web search and web fetch allowed
- Python 3.8 or newer (`python3`). No packages to install; the scripts use the standard library only
- git, only if you want to re-check the open-source repo list (optional)
- macOS, Linux or Windows with WSL / Git Bash for `install.sh`. On plain Windows, use the plugin install (option C)

### Install

**Download** `opportunity-scout-kit-v2.5.2.zip` from the [latest release](https://github.com/Grimanii/Opportunity-Scout/releases/latest) (or clone this repository) and unzip it anywhere. Then pick one option.

**A. Into one project (recommended).** Run this in a terminal:

```
bash path/to/opportunity-scout-kit/install.sh path/to/your-project
```

It adds `.claude/` (skills, agents, permissions) and `scout/` (your team and event notes, and the results) to that project. If the project already has a `.claude/settings.json`, the four permissions the scout needs are added to it and the old file is kept as `settings.json.bak`.

**B. For all your projects.** From inside a project folder:

```
bash path/to/opportunity-scout-kit/install.sh --personal
```

The skills and agents go to `~/.claude/`, and `scout/` is created in the current folder. Claude Code will ask before each script runs unless you add the allow rule the installer prints.

**C. As a Claude Code plugin.** Inside Claude Code:

```
/plugin marketplace add Grimanii/Opportunity-Scout
/plugin install opportunity-scout@opportunity-scout-kit
```

Or use a local copy: `/plugin marketplace add path/to/opportunity-scout-kit`. Plugin commands are prefixed: `/opportunity-scout:scout`, `/opportunity-scout:scout-build` and so on. A plugin can't add permission rules to your settings, so expect approval prompts.

**Check it worked:** start `claude` in the project, accept the folder trust prompt, type `/agents` (7 `scout-*` agents) and `/scout` (the commands appear).

### Commands

| You type | You get | Time |
|---|---|---|
| `/scout-setup` | Your team and event notes (`scout/team.md`, `scout/event.md`) | 10 min |
| `/scout-setup event <url>` | Reads the event or challenge page: rules, judging criteria, data, deadlines | 2 min |
| `/scout-compare "idea A" \| "idea B"` | 2-5 ideas checked and ranked side by side | about 20 min |
| `/scout-compare theme: Energy and AI` | Ideas for a theme, then ranked | about 25 min |
| `/scout "an app that ..."` | A full check of one idea | about 30 min |
| `/scout-quick "an app that ..."` | A quick check | about 12 min |
| `/scout-build` | The build plan: architecture, checked open-source repos, who does what, timeline | 10 min |
| `/scout-build start` | At the build start: the starter repo and a first runnable version | 15 min |
| `/scout-build replan` | During the build: what is late, what to cut, who does what next | 5 min |
| `/scout-redteam` | A fresh team tries to break the result; shows what changed | 10 min |
| `/scout-pitch` | A timed pitch script, judge questions with answers, 5 slides | 5 min |
| `/scout-resume` | Continues a check that was interrupted | - |

### A typical 24-hour hackathon

| When | What |
|---|---|
| The day before | `/scout-setup`, then `/scout-setup event <url>` |
| Before the build starts | `/scout-compare` on 3-5 ideas (or a theme), `/scout "<winner>"`, then `/scout-build` (a plan only: many events allow no code before the start) |
| Build start | `/scout-build start`: starter repo and first runnable version; everyone starts their first task |
| Every 3-4 hours | tick tasks in `docs/TASKS.md`, then `/scout-build replan` |
| At the feature freeze | `/scout-redteam` |
| Before the demo | `/scout-pitch`, record the backup video, rehearse 3 times |

### Good to know

- **The numbers are careful estimates, not promises**, and not financial, legal or investment advice. Every fact links to where it was found; anything without a link is marked as a guess.
- **Usage:** a full check runs about 15-20 research and judge agents in parallel, so it uses much more of your Claude plan than a normal chat. `/scout-quick` uses about a third of that.
- **What leaves your computer:** your idea and search keywords go out as web searches and page fetches, as with any Claude Code web search. `scout/team.md` stays in your project, but the agents read it, so do not put passwords or confidential names in it. Report pages are local files unless you choose to share them.
- **Open-source recommendations** come from a list of 38 repositories that were checked on 3 Dec 2026 (each one exists, and its licence was read from the repository). Licences can change: re-check with `python3 .claude/skills/opportunity-scout/scripts/check_repos.py --catalog`. Design skills are instructions for your coding agent; read one before installing it.

### Update or remove

- **Update:** run `install.sh` from the new kit the same way. Kit files are replaced; a kit folder you changed is copied to `.claude/opportunity-scout-backup/` first. Your `scout/team.md`, `scout/event.md`, results in `scout/runs/` and your own settings are kept.
- **Remove:** `bash install.sh --uninstall path/to/your-project` (or `--uninstall --personal`). It removes only the kit's own skills and agents and the permission rules the installer added (rules you had before stay); your `scout/` folder stays.

## For technical users

### Files

```
README.md, START-HERE.html, LICENSE, CHANGELOG.md, CONTRIBUTING.md, SECURITY.md, install.sh
docs/images/                         screenshots for this README
.claude-plugin/plugin.json, marketplace.json   plugin manifest (check with `claude plugin validate .`)
.claude/
  settings.json                      allow rules: WebSearch, WebFetch, the scout scripts, edits in scout/
  agents/scout-*.md                  7 named subagents (tools and model per role)
  skills/opportunity-scout/          core skill (also works in Claude.ai, sequential mode)
    SKILL.md, scripts/, references/, assets/ (templates, repo-catalog.json), examples/, evals/
  skills/scout*/SKILL.md             8 slash-command wrappers (disable-model-invocation: true)
scout/
  team.md, event.md                  your team and event notes (blank templates)
  runs/<timestamp>-<slug>/           one folder per check: brief.json, evidence/, judges/, scores.json, out.json,
                                     report.md, report.html, pitch.md, build/ (build-plan.json, build-plan.md, schedule.json)
tests/                               regression and fuzz tests (run_all.py runs them all)
.github/, tools/build_release.py     GitHub only: CI, issue templates, the release build (not in the zip)
```

### How it works inside

```
new_run.py -> brief.json
wave 1 (parallel): discovery x4, pains x2, market, skeptic      -> evidence/*.json
merge_evidence.py -> competitors.json, sources.jsonl, scores.base.json
wave 2 (parallel): reviews x N, verifier                        -> evidence/*.json
merge_evidence.py (stats computed, rejected quotes dropped)
wave 3 (parallel): judges j1-j3 (no web, evidence only)         -> judges/*.json
panel.py (median, spread -> uncertainty, contested flags) -> scores.json
score.py (logistic + base-rate shrinkage + caps + Monte Carlo + sensitivity) -> scores.md, out.json
report.md -> validate_report.py --scores out.json --evidence sources.jsonl
render_report.py -> report.html (compare mode: scout/overview.html)
/scout-build: build-plan.json (architecture, repos from assets/repo-catalog.json) -> check_repos.py (new repos)
              -> build_plan.py (checks, schedule) -> render_report.py (plan on the page)
/scout-build start (after the build start): scaffold.py -> starter repo -> walking skeleton
```

### Tests

`python3 tests/run_all.py` runs everything (about a minute, no network, cleans up after itself): the selftest, five regression suites (180 checks) and two fuzz suites (120 broken runs and 200 broken build plans). Every suite passes on Python 3.8 and 3.13. The GitHub workflow `.github/workflows/tests.yml` is set up to run them on every push and pull request (Python 3.8 and 3.13), to test `install.sh` with the system bash on Linux and macOS (bash 3.2), and to check that the release build is reproducible; GitHub Actions must be enabled for the repository.

### Troubleshooting

- Agents missing from `/agents`: invalid YAML frontmatter is skipped silently; run `claude --debug`.
- Permissions ignored: start `claude` in the project once and accept the folder trust prompt.
- Permission prompts during runs: check `/permissions`. The allow rules expect scripts to run as `python3 .claude/skills/opportunity-scout/scripts/<name>.py` from the project root.
- Review sites return 403: expected; agents fall back to other sources and report "blocked", never invented data.
- Context fills up: agents write files and return 3 lines; if the main session still compacts, run `/scout-resume`.
- Cost and speed: researchers use `model: sonnet`; judges use the session model. Change `model:` in `.claude/agents/*.md`.

## Contributing

Bug reports, ideas and pull requests are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). Report security problems privately, as described in [SECURITY.md](SECURITY.md).

## License

Apache License 2.0, see [LICENSE](LICENSE). Repositories in the recommendation list have their own licences, shown in the build plan.
