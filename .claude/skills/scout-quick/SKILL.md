---
name: scout-quick
description: "Quick check of one idea (about 12 min). Same questions as the full check with fewer researchers. Ends with a visual report page."
argument-hint: '"<idea in one line>"'
disable-model-invocation: true
---

Run the opportunity-scout skill in **quick mode** on this idea:

IDEA: $ARGUMENTS

If IDEA is empty, ask for it in one line and stop. Follow "Quick mode" in the core skill. Do not wait for slow agents beyond 12 minutes; record gaps under Unknowns. Validate the report, then do step 9 of full mode (visual report page). Follow "Talking to the user" in the core skill: % progress lines, short final message, and the "What to do next" block.

Core skill: `${CLAUDE_SKILL_DIR}/../opportunity-scout/SKILL.md` (the sibling skill folder; in a project install `.claude/skills/opportunity-scout/SKILL.md`). Resolve SCRIPTS as its "Paths" paragraph says. Named subagents: `scout-discovery`, `scout-reviews`, `scout-pains`, `scout-market`, `scout-skeptic`, `scout-verifier`, `scout-judge` (in `.claude/agents/`).
