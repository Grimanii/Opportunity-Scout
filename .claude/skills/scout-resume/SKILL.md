---
name: scout-resume
description: "Continue an idea check that was interrupted, without redoing finished work."
argument-hint: '[run folder]'
disable-model-invocation: true
---

Run the opportunity-scout skill in **resume mode**. Target run: $ARGUMENTS (empty = newest folder in `scout/runs/`).

Check which files exist (brief.json, evidence/*, judges/*, scores.json, out.json, report.md), tell the user in one plain line where the check stopped and its progress %, and continue from there per the core skill. End with the "What to do next" block.

Core skill: `${CLAUDE_SKILL_DIR}/../opportunity-scout/SKILL.md` (the sibling skill folder; in a project install `.claude/skills/opportunity-scout/SKILL.md`). Resolve SCRIPTS as its "Paths" paragraph says. Named subagents: `scout-discovery`, `scout-reviews`, `scout-pains`, `scout-market`, `scout-skeptic`, `scout-verifier`, `scout-judge` (in `.claude/agents/`).
