# Changelog

## 2.5.2 (2026-12-03)

Fixes from an external audit of 2.5.1.
- **Times with a time zone** (`2026-12-04T19:30+01:00`, `...Z`, as `date -Iseconds` writes them) no longer crash `/scout-build`, `/scout-build replan`, the starter repo or the report page. Zoned and plain times can be mixed. An unreadable `--now` (such as "idag 18:00") is now a clear error instead of being ignored.
- **Fact-check verdicts are read however they are spelled.** "Not found", "NOT_FOUND", "refuted" or "Blocked (403)" now count; before, anything but the exact lowercase words was ignored, so a quote the verifier had rejected could reach a passing report. An unknown verdict now counts as not found (fail closed) and is reported.
- **Uninstall keeps your own permission rules.** The installer remembers which rules it added and removes only those. Its backup no longer overwrites the install backup (`settings.json.before-uninstall.bak`).
- **A kit folder you changed is saved before it is replaced or removed**, to `.claude/opportunity-scout-backup/`.
- Uninstalling a folder that does not exist is an error; installing into a new folder says it created it.
- The licence now names the right copyright holder (OriginLMS AB).
- Setup pointed to `references/event-*.md`, which does not exist; it now points to `references/example-event-profile.md`.
- Smaller: the example event is no longer called a past event, the judge's momentum example matches the agent contract, and a docstring in `panel.py` says what it really does.
- The repository is now `Grimanii/Opportunity-Scout`; links and the plugin command use the new name. The README says the GitHub tests run once Actions is enabled, rather than claiming they already run.
- Tests: a new suite (36 checks, one or more per audit finding), and the build-plan fuzz suite now writes times with time zones (it finds the old crash in 39 of 200 runs).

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
