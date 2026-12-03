# Hackathon, fixathon and MVP playbook

Contents: 1 Principles · 2 Kickoff: pick the idea in 60 min · 3 Scope one core flow · 4 Fake it honestly · 5 Timebox plan · 6 Judging criteria · 7 Demo and pitch · 8 Judge Q&A drill · 9 AI demo hardening · 10 Team roles · 11 Pre-mortem · 12 Kill criteria · 13 Pre-submit checklist · Sources

## 1. Principles

- **A small thing that works beats an ambitious thing that does not.** Over-scoping is the most common reason teams do not place (MLH).
- **Build for the demo.** Judges score what they see; parts they will not see can be hardcoded or stubbed (MLH).
- **MVP = the smallest thing that delivers value to a specific first user**, as a base to iterate from (YC, Seibel); its purpose is validated learning with minimum effort (Lean Startup).
- **Hold the problem and the user tightly, the solution loosely** (Seibel).
- **Fixathon twist:** the problem is owned by a challenge partner with real data and agreed success criteria; judging weighs how well it works on that data, operational impact, deployability and clarity (fixathon.ai). Show it working on their data.

## 2. Kickoff: pick the idea in 60 minutes

1. 0-10 min: read the challenge briefs, data sources and judging criteria; update `scout/event.md`.
2. 10-25 min: each person writes 2 ideas as one line: "<user> <moment> <promise>". Merge to 3-5.
3. 25-50 min: `/scout-compare "idea 1" | "idea 2" | ...` (quick evidence + ranking).
4. 50-60 min: pick by the ranking table, then sanity-check three things the table cannot: is the partner's data actually available tonight, can we show the magic moment in 60 s, does the team want to build it. Then `/scout <winner>` in the background while the builders start the skeleton.

Ask the challenge owner or an expert one question in the first hours: "If we showed you X working on your data tomorrow, would it matter?" A no is the cheapest kill.

## 3. Scope one core flow

```
User: <one specific person, e.g. "night-shift operator, district heating plant">
Trigger: <moment the pain happens>
Core flow (3-5 steps): 1 ... 2 ... 3 ...
Magic moment: <the before/after a judge must see>
Proof: <one number shown live: minutes saved, errors caught, % correct on partner data>
Out of scope: <everything else>
```

Test: can you demo the magic moment in under 60 seconds? If not, cut.

## 4. Fake it honestly (Wizard of Oz / concierge)

- Allowed: seeded data, hardcoded auth, mocked integrations, a human-in-the-loop step, pre-computed results for the demo dataset.
- Not allowed: claiming something works live when it does not. Say "this step is mocked for the demo; here is how it works in production".
- Never fake the core claim the project is judged on (if the project is "AI detects X", detection must be real on at least the demo data).

## 5. Timebox plan (24 h default; scale proportionally)

| Time | Block | Output |
|---|---|---|
| 0:00-1:00 | Kickoff selection (section 2) + roles | Chosen wedge, core flow, owners |
| 1:00-2:00 | Skeleton end-to-end (ugly) | Click-through of the whole happy path, fake data |
| 2:00-10:00 | Make the core flow real | Magic moment works on demo data |
| 10:00-16:00 | Second pass: data/eval, proof number, clean UI on happy path | Proof number on screen |
| 16:00 | **Feature freeze** | Only bug fixes after this |
| 16:00-20:00 | Polish, record backup video, README, 3-5 slides | Video, repo, slides |
| 20:00-23:00 | Rehearse 3+ times with a timer; Q&A drill (section 8) | 2-3 min pitch |
| 23:00-24:00 | Submit early, buffer | Submission confirmed |

For a 2 h timebox: 15 min selection, 60 min build, freeze at 1:20, 20 min rehearse, submit at 1:50.

Sleep a few hours if possible; fatigue causes demo-breaking bugs. Use expert sessions to test the problem framing and the pitch, not to show features late.

## 6. Judging criteria

Common: technical implementation, design/ease of use, potential impact, quality/originality of the idea, demo/presentation (Devpost). MLH weighs technology, design, completion and learning, and discourages pitch-only presentations. Ties are often broken on the first criterion listed; read the rules.

For each criterion write one sentence: "We show <criterion> by <concrete thing in the demo>." Read sponsor/track prizes at the start; side tracks are often easier to win.

## 7. Demo and pitch (2-3 min)

1. **Hook (15 s)**: the user and the pain, with one real number or quote from the report.
2. **What we built (10 s)**: one sentence, simplest language (YC).
3. **Live demo (60-90 s)**: happy path, magic moment, proof number on screen.
4. **Why us / why now (15 s)**: the gap competitors leave (cite review evidence) and our edge.
5. **Real vs mocked (10 s)**: one honest line.
6. **Next step / ask (10 s)**: pilot with the challenge owner, users to test.

Always have a recorded backup video and a screenshot fallback. Never live-code on stage.

## 8. Judge Q&A drill

Prepare a two-sentence answer, with one source each, for: "How is this different from <top-threat competitor>?", "Does it work on real data or only the demo?", "What happens when <edge case>?", "Who pays?", "What did you build in these 24 hours vs. before?", "What would you do with one more week?". `/scout-pitch` generates these from the report.

## 9. AI demo hardening

- Cache or record model responses for the demo dataset and replay them if the API is slow or rate-limited; keep the live path available.
- Pin model names and versions; keep API keys in env vars, never in the repo or slides.
- Have a second provider or a smaller local model as fallback for the core call, if feasible.
- Fix random seeds and demo inputs; test the exact demo inputs three times in a row.
- Show an evaluation number on partner data (precision/recall, error rate, time saved) rather than a single cherry-picked example.
- Note data licences and privacy of partner data in the README.

## 10. Team roles (3-4 people)

- **Builder(s)**: own the core flow end to end (backend/AI and frontend if four).
- **Product/pitch lead**: owns scope, cuts features, demo script, rehearsals, talks to experts and the challenge owner; runs the scout commands.
- **Data/eval**: owns demo data, the proof number and honesty of claims.
- One person has the final call on scope; no new features after freeze.

## 11. Pre-mortem (Klein)

At hour 1, 3 minutes alone: "It is demo time and we failed badly. Why?" Pool, cluster, top 3, mitigation + owner each. Revisit at freeze. Typical: API rate limit or key failure on stage, Wi-Fi, demo data missing an edge case, scope creep, no rehearsal, problem unclear in the first 20 s, "how is this different from X?".

## 12. Kill criteria

Decide before building; check at hour 2 and hour 10:

- The core claim cannot be made real on demo data by hour 10.
- The challenge owner/expert says the pain is not a priority or the data does not support it.
- A close competitor already does the wedge well (closeness >= 8, satisfaction >= 8, no recurring complaint on our job).
- Required data/API access is unavailable or violates the rules.
- Event rule conflict (existing project, wrong challenge).

## 13. Pre-submit checklist

- [ ] Happy path runs three times in a row on a clean device/browser
- [ ] Backup video (< 3 min) recorded and uploaded
- [ ] README: problem, what it does, how to run, what is mocked, data sources and licences, team
- [ ] Every number in the pitch has a source or is labelled demo data
- [ ] Rules checked: new work only, required tech used, submission format and deadline
- [ ] Submitted with buffer before the deadline

## Sources

- MLH, How to Win a Hackathon: https://www.mlh.com/how-to-win-a-hackathon
- MLH Standard Hackathon Rules: https://github.com/MLH/mlh-policies/blob/main/standard-hackathon-rules.md
- Devpost, Understanding hackathon submission and judging criteria: https://info.devpost.com/blog/understanding-hackathon-submission-and-judging-criteria
- Devpost Help, Judging & public voting: https://help.devpost.com/article/64-judging-public-voting
- Y Combinator, How to plan an MVP (Michael Seibel): https://www.ycombinator.com/library/6f-how-to-plan-an-mvp
- Y Combinator, How to pitch your startup: https://www.ycombinator.com/library/4b-how-to-pitch-your-startup
- Lean Startup Co., What is an MVP?: https://leanstartup.co/resources/articles/what-is-an-mvp/
- Wizard of Oz experiment: https://en.wikipedia.org/wiki/Wizard_of_Oz_experiment
- Gary Klein, Performing a Project Premortem, HBR 2007: https://hbr.org/2007/09/performing-a-project-premortem
- AI Fixathon, What is a Fixathon?: https://fixathon.ai/blog/what-is-a-fixathon/
