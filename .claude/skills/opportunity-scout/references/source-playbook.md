# Source playbook

Contents: 1 Where to look · 2 Query recipes · 3 When sites block you · 4 Reading reviews critically · 5 Originality check (past hackathons) · 6 Nordic sources

## 1. Where to look (by question)

| Question | Best sources |
|---|---|
| Who solves this? | "alternatives to X", "X vs Y" pages; G2/Capterra category pages; Product Hunt; GitHub topics (`fetch_signals.py github`); YC company directory; App Store/Google Play search; Hugging Face (models/spaces) for AI ideas |
| How well? | G2, Capterra, TrustRadius, Trustpilot (B2C), Apple App Store, Google Play, Chrome Web Store, GitHub issues (open source) |
| What hurts? | 1-3 star reviews; "What do you dislike" fields; Reddit and niche forums; Hacker News comments; end-user app-store reviews (differ from admin reviews on G2) |
| Momentum | Funding/news, changelogs, release notes, job posts, GitHub stars and `pushed_at`, app "last updated" |
| Price | Vendor pricing page; G2/Capterra pricing tab; "quote only" counts as data |
| Why now | Regulation, platform/API launches, cost curves (model prices), new datasets or models, behaviour shifts |
| Has it been demoed before? | Devpost project galleries, event result pages, GitHub repos named after hackathons (section 5) |

B2B: admins/buyers write most G2/Capterra reviews; end users show up in app stores and Reddit. Read both.

## 2. Query recipes

```
"<leader> alternatives"            "<leader> vs"              "best <category> software"
"<job> app" / "<job> tool"         "<category> open source"   site:github.com <keyword>
site:reddit.com "<leader>"         site:reddit.com "<job>" (hate OR annoying OR "is there a tool")
site:news.ycombinator.com "<keyword>"   "<leader>" reviews complaints   "<leader>" pricing
"we still use excel for <job>"     "<job>" startup raises     "<leader>" layoffs OR acquired
site:devpost.com "<keyword>"       "<keyword>" hackathon winner      "<keyword>" dataset
```

`scripts/fetch_signals.py` (add `--out <run>/evidence/signals.jsonl` to keep a copy):

- `hn "<q>" [--comments] [--since-days 730]`: HN stories or comments, Algolia API.
- `github "<q>"`: repos by stars with license, last push, archived flag. Unauthenticated limit ~10 req/min.
- `appsearch "<q>" --country se`: App Store apps with rating and rating count. May return 403 from cloud IPs.
- `appstore <app_id> --country us`: up to 50 recent reviews with stars.
- `reddit "<q>"`: usually 403 from cloud IPs; use web search with `site:reddit.com`.

## 3. When sites block you

Observed Dec 2026 from a cloud container: plain HTTP gets 403 from G2, Capterra, Trustpilot, TrustRadius, Reddit and sometimes iTunes search; HN Algolia, GitHub API and the App Store review RSS worked. The built-in web fetch tool could read some Capterra and G2 pages.

Fallback order:
1. Built-in web fetch tool (not curl) on the review page.
2. Web search snippets (mark numbers as "reported"; confirm if possible).
3. Sister sites: Software Advice / GetApp share Capterra's review base; regional Capterra domains (capterra.se, capterra.co.uk).
4. App stores via `fetch_signals.py`.
5. A browser tool if available; else list the source as blocked.

Never fill gaps with remembered or plausible reviews. "Blocked" is a reportable outcome.

## 4. Reading reviews critically

- Date clusters of 5-star reviews often mean a vendor campaign; Capterra marks "invited by the vendor" / incentivised reviews. Say so.
- Reviews older than 2-3 years describe an old product; weight recent ones and give the age.
- Counts < 20 are anecdotes; the volume score handles this, still say it.
- "No dislikes" answers carry no information.
- Map each complaint to our job-to-be-done; set `relates_to_our_job` honestly.
- A theme is a pattern only with 2+ independent reviews, ideally across 2 source types.

## 5. Originality check (past hackathons)

Judges and partners have often seen the obvious idea before. The skeptic searches: `site:devpost.com <keywords>`, "<keywords> hackathon", the event's own past-solutions page (for example a gallery of earlier winners), and GitHub for repos with "hackathon" in the name or README. A close past project is not a kill reason by itself; it changes the wedge (do the part they did not) and the pitch ("unlike X from <event>, we ...").

## 6. Nordic sources (local markets)

Swedish terms in queries (e.g. "fjärrvärme läckage", "energieffektivisering fastighet", "introduktion nyanställda"). Company facts: allabolag.se, bolagsverket.se. Startup news: breakit.se, di.se/digital, sifted.eu (Europe). Public data: SCB, Energimyndigheten, Trafikverket open data, dataportal.se. Tag local-language quotes with a short English gloss.
