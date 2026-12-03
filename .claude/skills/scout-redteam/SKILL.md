---
name: scout-redteam
description: "Try hard to break the latest idea check: a fresh critic, a fact-check and 3 new judges, then shows what changed."
argument-hint: '[run folder]'
disable-model-invocation: true
---

Run the opportunity-scout skill in **redteam mode**. Target run: $ARGUMENTS (empty = newest folder in `scout/runs/`).

Follow "Redteam mode" in the core skill. End with the updated visual report and at most 6 lines: chance before and after, verdict before and after, and the biggest change in plain words, then the "What to do next" block.

Core skill: `${CLAUDE_SKILL_DIR}/../opportunity-scout/SKILL.md` (the sibling skill folder; in a project install `.claude/skills/opportunity-scout/SKILL.md`). Resolve SCRIPTS as its "Paths" paragraph says. Named subagents: `scout-discovery`, `scout-reviews`, `scout-pains`, `scout-market`, `scout-skeptic`, `scout-verifier`, `scout-judge` (in `.claude/agents/`).
