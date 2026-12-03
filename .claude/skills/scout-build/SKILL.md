---
name: scout-build
description: "Turn the latest idea check into a build plan: how the parts fit together, checked open-source repos (including design skills for your coding agent), who does what hour by hour, the data to use, what to cut if you fall behind, and (once building has started) a starter repo. Use replan during the event."
argument-hint: '[start | replan] [run folder]'
disable-model-invocation: true
---

Run the opportunity-scout skill in **build mode**. Argument: $ARGUMENTS

- No argument: write and check the build plan for the newest run in `scout/runs/` that has report.md (or the named run): architecture, 5-10 repos from the checked catalogue (one design skill if there is a UI), tasks and timeline. No code before the build has started.
- `start`: the build has started. Check the plan is current, create the starter repo and the walking skeleton, and run it once.
- `replan`: during the event. Read what is done, re-schedule from now, apply the cut list only where it helps, and say who does what next.

Follow "Build mode" and "Talking to the user" in the core skill: % progress lines, no chatter, a short final message, and end with the "What to do next" block.

Core skill: `${CLAUDE_SKILL_DIR}/../opportunity-scout/SKILL.md` (the sibling skill folder; in a project install `.claude/skills/opportunity-scout/SKILL.md`). Resolve SCRIPTS as its "Paths" paragraph says.
