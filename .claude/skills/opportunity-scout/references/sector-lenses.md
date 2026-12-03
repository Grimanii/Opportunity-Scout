# Sector lenses

Contents: 1 How lenses work · 2 Energy & climate · 3 Physical AI, robotics & industrial · 4 AI safety & security tooling · 5 Regulated sectors (health, fintech, legal, public) · 6 B2B SaaS / AI tools (default)

## 1. How lenses work

Review sites and Reddit under-represent industrial, energy and regulated buyers: an expensive problem may never get a G2 review. A lens changes **which evidence counts** and **caps factors when that evidence is missing**. It does not add factors to the formula.

- The orchestrator sets `brief.json` -> `"sector_lenses": ["energy", ...]` (several may apply, e.g. `["physical-ai", "regulated"]`).
- Researchers add the lens's sources to their searches.
- Judges apply the evidence bars below. A cap means: without that evidence, the factor may not exceed the stated score. Write "capped by <lens>" in the factor's evidence line.
- The report states which lenses were applied, and the lens's buyer and budget line.

Lenses cover energy, physical AI and AI safety (common hackathon tracks) plus a generic regulated lens. Other sectors use lens 6 plus lens 5 where regulation applies.

## 2. Energy & climate (`energy`)

- **Buyers**: utilities and grid operators (DSO/TSO), district-heating companies, property owners and managers, industrial energy managers, energy-service companies. Long sales cycles, procurement, pilot-first.
- **Sources**: ENTSO-E Transparency Platform, Svenska kraftnät, Nord Pool data, Energimyndigheten statistics, Boverket (building energy rules), EU Energy Performance of Buildings Directive, partner data from the challenge brief, utility tenders (upphandlingar), sector bodies (Energiföretagen).
- **Demand evidence that counts**: regulation that forces action, published tenders or pilots, operator statements, measured loss/waste figures, cost of the problem in SEK/MWh.
- **Evidence bars**:
  - gap_severity <= 6 without buyer-side evidence (tender, regulation, operator statement, measured cost).
  - buildability <= 6 unless a real dataset or partner data source is identified with URL.
  - distribution <= 4 without named warm access to a buyer type in scout/team.md.
  - Claimed emission or energy savings must state the baseline and method; otherwise mark `inferred`.

## 3. Physical AI, robotics & industrial (`physical-ai`)

- **Buyers**: operations/plant managers, maintenance leads, system integrators, OEMs. Value is measured in downtime, throughput, scrap, safety incidents.
- **Sources**: robotics and simulation stacks (ROS 2, NVIDIA Isaac Sim), open robot datasets (e.g. Open X-Embodiment), integrator and OEM case studies, trade press, standards (ISO 10218, ISO/TS 15066 for collaborative robots), EU Machinery Regulation (EU) 2023/1230, partner hardware listed in the challenge brief.
- **Demand evidence that counts**: quantified downtime/scrap/safety cost, integrator case studies, job posts for the manual task, partner statements.
- **Evidence bars**:
  - buildability <= 5 if the core claim needs hardware not available at the event; a simulation-only demo must be labelled as such in the demo script.
  - switching_ease <= 5 when the solution touches PLC/OT integration or safety-rated functions.
  - market chance discussion must name capex, installation and service model; if unknown, list it under Unknowns.

## 4. AI safety & security tooling (`ai-safety`)

- **Buyers**: AI product teams, security/red teams, risk and compliance, model providers, auditors. Budget often from security or compliance.
- **Sources**: EU AI Act obligations and timelines, NIST AI RMF, OWASP Top 10 for LLM Applications, MITRE ATLAS, open-source eval and red-team tools on GitHub (stars, last push), arXiv papers, incident databases (e.g. AI Incident Database), lab/vendor changelogs.
- **Demand evidence that counts**: regulatory obligations with dates, documented incidents, procurement/security questionnaires asking for it, adoption of open-source tools (stars, issues, forks).
- **Evidence bars**:
  - open_space: count open-source tools as competitors even if free; a popular, maintained repo is a high threat.
  - unfair_advantage <= 4 if the wedge is a wrapper around an existing open-source eval tool.
  - Any claimed detection rate must be measured on a stated dataset in the demo; else `inferred`.

## 5. Regulated sectors (`regulated`: health, medtech, fintech, insurance, legal, public sector)

- **Gate questions** (skeptic and judges): does operating the product need a licence, certification or approval (e.g. medical device classification under EU MDR, payment or e-money licence, legal professional rules, public procurement)? Who carries liability? What personal or sensitive data is processed (GDPR special categories)?
- **Sources**: the regulator's own pages first (EU and national: Läkemedelsverket, Finansinspektionen, IMY, Upphandlingsmyndigheten), then official guidance, then law firms' summaries, then press.
- **Evidence bars**:
  - buildability for the business (not the demo) <= 4 while the regulatory path is unknown; say "demo buildable, product regulated".
  - distribution <= 4 for public sector without a procurement route (framework agreement, innovation procurement, pilot budget).
  - The report's Risks section must list the regulatory path and its time/cost if known, else as an Unknown with the fastest test (one call to the regulator or a specialist).

## 6. B2B SaaS / AI tools (default, `saas`)

The default method in the rest of the skill (review sites, app stores, communities, GitHub). Additional checks: who is the buyer vs the user (admin reviews vs end-user reviews), price point vs budget owner, inference/API cost per user for AI features, and dependency on one model provider.
