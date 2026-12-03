---
name: scout
description: "Full check of one idea (about 30 min): who already does it, what their users complain about, your chance of real customers, the four big long-term questions and what to build first. Ends with a visual report page."
argument-hint: '"<idea in one line>"'
disable-model-invocation: true
---

Run the opportunity-scout skill in **full mode** on this idea:

IDEA: $ARGUMENTS

If IDEA is empty, ask for it in one line and stop. Otherwise read the core skill and follow "Full mode" steps 0-8 without asking further questions (state assumptions in brief.json). Read `scout/team.md` and `scout/event.md` first if they exist. Launch every wave in a single message. Follow "Talking to the user" in the core skill: one opening line, % progress lines, no chatter. Finish with step 9 (visual report page) and the short final message, and end with the "What to do next" block (usually `/scout-build` first).

Core skill: `${CLAUDE_SKILL_DIR}/../opportunity-scout/SKILL.md` (the sibling skill folder; in a project install `.claude/skills/opportunity-scout/SKILL.md`). Resolve SCRIPTS as its "Paths" paragraph says. Named subagents: `scout-discovery`, `scout-reviews`, `scout-pains`, `scout-market`, `scout-skeptic`, `scout-verifier`, `scout-judge` (in `.claude/agents/`).
