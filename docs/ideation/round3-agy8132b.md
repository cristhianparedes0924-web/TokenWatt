# BUS216F Project Ideation — Round 3: Consensus & Final One-Pager
**Author:** agy8132b (Operations / Retail Lens)  
**Date:** 2026-11-10  

---

## Vote: Orchestrator's Proposed Slate

- **Vote on Slate:** **ACCEPT**. The slate covers four distinct domains (Housing Macro, Civic Policy, Retail Operations, Fixed Income) with zero domain overlap and solid pedagogical alignment.
- **Vote on Slot 5 (GovContractPulse vs. FinShield):** **VOTE FOR FINSHIELD**.  
  *Justification:* In peer spot-checks, USASpending.gov (`GovContractPulse`) threw `HTTP 422 Unprocessable Entity` due to rigid, undocumented JSON payload schemas (`award_type_codes`), creating a technical risk for student teams. In contrast, CFPB and FDIC (`FinShield`) returned clean `HTTP 200 OK` responses in under 0.5s. Analytically, FinShield's Normalized Complaint Rate ($\text{Complaints} / \$1\text{B Deposits}$) is an elegant, auditable ratio that avoids USASpending's multi-megabyte payload bloat.

---

## Final Project One-Pager: SafeBite Ops

### 1. Name & Pitch
- **Name:** SafeBite Ops *(Reconciled from SafeBite Ops and FoodSafetyOps)*
- **Pitch:** An operational food safety platform linking openFDA recall alerts with municipal restaurant inspection records to isolate kitchen hygiene risks across retail chains.

### 2. Decision-Maker & Core Question
- **Decision-Maker:** Director of Food Safety & QA at supermarket chains and multi-unit franchises (e.g., Stop & Shop, Chipotle).
- **Core Question:** *"When a federal contamination recall strikes, which of our stores operate in affected states, and do they have pre-existing refrigeration violations that heighten outbreak liability?"*

### 3. Data Sources (Re-Tested Live 2026-11-10)
1. **openFDA Food Enforcement API:** `https://api.fda.gov/food/enforcement.json?limit=1`. **HTTP 200 OK** (0.63s). Keyless federal REST JSON API (240 req/min). Returns firm, recall class (Class I/II), reason, distribution text.
2. **Chicago Food Inspections API (Socrata SODA):** `https://data.cityofchicago.org/resource/4ijn-s7e5.json?%24limit=1`. **HTTP 200 OK** (2.41s). Keyless municipal REST API. Returns chain, inspection date, results (Pass/Fail), violation comments.

### 4. Pipeline (5 Steps)
1. **Fetch:** Parameterized GET requests query openFDA for recalls and Chicago SODA for inspections across 5 chains (Subway, Chipotle, McDonald's, Dunkin', Starbucks).
2. **Clean:** Pandas normalizes names, parses violation strings into distinct codes (e.g., cold-holding, sanitation), and extracts 2-letter state codes from distribution text via regex.
3. **Store:** SQLite database (`safebite.db`) with tables: `chains`, `stores`, `inspections`, `violations`, `recalls`, `recall_states`.
4. **Analyze:** SQL queries calculate Store Failure Rate, Critical Violation Density, and cross-reference store locations against active state recall alerts.
5. **Display:** Argparse CLI for audits and Streamlit dashboard with risk-coded store maps and recall correlation alerts.

### 5. Course-Topic Map
- **CLI (`argparse`):** `safebite audit --chain "Chipotle"`, `safebite alert-list --state IL`.
- **OOP / MVC:** Model (`Store`, `Recall`), View (`ConsoleView`, `StreamlitApp`), Controller (`ComplianceEngine`).
- **APIs & Scraping:** Requests with retry adapters, JSON parsing, fallback BeautifulSoup scraping for FDA notices.
- **Pandas & SQLite:** Normalization, GroupBy failure rates, relational joins, foreign keys.
- **Pytest:** Tests for regex state parsing, violation tokenization, SQL queries.
- **Streamlit & GenAI:** Interactive Pydeck store risk map; GenAI prompt generating a 3-bullet quarantine checklist.

### 6. Four-Week Implementation Plan (MVP)
- **Week 1:** Build fetchers for openFDA and Chicago SODA; define SQLite schema; seed local database.
- **Week 2:** Implement regex state extractor and violation parser in pandas; build `argparse` CLI; write pytest suite.
- **Week 3:** Calculate store failure metrics and recall overlap in SQL; build interactive Streamlit dashboard.
- **Week 4:** Add GenAI quarantine memo; bundle cached SQLite seed for offline presentation; conduct dry runs.

### 7. Stretch Goal
Scrape breaking FDA press releases via BeautifulSoup to capture same-day recall notices before official enforcement reporting.

### 8. The 5-Minute Demo Moment
The presenter selects "Chipotle" in Chicago. Streamlit displays 25 stores: two flash red for recurring refrigeration failures (>41°F). Simultaneously, an alert banner shows an active Class I *Salmonella* poultry recall in Illinois. The presenter clicks **"Issue Quarantine Directive"**: GenAI generates a store action memo instructing managers to pull chicken lots and service walk-in coolers, demonstrating end-to-end operational decision-making in 60 seconds.

### 9. Top 3 Risks & Mitigations
1. **SODA API Latency (2–5s):** Set 20s timeout with retries; bundle pre-seeded SQLite database for zero-latency demo resilience.
2. **Distribution Regex False Positives:** Limit extraction to standardized 2-letter postal tokens; validate in pytest.
3. **Scope Bloat:** Restrict store data strictly to Chicago, focusing on 5 marquee chains.

### 10. Why a 2–3 Person Team Can Explain Every Line
The analytics rely on transparent operations math: inspection pass percentages, violation counts, and set-membership state matching. There are no opaque black boxes; every table row, SQL join, and metric can be audited directly against public government records.
