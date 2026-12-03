---
name: scout-pitch
description: "Turn the latest report into a pitch pack: a timed 2-3 minute script, likely judge questions with answers, 5 slides and a project README."
argument-hint: '[run folder]'
disable-model-invocation: true
---

Run the opportunity-scout skill in **pitch mode**. Target run: $ARGUMENTS (empty = newest folder in `scout/runs/` that has report.md).

Follow "Pitch mode" in the core skill. Use only numbers and quotes present in report.md. Write `<run>/pitch.md`. In the chat, show only the 2-3 minute script, then end with the "What to do next" block (rehearse, backup video, submit, with times).

Core skill: `${CLAUDE_SKILL_DIR}/../opportunity-scout/SKILL.md` (the sibling skill folder; in a project install `.claude/skills/opportunity-scout/SKILL.md`). Resolve SCRIPTS as its "Paths" paragraph says. Named subagents: `scout-discovery`, `scout-reviews`, `scout-pains`, `scout-market`, `scout-skeptic`, `scout-verifier`, `scout-judge` (in `.claude/agents/`).
