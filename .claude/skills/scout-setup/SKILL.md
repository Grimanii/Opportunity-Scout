---
name: scout-setup
description: "Tell the scout about your team and the event once (skills, contacts, data, challenge, rules). Every later check gets better."
argument-hint: '[team | event <url>]'
disable-model-invocation: true
---

Run the opportunity-scout skill in **setup mode**. Argument: $ARGUMENTS

- No argument: create `scout/team.md` and `scout/event.md` from the core skill assets if missing (if the user names the event in the core skill's `references/example-event-profile.md`, prefill from it and re-check the event page), then ask for the missing facts in one message and write them.
- `team`: update only team.md.
- `event <url>`: fetch the URL and update event.md (challenge briefs, data sources, rules, judging criteria and weights, deadlines). Quote hard rules exactly. Mark anything not found as unknown.

Ask the questions in plain words, in one message. When done, end with the "What to do next" block from the core skill ("Talking to the user").

Core skill: `${CLAUDE_SKILL_DIR}/../opportunity-scout/SKILL.md` (the sibling skill folder; in a project install `.claude/skills/opportunity-scout/SKILL.md`). Resolve SCRIPTS as its "Paths" paragraph says. Named subagents: `scout-discovery`, `scout-reviews`, `scout-pains`, `scout-market`, `scout-skeptic`, `scout-verifier`, `scout-judge` (in `.claude/agents/`).
