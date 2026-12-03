# Opportunity report: adaptive spaced-repetition onboarding for frontline staff

_Date: 2026-12-03 · Format: v1 run, numbers re-scored with v2 scripts · Timebox: 24 h fixathon (Norrsken Stockholm schedule used as the example) · Mode: sequential (format test run by the skill author, about 30 fetches) · Language: English_

> This is a format test of the skill on a sample problem. Every number and quote below comes from a page that was opened on 3 Dec 2026. Anything not sourced is tagged `inferred`. Note that this problem does **not** fit the Norrsken Stockholm 2026 tracks (Energy, Physical AI, AI Safety), and that event bans existing projects, so this is not a submission recommendation.

## TL;DR

- **Verdict:** Go-narrow. The space is crowded at the top (Axonify), but authoring burden and one-size-fits-all repetition show up repeatedly in reviews.
- **Chance to take the space:** 25 % (range 17-35 %), confidence: medium. Definition: ≥10 paying customers or 3 committed pilots within 12 months for the wedge below, if pursued full-time.
- **Rule check:** UNKNOWN (format example; no event rules were checked)
- **Wedge:** "SOP-to-drill". A manager drops in an SOP or PDF. AI drafts the question bank with plausible distractors, and the manager approves it. New hires get a no-login link with a pretest, so experienced staff can test out. An open-source FSRS scheduler then spaces each person's reviews.
- **Biggest gap:** writing good questions is slow and hard. It appears in reviews of 4 vendors (Qstream, Amplifire, eduMe, TalentCards).
- **Long-term checks:** real problem, AI-wrapper risk, scale and 5-year durability are unknown here: this sample predates v2.3 and its judges did not score them (see Durability and scale).
- **Biggest risk:** distribution. Enterprise frontline buyers already use Axonify-class tools, and LLM question generation is becoming a standard feature (`inferred`).

## What to do next

1. Turn the wedge into a build plan: `/scout-build` (10 min)
2. Ask two warm-access contacts from scout/team.md whether new hires would use a no-login drill link this month (today)
3. Check the kill criterion "no pilot interest from 3 managers" by Saturday 11:00

## Problem brief

| | |
|---|---|
| Problem | New frontline hires forget procedures taught in week-1 onboarding; refreshers are generic and repetitive |
| Who has it | Store/shift managers and L&D in retail, hospitality, logistics; learners are hourly frontline staff on phones |
| Job-to-be-done | When a new hire starts, I want them to retain the 20 procedures that matter, so I can trust them on the floor sooner |
| Current workaround | Shadowing, binders/PDF SOPs, LMS courses, daily-question apps (Axonify, Qstream) |
| Our angle | Assumed generic small team; no existing frontline customers (`inferred`) |
| Assumptions made | Buyer = L&D/ops in 200+ employee companies; delivery by link/SMS is acceptable |

## Similar solutions (ranked by threat)

| # | Solution | Type | Closeness | Satisfaction | Volume | Momentum | Reviews | Price | Threat | Gap | Top complaint | Source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Axonify | direct | 9 | 9.0 | 10.0 | 6.0 | 28524 | quote only; a reviewer calls price the biggest hurdle | 7.6 | 5.4 | Admin setup/config time-consuming; veterans can't test out of repetitive daily questions | https://apps.apple.com/us/app/axonify-mobile/id599679030 |
| 2 | Qstream | direct | 7 | 8.8 | 5.4 | 4.0 | 149 | unknown (listed $0.01 placeholder) | 4.4 | 3.5 | Question authoring via Word docs is time-consuming; reports hard to understand | https://www.g2.com/products/qstream/reviews |
| 3 | Arist | adjacent | 6 | 9.5 | 3.9 | unknown | 37 | unknown | 4.3 | 1.8 | Learners forget the daily lesson; text not right for every topic | https://www.g2.com/products/arist/reviews |
| 4 | SC Training (ex-EdApp) | direct | 6 | 9.2 | 2.1 | 5.0 | 6 | free up to 10 learners; $5/user/mo Premium (Capterra FAQ) | 3.5 | unknown | too few reviews to find a pattern | https://www.capterra.com/p/175891/Ed/reviews/ |
| 5 | Anki (+FSRS) | open-source | 3 | unknown | unknown | 8.0 | unknown | free (desktop) | 2.4 | unknown | built for self-learners, no admin/onboarding layer (inferred) | https://github.com/ankitects/anki |
| 6 | Amplifire | direct | 7 | unknown | 3.5 | 3.0 | 23 | unknown | 2.3 | 3.5 | Writing good questions/distractors is the hardest part; SCORM steps | https://www.capterra.com/p/172059/Amplifire/reviews/ |
| 7 | TalentCards | direct | 6 | unknown | 3.4 | unknown | 22 | unknown (pricing page not read) | 2.0 | 2.4 | Admin functions lag learner UX; character limits on questions | https://www.capterra.com/p/172393/Talentcards/reviews/ |
| 8 | eduMe | adjacent | 5 | unknown | 2.8 | unknown | 12 | unknown; one reviewer: a bit more costly | 1.4 | 2.0 | Hard to create better tests after lessons; notifications | https://www.capterra.com/p/178862/EduMe/reviews/ |
| 9 | 7taps | adjacent | 4 | unknown | 2.8 | unknown | 12 | unknown; one reviewer: Pro a little expensive | 1.1 | 0.8 | Analytics could be more detailed; limited formatting | https://www.capterra.com/p/228694/7taps/reviews/ |

Unknowns: Arist: momentum; Anki (+FSRS): rating, review_count; Amplifire: rating; TalentCards: rating, momentum; eduMe: rating, momentum; 7taps: rating, momentum

Notes: Axonify's volume comes from Apple App Store learner ratings (4.6 from 28,524 ratings); its Capterra page lists 80 reviews. Amplifire, TalentCards, eduMe and 7taps show sub-ratings only in the fetched text, so their overall rating is left `unknown` instead of guessed. Many Arist G2 reviews date from Nov 2022, which may mean a review campaign. One Amplifire Capterra review says the reviewer was invited by the vendor and got a gift card.

## Top gaps

| # | Gap | Evidence (verbatim, short) | Sources | Who leaves it open |
|---|---|---|---|---|
| 1 | Authoring good questions is slow and hard | "I find the word documents time consuming" (Qstream); "The most challenging part is developing good distractor questions" (Amplifire); "should provide an easier way to create better tests after each lesson" (eduMe) | https://www.g2.com/products/qstream/reviews · https://www.capterra.com/p/172059/Amplifire/reviews/ · https://www.capterra.com/p/178862/EduMe/reviews/ | Qstream, Amplifire, eduMe, TalentCards |
| 2 | One-size repetition: experienced staff can't test out, and answers clash with local practice | "Wish we could just test out. Been doing the same things for 40 years" and "Not every answer is correct by the way we are told to do it" (Axonify App Store); Reddit thread titles: "My company has this app we sign into daily and answer questions, but I swear none of them have correct answers" | https://apps.apple.com/us/app/axonify-mobile/id599679030 · https://www.reddit.com/r/CustomerService/comments/1qhq13s/my_company_has_this_app_we_sign_into_daily_and/ · https://www.reddit.com/r/kroger/comments/w883y2/so_is_everybody_loving_the_useless_time_draining/ | Axonify (and daily-question apps generally, `inferred`) |
| 3 | Admin setup and grouping are heavy | "the configuration stage takes a significant amount of time to learn & configure" (Axonify); "The administrative functions leave much to be desired" (TalentCards) | https://www.capterra.com/p/130669/Axonify/reviews/ · https://www.capterra.com/p/172393/Talentcards/reviews/ | Axonify, TalentCards |
| 4 | Reports are hard to act on | "What we don't like is the complication of the reports" (Qstream); "The standard reports are somewhat limited" (Amplifire); "Analytics features could be more detailed" (7taps) | https://www.g2.com/products/qstream/reviews · https://www.capterra.com/p/172059/Amplifire/reviews/ · https://www.capterra.com/p/228694/7taps/reviews/ | Qstream, Amplifire, 7taps |

## Chance to take the space

**Chance to take the space: 25 % (range 17 %-35 %, confidence: medium)**

Definition: Win a defensible foothold in the wedge (AI-generated, adaptive spaced-repetition reinforcement for week-1 frontline hires, delivered by link/SMS alongside an existing LMS): >=10 paying customers or 3 committed pilots within 12 months, if a small team pursued it full-time.

Composite C = 0.526; raw logistic = 36 %; shrunk toward base rate 10 % with lambda = 0.6 (medium confidence); evidence points 5/7 (missing: factors_sourced>=80%, competitor_fields_unknown<=25%).

| Factor | Score (0-10) | +/- | Weight | Contribution | Evidence | Source |
|---|---|---|---|---|---|---|
| gap_severity | 5.5 | 1.5 | 0.25 | 0.138 | Authoring burden recurs across 3 vendors (Qstream, Amplifire, Axonify); learners complain of repetitive questions and no test-out (App Store, Reddit titles); red-team: lowered 6 -> 5.5 because admin-side review severity is only ~3.3 and Axonify keeps 4.6 stars from 28.5k learner ratings | https://www.g2.com/products/qstream/reviews |
| distribution | 4.0 | 2.0 | 0.20 | 0.080 | inferred: buyers are enterprise retail/hospitality L&D; incumbents already sell there; no warm channel assumed for a generic team |  |
| open_space | 4.6 | 1.0 | 0.15 | 0.069 | derived: 10 - mean threat of top-3 competitors |  |
| unfair_advantage | 4.0 | 2.0 | 0.15 | 0.060 | inferred: LLM question generation is becoming standard (SC Training lists AI course creation); edge must come from data or channel | https://www.capterra.com/p/175891/Ed/reviews/ |
| buildability | 8.0 | 1.0 | 0.15 | 0.120 | Open-source FSRS scheduler (MIT) + LLM question generation from an SOP + link delivery is feasible in 24 h | https://github.com/open-spaced-repetition/fsrs4anki |
| switching_ease | 6.0 | 1.5 | 0.10 | 0.060 | Link/SMS delivery runs alongside an LMS without login (7taps and Arist reviews praise no-app, no-login access) | https://www.capterra.com/p/228694/7taps/reviews/ |

Derived open_space from competitors: 4.58 (10 - mean threat of top-3). Suggested gap_severity from reviews: 3.3 (closeness-weighted complaint severity).

Sensitivity (change in % when the factor moves across its +/- range): distribution 10 pp; gap_severity 8 pp; unfair_advantage 7 pp. Most sensitive factor: distribution.

WARNING: gap_severity 5.5 differs from review-derived 3.3 by > 2.0. Justification: learner-side complaints (App Store, Reddit titles) about repetitive questions are not captured by the admin-side review severity.

What moves it most: **distribution** (weight 0.20, ±2). A warm channel, such as an existing customer base or a challenge partner willing to pilot, would lift the central estimate to about 35-40 % (`inferred`: rerun with distribution 7).

## Red-team findings

- Axonify holds 4.6 stars from 28,524 learner ratings, so most learners do not hate it. The gap is narrower than the angry Reddit titles suggest. Source: https://apps.apple.com/us/app/axonify-mobile/id599679030
- Admin-side complaint severity, weighted by closeness, is only 3.3 out of 10 (scripts/score.py). **Change:** gap_severity was lowered from 6 to 5.5, which moved the chance from 27 % (20-34) to 25 % (17-35 with v2 scoring, which adds a correlated-error term).
- SC Training already advertises spaced repetition and AI course creation for $5 per user per month, so the AI-authoring angle alone will not stay unique. Source: https://www.capterra.com/p/175891/Ed/reviews/
- Spaced repetition for training is established and scientifically marketed: Qstream says it was developed at Harvard Medical School. Originality comes from the wedge (test-out plus SOP-to-drill), not from the method. Source: https://www.g2.com/products/qstream/reviews

## MVP wedge for the timebox

- **User and moment:** a shift manager on a new hire's first day, plus the new hire on their phone during breaks.
- **Core flow (4 steps):** 1) upload an SOP PDF; 2) AI drafts 15 questions with distractors and explanations, and the manager approves or edits them in one screen; 3) the new hire opens a link, with no login, and takes a 5-question pretest, then mastered items are skipped; 4) the FSRS scheduler queues the next reviews, and the dashboard shows who does **not** know which procedure.
- **Magic moment:** the same SOP produces two different paths. A veteran tests out in 60 seconds while a rookie gets targeted drills.
- **Proof number shown live:** minutes from PDF to a ready drill, and the number of questions skipped for the veteran.
- **Real vs. faked (disclosed):** real: question generation, pretest logic, FSRS scheduling, dashboard on seeded learners. Faked: SMS sending (shown as link/QR), SSO, HRIS sync, and multi-week history (simulated clock).
- **Out of scope:** SCORM, multi-language, content library, gamification.

### Timebox plan

| Time | Block | Output |
|---|---|---|
| 19:30-20:30 | Brief, roles, pre-mortem, data (2 real public SOPs) | Core flow on paper |
| 20:30-22:00 | Ugly end-to-end skeleton | Upload → questions → link → dashboard with fake data |
| 22:00-03:00 | Make generation + pretest + FSRS real | Magic moment works |
| 03:00-07:00 | Sleep (rotating) | |
| 07:00-09:00 | Dashboard "who does NOT know what" + simulated clock | Proof numbers |
| 09:00 | **Feature freeze** | Bug fixes only |
| 11:00-13:00 | Expert feedback session: test the hook and the problem framing | Revised pitch |
| 13:00-14:30 | Polish happy path, record backup video, README | Video + repo |
| 14:30-15:30 | Rehearse 3 times, Q&A drill ("how is this different from Axonify?") | 2-3 min pitch |
| 15:30 | Submit (deadline 16:00) | Confirmation |

### Judging-criteria map

| Criterion | How the demo shows it | Fit (0-10) |
|---|---|---|
| problem_impact | Real review quotes, plus the week-1 forgetting problem | 6 |
| technical_execution | LLM generation, adaptive pretest, FSRS scheduler running live | 7 |
| demo_wow | PDF in, quiz on a phone in 60 s; a veteran tests out live | 7 |
| originality | Test-out plus SOP-to-drill; spaced repetition itself is not new | 4 |
| presentation | Clear before/after story | 7 |

Hackathon fit: 62.0/100 (not a probability; criteria will be replaced with the event's own when published).

## Demo script (2-3 min)

1. **Hook:** "'Wish we could just test out. Been doing the same things for 40 years.' That's a real App Store review of a frontline training app with 28,000 ratings."
2. **What we built:** "Turn any SOP into a personal spaced-repetition drill in one minute. Veterans test out; rookies get exactly what they're missing."
3. **Live demo:** upload the PDF, approve the questions, open the phone link, show the veteran test-out and the rookie path, then the dashboard showing who doesn't know the fire-exit procedure.
4. **Why us / why now:** "Reviews of four vendors say writing good questions is the bottleneck. LLMs remove it, and FSRS is an open-source scheduler."
5. **Real vs. mocked:** "SMS and SSO are mocked; generation, pretest and scheduling are live."
6. **Ask:** "We want one store to pilot it for 30 days."

## Risks and pre-mortem

| Risk / failure reason | Likelihood | Mitigation | Owner |
|---|---|---|---|
| LLM produces wrong answers on stage | Medium | Manager-approval step in the flow; pre-generate the demo SOP; show the edit step | Builder |
| API key or rate limit fails live | Medium | Cached responses for the demo SOP; backup video | Builder |
| Judges: "Axonify already does this" | High | One slide: test-out plus SOP-to-drill vs. daily generic questions, citing gaps 1-2 | Pitch lead |
| Scope creep into a full LMS | High | Out-of-scope list; freeze at 09:00 | Pitch lead |
| Problem doesn't match event track | High at Norrsken 2026 | Pick a track-aligned problem; reuse this skill on it | Team |

## Kill criteria

- By 03:00 the generator cannot produce at least 12 of 15 usable questions from the demo SOP after manager edits.
- At the 11:00 expert session, two or more experts say L&D teams already get this from their current tool.
- Follow-up after the event: fewer than 3 of 10 contacted frontline managers agree to a 30-day pilot (`inferred` threshold).

## Durability and scale

Not scored in this sample (pre-v2.3 run). What the evidence above already suggests, all `inferred`: the problem is real (repeated review complaints across 4 vendors), but the core AI step (generating questions from an SOP) is a thin layer over a foundation model and is becoming a standard feature, so AI-wrapper risk and 5-year durability are the questions a v2.3 run must score before any decision beyond the hackathon.

## Unknowns and how to resolve them fast

| Unknown | Why it matters | Fastest test |
|---|---|---|
| Overall ratings for Amplifire, TalentCards, eduMe, 7taps | Satisfaction score is missing | Open the G2/Capterra product page in a browser |
| Momentum for Arist, TalentCards, eduMe, 7taps | Threat may be underestimated | Check changelogs/news for the last 12 months |
| Pricing (Axonify, Qstream, Arist) | Price wedge unknown | Pricing pages; ask a buyer |
| Buyer willingness to pay | Distribution factor is `inferred` | 10 calls with frontline L&D managers |
| Reddit thread contents | Only titles were verifiable (fetch blocked) | Open the threads in a browser |

## Sources

1. Axonify Mobile, Apple App Store (rating, count, reviews via iTunes API): https://apps.apple.com/us/app/axonify-mobile/id599679030
2. Axonify reviews, Capterra: https://www.capterra.com/p/130669/Axonify/reviews/
3. Qstream reviews, G2: https://www.g2.com/products/qstream/reviews
4. Amplifire reviews, Capterra: https://www.capterra.com/p/172059/Amplifire/reviews/
5. SC Training (ex-EdApp), Capterra: https://www.capterra.com/p/175891/Ed/reviews/
6. TalentCards reviews, Capterra: https://www.capterra.com/p/172393/Talentcards/reviews/
7. Arist reviews, G2: https://www.g2.com/products/arist/reviews
8. eduMe reviews, Capterra: https://www.capterra.com/p/178862/EduMe/reviews/
9. 7taps reviews, Capterra: https://www.capterra.com/p/228694/7taps/reviews/
10. Anki (GitHub, about 33k stars): https://github.com/ankitects/anki
11. FSRS for Anki (MIT): https://github.com/open-spaced-repetition/fsrs4anki
12. HN: "Spaced repetition systems have gotten better": https://news.ycombinator.com/item?id=44020591
13. Reddit r/CustomerService thread (title verified): https://www.reddit.com/r/CustomerService/comments/1qhq13s/my_company_has_this_app_we_sign_into_daily_and/
14. Reddit r/kroger thread (title only, via search): https://www.reddit.com/r/kroger/comments/w883y2/so_is_everybody_loving_the_useless_time_draining/
15. Norrsken Stockholm Fixathon 2026 (schedule, rules): https://events.norrsken.org/stockholm-fixathon-2026
