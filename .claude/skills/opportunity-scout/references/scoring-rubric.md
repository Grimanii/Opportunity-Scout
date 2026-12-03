# Scoring rubric

Contents: 1 Who scores what · 2 Competitor scores · 3 Space factors and anchors · 4 Formula · 5 Confidence · 6 Hackathon fit and rule gate · 7 Idea selection (compare mode) · 8 Known limits · 9 Calibration rules · 10 Long-term checks (v2.3)

`scripts/score.py` implements sections 2-6, `scripts/panel.py` section 1, `scripts/rank_ideas.py` section 7. Change constants only in the scripts and say so in the report.

## 1. Who scores what

- **Researchers** collect evidence and give `*_hint` values only.
- **merge_evidence.py** computes objective fields (rating, review count, price, sources) and evidence statistics (reviews read, source types). These are never self-reported.
- **Judges** (2-3 independent agents, no web access) score the subjective fields from the evidence files: competitor closeness, momentum, complaint severity; the six space factors; hackathon criteria; rule compliance.
- **panel.py** enforces a quorum (full 3, quick 2, compare 1 judges; else exit 5 or PARTIAL with `--allow-partial`), drops invalid values (non-numeric, outside 0-10), and takes the median per field. A field missing from some judges is reported, not treated as agreement; a factor scored by one judge gets uncertainty >= 2. Uncertainty = max(median stated uncertainty, half the judge spread, 0.5). Spread >= 3 marks a field `contested`; 3+ contested factors force low confidence.

Rationale: separating evidence from judgment, and using several independent judges, reduces the single-scorer anchoring that makes one-shot estimates overconfident. Disagreement becomes measured uncertainty instead of a guess.

## 2. Competitor scores

| Field | Scale | How to score |
|---|---|---|
| closeness | 0-10 or unknown | Judges only; researcher hints are never used as scores. Unknown = excluded from threat and listed, never treated as 0. 10 same user, job and moment; 7 same job, different user or channel; 4 adjacent job or module in a suite; 1 generic tool bent to the job |
| rating | site scale | Aggregate rating from the source with most reviews, with URL. `rating_min` defaults to 1 (set 0 for 0-10 scales) |
| review_count | integer | Count on that same page. Accepts `1,234`, `1 234`, `28.5k` |
| momentum | 0-10 | 9-10 funding/launch/major release in last 6 months and growing; 5 steady, updates in last year; 1-2 no updates > 18 months, layoffs, acquired and neglected |
| complaint_severity | 0-10 | How badly reviews say it fails our job. 9-10 repeated (3+ reviews, 2+ sources) complaints that block the job; 5 recurring friction with workarounds; 1-2 complaints unrelated to our job |

Derived:
- satisfaction = (rating - rating_min) / (scale - rating_min) x 10
- volume = min(10, 2.5 x log10(reviews + 1)): 10 reviews 2.6, 100 5.0, 1 000 7.5, 10 000 10
- open_space `auto` is derived only from >= 2 scored competitors; otherwise it stays unknown with "INSUFFICIENT COMPETITIVE EVIDENCE". Few competitors is not evidence of demand: score.py warns when open_space >= 7 while gap_severity is low, unsourced or unknown.
- **threat** = closeness/10 x (0.4 satisfaction + 0.3 volume + 0.3 momentum), missing parts dropped and weights renormalised. A threat resting on one field is flagged.
- **gap** = closeness/10 x complaint_severity. High gap on a close competitor is the wedge.

## 3. Space factors (0-10, uncertainty +/- 0.5-3)

| Factor | Weight | 0-2 | 5 | 8-10 |
|---|---|---|---|---|
| gap_severity | 0.25 | Users are fine with what exists; complaints cosmetic | Recurring friction, workarounds, some willingness to switch | Repeated, sourced pain that blocks the job; people pay for or build workarounds |
| distribution | 0.20 | No route to users; paid ads only | Some channel (community, partner), untested | Warm access to target users/buyers now (listed in scout/team.md) |
| open_space | 0.15 | Several loved, active, close competitors (top-3 threat ~8+) | Close competitors with clear weaknesses | Nobody close, or only weak/stagnant ones. Default `auto` = 10 - mean threat of top-3 |
| unfair_advantage | 0.15 | Copyable in a week; no data, channel or expertise edge | Some domain expertise or partial data | Proprietary data, existing customers, regulatory/technical moat, rare expertise (from scout/team.md) |
| buildability | 0.15 | Core value needs months, hardware, regulated data or unavailable APIs | Core flow possible in the timebox with heavy faking | Core flow works for real in the timebox with available APIs/data |
| switching_ease | 0.10 | Deep integration, multi-year contracts, data lock-in | Moderate migration | Can run alongside current tools in a day |

Weights: pain and distribution decide most early outcomes, so together 45 %. Distribution and unfair_advantage must be scored from scout/team.md; without a team profile they are `inferred` and confidence drops.

A factor with `score: null` becomes 5 +/- 3 and is listed as unknown. Three or more unknown factors = **INSUFFICIENT EVIDENCE**: the % may be shown only as a placeholder prior, labelled as such.

`gap_severity` is checked against the review-derived suggestion (closeness-weighted complaint severity of competitors with closeness >= 5). A difference > 2 is a warning that must be justified in the report.

## 4. Formula

1. Composite **C = sum(weight x score) / 10** (0-1).
2. **P_raw = 1 / (1 + e^(-8 (C - 0.6)))**: C 0.4 -> 17 %, 0.6 -> 50 %, 0.8 -> 83 %.
3. Shrink to a base rate: **P = lambda x P_raw + (1 - lambda) x base_rate**, lambda 0.8 / 0.6 / 0.4 for high / medium / low confidence (0.2 when INSUFFICIENT EVIDENCE), base_rate default 10 % (override in brief.json with a cited reference class).
4. Caps: gap_severity <= 3 caps at 15 %; distribution <= 2 at 20 %; buildability <= 2 at 25 %.
5. Clip to 2-90 %.
6. Range: 5 000 Monte Carlo draws (seed 42). Each factor varies uniformly within its uncertainty, plus a **common shock** of +/- 0.5 x mean uncertainty applied to all factors at once (our errors are correlated: one optimistic analyst inflates every factor). Lambda +/- 0.15, base rate +/- 50 %. Report p10-p90.
7. Sensitivity: each factor is moved across its own +/- range with the others fixed; the swing in percentage points is reported. The top one is "the single factor whose change would move the result most" and goes into Unknowns with its fastest test.

"Take the space" (`space_definition`) defaults to "a defensible foothold in the wedge: >= 10 paying customers or 3 committed pilots within 12 months, if pursued full-time". It is not the chance of winning the hackathon.

## 5. Confidence (computed; can only be lowered via `confidence_override`)

One point each (7): >= 5 competitors scored; >= 30 reviews/threads read; >= 3 source types; no unknown factors; >= 80 % of factors sourced (`inferred` does not count; auto open_space does); <= 25 % of competitor rating/count/momentum fields unknown; every competitor has a source URL. High 6-7, Medium 3-5, Low 0-2. Insufficient evidence or 3+ contested factors force Low. High also needs at least one URL the verifier marked supported (v2.3); otherwise it is capped at Medium.

## 6. Hackathon fit (0-100, not a probability) and rule gate

Use the event's published criteria and weights when known (put them in `brief.json` -> `hackathon_criteria` as `{"name": weight}`). Defaults when unknown:

| Event type | Criteria (equal weight) | Basis |
|---|---|---|
| Fixathon / challenge-partner event | works_on_real_data, operational_impact, deployability, clarity, challenge_alignment | fixathon.ai describes judging on how well it works on the partner's data, operational impact, deployability and clarity |
| Generic hackathon | technical_execution, design_usability, impact, originality, presentation | Devpost's common criteria |

Criteria with `score: null` are skipped (not counted as 0).

**Rule gate (fail-closed)**: judges set `rule_compliance.checks` = `challenge_match`, `new_work_only`, `other_rules` (true/false) plus `pass`. Status is PASS only if every judge passed every check; FAIL if any is false; otherwise UNKNOWN. UNKNOWN and FAIL both set the selection score to 0; UNKNOWN means "check it", not "allowed". It fails when the idea breaks an event rule (e.g. it builds on an existing project or startup when the event allows only new work; outside the team's registered challenge). A failed gate sets the selection score to 0 and must be stated in the TL;DR.

## 7. Idea selection (compare mode)

`selection = gate x (0.5 x hackathon_fit/100 + 0.3 x chance/0.90 + 0.2 x long_term/100) x 100`. Hackathon fit carries the most weight because tomorrow's decision is judged by the jury; the market chance decides whether the project is worth continuing; the long-term outlook (section 10) keeps a thin AI wrapper or a soon-absorbed feature from topping the ranking on demo appeal alone. Change the weights with `--w-fit` and `--w-long` (e.g. `--w-fit 0.3 --w-long 0.3` if the team plans to continue as a company; `--w-long 0` restores the v2.2 formula). An idea without a long-term score is ranked on the other terms (weights renormalised) and flagged. A risk-adjusted score uses p10 instead of the central chance and multiplies by 1.0 / 0.85 / 0.6 for high / medium / low confidence; low-confidence, insufficient or partial-panel ideas are flagged "not reliably comparable". Top two within 5 points = tie; decide on data access, team energy and demo wow.

## 8. Known limits of this model

- Weights, the logistic curve and the 10 % base rate are stated assumptions, not fitted to historical outcomes. The % is decision support, not a validated probability.
- Judges share one underlying model: the median reduces noise, not shared bias. The common shock widens the range for this, partly.
- Factors overlap (distribution vs unfair_advantage; gap vs switching_ease). Judges should not count one signal in two factors; name the factor it belongs to.
- The default outcome ("10 paying customers or 3 pilots in 12 months") is not venture scale; set `space_definition` and a matching `base_rate` when the question is different (hackathon placement, startup formation, venture scale).
- Market size, unit economics (CAC, LTV, margin), sales cycle and capital need are not scored as numbers. Since v2.3 they are judged coarsely in `scalability` (section 10); a real TAM/CAC/LTV model is still out of scope. List the numbers under Unknowns when the decision is about a company rather than a hackathon.

## 9. Calibration rules

- Range first, point estimate second. Words: < 15 % unlikely; 15-35 % possible, long shot; 35-60 % credible; > 60 % strong (only with high confidence).
- Start from the outside view (base rate of similar entrants), then adjust with specific evidence (reference-class forecasting; Kahneman & Lovallo; Flyvbjerg).
- The red-team pass is done by the judges (`red_team` field) using the skeptic's evidence; any sourced strong kill argument must lower a factor or be rebutted with a source in the report.
- Do not round toward what the user hopes for. Thin evidence = say low confidence and list the fastest way to raise it.

## 10. Long-term checks (v2.3): real problem, AI wrapper, scale, 5-year durability

Four questions every report answers, scored 0-10 by the judges in `long_term` (same median/uncertainty/contested rules as factors in panel.py). They are reported next to the 12-month %, in the TL;DR and in the section "Durability and scale". Two of them also move the %; the other two are flags, because the default `space_definition` is a 12-month foothold, not a 5-year company.

| Check | Question | 0-2 | 5 | 8-10 | Effect |
|---|---|---|---|---|---|
| `problem_reality` | Is this a real problem someone pays to solve? | Only vendor claims or our assumption; no independent user or buyer evidence | Recurring pain from >= 2 independent sources, but no budget, price or willingness-to-pay evidence | >= 3 independent sources plus buyer-side evidence: budget line, tender, regulation that forces action, people paying for workarounds | <= 3: flag NOT A VALIDATED PROBLEM and cap the chance at 15 % |
| `ai_wrapper_risk` (higher = worse) | Is it just an AI layer / wrapper? | Value comes from proprietary or partner data, physical-world or OT integration, a regulated process, a network or a workflow the model cannot reach; the model is a swappable part | Model plus some domain data or workflow integration that takes months to copy | The core value is a prompt and UI over a frontier model or a public API; no proprietary data; a model provider's next release, a free open-source repo or an incumbent's copilot replicates it | >= 7: flag AI-WRAPPER RISK and cap `unfair_advantage` at 4 |
| `scalability` | Will it scale beyond the wedge? | Bespoke per customer, < ~100 reachable buyers, services-heavy, or inference/hardware cost per customer above the price it can charge | Repeatable in one country or segment; unit economics plausible but unverified | Sourced evidence of thousands of buyers or a large spend pool, a repeatable sales motion, low marginal cost, works across borders | <= 3: flag SCALE RISK |
| `durability_5y` | Will it still be valuable in 5 years as AI capability accelerates? | The value is "AI can now do X": general models, agents, OS/cloud platforms or incumbents will make it a free feature within 1-3 years | Durable anchor exists (data, integration, trust) but the AI part will commoditise; must keep moving | Better models make the product better, not obsolete: it owns data, distribution, physical assets, a regulatory position or a buyer relationship that compounds | <= 3: flag 5-YEAR DURABILITY RISK |

Evidence rules: score from the evidence files like any factor (source URL or `inferred: <reason>`). `ai_wrapper_risk` and `durability_5y` use the skeptic's `wrapper_test` and `five_year_test`, incumbent feature risk and open-source competitors; `scalability` uses the market agent's `scale` signals; `problem_reality` uses pains, complaints and the sector lens's "demand evidence that counts". A score without a source gets uncertainty >= 2. "Long-term outlook" in scores.md = mean of problem_reality, 10 - ai_wrapper_risk, scalability, durability_5y (0-100, shown only when >= 3 are scored); it is not a probability, is not part of the 12-month %, and enters the compare-mode selection score with weight 0.2 (section 7). A Go verdict with any long-term flag needs a written justification (the validator warns).
