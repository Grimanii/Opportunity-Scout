# Contributing

Thanks for helping. Bug reports, ideas and pull requests are all welcome.

## Report a bug or ask for something

Open an [issue](https://github.com/Grimanii/Opportunity-Scout/issues/new/choose) and pick a template. For a bug, the most useful things are:

- the command you typed (for example `/scout "an app that ..."`),
- what you expected and what happened,
- the last lines of the chat, or the `state.json` from `scout/runs/<your run>/`.

Leave out anything private from `scout/team.md` or your idea if you don't want it public.

## Make a change

1. Fork the repository and create a branch.
2. Make the change. Scripts use the Python standard library only and must work on Python 3.8 or newer.
3. Run the tests from the repository root. They need no network and take about a minute:

   ```
   python3 tests/run_all.py
   ```

4. If you changed `install.sh`, also run `shellcheck install.sh`. It has to keep working with bash 3.2 (the default on macOS), so no `declare -A`, `mapfile`, `${var,,}` or `|&`.
5. Add a line under a new heading at the top of `CHANGELOG.md`.
6. Open a pull request. The template has a short checklist.

## Where things live

| You want to change | Look in |
|---|---|
| What the skill does, step by step | `.claude/skills/opportunity-scout/SKILL.md` |
| How ideas are scored | `references/scoring-rubric.md` and `scripts/score.py` |
| The research agents | `.claude/agents/scout-*.md` and `references/agent-contracts.md` |
| The report page | `scripts/render_report.py` |
| The build plan and recommended repos | `scripts/build_plan.py`, `assets/repo-catalog.json` |
| The slash commands | `.claude/skills/scout*/SKILL.md` |

To add a repository to the recommendation list, add it to `assets/repo-catalog.json` and run `python3 .claude/skills/opportunity-scout/scripts/check_repos.py owner/name`. It checks that the repository exists and reads its licence.

## Make a release (maintainers)

1. Set the version in `.claude-plugin/plugin.json` and `.claude/skills/opportunity-scout/SKILL.md`, and add a `## x.y.z (date)` section to `CHANGELOG.md`.
2. Merge to `main`, then tag: `git tag vX.Y.Z && git push origin vX.Y.Z`.
3. The Release workflow checks the versions, builds the zip and `.skill` file with `tools/build_release.py`, tests the built zip on Python 3.8 and publishes the release with checksums.

By contributing you agree that your contribution is licensed under the Apache License 2.0.
