# Changelog

## 2.5.1 (2026-12-03)

Release clean-up for public distribution.
- The installer now updates kit files on reinstall (your team and event notes, results and own settings are kept), merges the needed permissions into an existing `.claude/settings.json` with a backup, refuses to install into its own folder, skips cache files, checks the Python version, and can uninstall (`--uninstall`).
- The event notes start blank; the Stockholm fixathon profile is kept only as a filled-in example.
- Tests clean up after themselves; `tests/run_all.py` runs every suite. All suites pass on Python 3.8 and 3.13.
- New: LICENSE at the top level, this changelog, and checksums next to the release zip.
- Published on GitHub with tests on every push (Python 3.8 and 3.13, installer on Linux and macOS bash 3.2), a reproducible release build, CONTRIBUTING.md, SECURITY.md and issue templates. The plugin installs straight from GitHub: `/plugin marketplace add Grimanii/ggez`.

## 2.5.0

- `/scout-build`: a checked build plan with an architecture (deterministic core, AI at the edges, data adapters, how it scales), 5-10 recommended open-source repositories from a checked list of 38 (including design skills for the coding agent), tasks per person, a timeline, a cut list and a data check. `/scout-build start` creates the starter repo once the build has started; `/scout-build replan` reschedules during the event.
- Every answer ends with "What to do next" (1-3 steps with exact commands); the report page and the chat highlight the next build step.
- The report page shows the build plan: timeline, architecture diagram, repository cards with licences, data status and cut list.

## 2.4.0

- Welcome-first README and START-HERE.html; quiet chat with % progress lines; plain language throughout.
- `render_report.py`: a self-contained visual report page (no scripts, light and dark, phone width) for one idea or a ranking of several.

## 2.3.0

- Four long-term questions on every idea: real problem, AI-wrapper risk, scalability, 5-year durability; the ranking takes them into account.

## 2.0-2.2

- Parallel research agents, independent judges, deterministic scoring with a likely range, a fail-closed rule check, input normalisation and regression tests from an external review.
