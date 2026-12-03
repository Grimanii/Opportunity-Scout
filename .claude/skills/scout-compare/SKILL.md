---
name: scout-compare
description: "Compare 2-5 ideas, or give a theme (theme: Energy and AI) and get ideas for it. Ranks them and recommends which to build, with a visual ranking page."
argument-hint: '"idea A" | "idea B" | "idea C"'
disable-model-invocation: true
---

Run the opportunity-scout skill in **compare mode**.

IDEAS (split on "|" or a numbered list): $ARGUMENTS

If fewer than 2 ideas are given, ask for them and stop. Follow "Compare mode" in the core skill. Check each idea against the registered challenge and rules in `scout/event.md` before spending research on it. Follow "Talking to the user" in the core skill (% progress lines, no chatter). End with the visual ranking page, one line per idea, the recommendation, and the "What to do next" block with the exact `/scout "<winner>"` command first.

Core skill: `${CLAUDE_SKILL_DIR}/../opportunity-scout/SKILL.md` (the sibling skill folder; in a project install `.claude/skills/opportunity-scout/SKILL.md`). Resolve SCRIPTS as its "Paths" paragraph says. Named subagents: `scout-discovery`, `scout-reviews`, `scout-pains`, `scout-market`, `scout-skeptic`, `scout-verifier`, `scout-judge` (in `.claude/agents/`).
