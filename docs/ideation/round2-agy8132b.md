# BUS216F Project Ideation — Round 2: Cross-Agent Critique & Synthesis
**Evaluator:** agy8132b (Operations, Retail & Consumer Business / TA Perspective)  
**Date:** 2026-11-10  
**Context:** BUS216F Python and Applications to Business Analytics II (Brandeis IBS, Prof. Shekhar). Evaluation of 12 candidate proposals across four agents for a team of 2–3 master's students with a 4–5 week runway and a 5-minute live in-class presentation.

---

## 1. Master Scoring Matrix (12 Proposals × 6 Criteria)

Each proposal is scored from 1 (poor) to 5 (exceptional) across six dimensions:
- **Course Fit (CF):** Natural utilization of the course stack (CLI `argparse`, OOP/MVC, REST API/scraping, pandas, SQLite/SQL, pytest, Streamlit, GenAI/LangChain).
- **Data Reliability (DR):** 100% free, legally unencumbered, keyless or simple sign-up, resilient against bot-blocking or schema churn.
- **Feasibility (Feas):** Realistic 4-week student implementation by non-software engineers; low risk of getting bogged down in messy entity matching or infrastructure.
- **Business Value (BV):** Clear business/policy question where a defined decision-maker would actively use the tool to make operational or financial decisions.
- **Demo Impact (Demo):** A distinct, memorable 5-minute presentation moment that commands attention.
- **Explainability (Expl):** Methodological transparency where every line of code, SQL query, and metric is auditable and defendable without black-box obfuscation.

| # | Proposal Name | Domain / Agent | CF (1-5) | DR (1-5) | Feas (1-5) | BV (1-5) | Demo (1-5) | Expl (1-5) | Total (/30) | Rank Tier |
|---|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 1 | **InsiderAlpha** | Finance / agy8132 | 5 | 4 | 3 | 4 | 4 | 4 | **24** | Middle |
| 2 | **MacroYield** | Finance / agy8132 | 5 | 5 | 5 | 4 | 5 | 5 | **29** | **Top 5** |
| 3 | **SmartMoney-13F** | Finance / agy8132 | 4 | 4 | 3 | 4 | 4 | 4 | **23** | Middle |
| 4 | **GovContractPulse** | Policy / agy0924 | 4 | 3 | 3 | 4 | 4 | 4 | **22** | Low |
| 5 | **MetroEquity311** | Policy / agy0924 | 5 | 5 | 5 | 5 | 5 | 5 | **30** | **Top 5** |
| 6 | **FinShield** | Policy / agy0924 | 5 | 5 | 4 | 5 | 4 | 5 | **28** | Near Top |
| 7 | **SupplyShield** | Operations / agy8132b | 5 | 5 | 4 | 5 | 5 | 4 | **28** | Near Top |
| 8 | **CleanPlate Ops** | Operations / agy8132b | 5 | 5 | 4 | 5 | 5 | 5 | **29** | **Top 5** |
| 9 | **ShelfPulse** | Operations / agy8132b | 5 | 5 | 4 | 5 | 5 | 5 | **29** | **Top 5** |
| 10 | **SkillPulse** | Labor / agy0924b | 4 | 4 | 3 | 4 | 4 | 3 | **22** | Low |
| 11 | **MetroAfford** | Real Estate / agy0924b | 5 | 5 | 5 | 5 | 5 | 5 | **30** | **Top 5** |
| 12 | **CarbonScope** | Energy / agy0924b | 5 | 3 | 4 | 5 | 5 | 4 | **26** | Middle |

---

## 2. Independent Spot-Check Audit of Other Agents' Claims

To verify the empirical integrity of Round 1 proposals, independent reachability scripts were executed in `scratch/agy8132b/` across candidate endpoints from `agy8132`, `agy0924`, and `agy0924b`. The audit surfaced two critical technical landmines that directly affect project feasibility:

### Spot-Check Results Summary

1. **Treasury.gov Daily Yield Curve Rates (agy8132 — MacroYield)**
   - **Endpoint:** `GET https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?...`
   - **Result:** **PASSED (HTTP 200 OK, 0.30s latency)**.
   - **Finding:** Returned clean, unthrottled CSV stream with 13 official tenors (1M to 30Y) through late 2026. Zero bot detection, zero headers required. Exceptionally stable.

2. **CBOE VIX Historical Data (agy8132 — MacroYield)**
   - **Endpoint:** `GET https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv`
   - **Result:** **PASSED (HTTP 200 OK, 0.18s latency)**.
   - **Finding:** Clean CDN-hosted CSV with over 9,300 trading days from 1990 to 2026. Instant and reliable.

3. **USASpending.gov Award Search API (agy0924 — GovContractPulse)**
   - **Endpoint:** `POST https://api.usaspending.gov/api/v2/search/spending_by_award/`
   - **Initial Result:** **FAILED (HTTP Error 422: Unprocessable Entity)**.
   - **Audit Discovery:** The USASpending API enforces an undocumented, rigid JSON payload schema. If the payload provides `time_period` and `fields` without explicitly including the `award_type_codes` array (e.g., `["A", "B", "C", "D"]`), the server rejects the request with HTTP 422. Once `award_type_codes` was supplied, it returned HTTP 200 OK. This represents a significant footgun for non-engineer students debugging API payloads under time constraints.

4. **Analyze Boston 311 Service Requests (agy0924 — MetroEquity311)**
   - **Endpoint:** `GET https://data.boston.gov/api/3/action/datastore_search?resource_id=254adca6-64ab-4c5c-9fc0-a6da622be185&limit=1`
   - **Result:** **PASSED (HTTP 200 OK, 0.14s latency)**.
   - **Finding:** Rapid CKAN response returning structured service request fields (`case_id`, `service_name`, `neighborhood`, `open_date`, `case_status`). Outstanding reliability.

5. **FDIC BankFind Suite API (agy0924 — FinShield)**
   - **Endpoint:** `GET https://api.fdic.gov/banks/institutions?limit=1&fields=NAME,CITY,STNAME,ASSET,DEP`
   - **Result:** **PASSED (HTTP 200 OK, 0.51s latency)**.
   - **Finding:** Clean REST JSON output returning 27,835 chartered commercial bank balance sheet profiles.

6. **Zillow Research Open Data ZORI (agy0924b — MetroAfford)**
   - **Endpoint:** `GET https://files.zillowstatic.com/research/public_csvs/zori/Metro_zori_uc_sfrcondomfr_sm_sa_month.csv`
   - **Result:** **PASSED (HTTP 200 OK, 0.48s latency)**.
   - **Finding:** Direct AWS S3/CloudFront stream returning monthly rent indices for 300+ US metros through September 2026.

7. **City of Boston BERDO Disclosures (agy0924b — CarbonScope)**
   - **Endpoint:** `GET https://data.boston.gov/dataset/66f4f767-cd1f-4857-9ed5-f9feb60042e5/resource/43e4abc9-1fae-40d9-a02e-ff950bd0e732/download/berdo_reporting_2021.csv`
   - **Initial Result:** **FAILED (HTTP Error 403: Forbidden)** when requested via Python `urllib.request`.
   - **Audit Discovery:** The download URL issues an HTTP 302 redirect to a time-limited AWS S3 presigned URL. When standard Python HTTP clients follow the redirect, forwarding default headers triggers an S3 security error (`HTTP 403 Forbidden`). While raw `curl -L` succeeds, writing a resilient Python fetcher requires stripping forwarded headers or querying the CKAN Datastore API instead. If students encounter this during development, they risk losing days troubleshooting network headers.

---

## 3. Individual Critiques of All 12 Proposals

### 1. InsiderAlpha (Finance — agy8132)
- **Strongest Point:** Solid academic grounding; open-market C-suite cluster purchases provide an intuitive, high-conviction investment signal that resonates with finance-oriented students.
- **Biggest Problem:** Ingesting and parsing disparate SEC Form 4 XML documents across non-derivative tables with differing XML namespaces and messy footnotes is technically treacherous for business analytics students.
- **How to Fix Scope:** Drop arbitrary ticker search; hardcode a curated watchlist of 30 large-cap S&P 100 stocks and restrict extraction strictly to Table I Transaction Code `P` (open-market purchases) exceeding $100,000, ignoring complex option exercises.

### 2. MacroYield (Finance — agy8132)
- **Strongest Point:** Flawless data reliability; Treasury.gov and CBOE VIX CSVs download cleanly with zero rate-limit worries, while the 4-way regime classification (Bull/Bear Steepeners/Flatteners) provides institutional-grade analytical depth.
- **Biggest Problem:** Yield curve dynamics can feel abstract if not tied directly to tangible business outcomes, and 3D surface plotting can consume excessive UI development time.
- **How to Fix Scope:** Omit parametric Nelson-Siegel modeling; focus on 2D curve snapshots (Current vs. 1 Month vs. 1 Year) and link regimes directly to historical performance of five core sector ETFs (Financials, Utilities, Tech, Consumer Discretionary, Bonds).

### 3. SmartMoney-13F (Finance — agy8132)
- **Strongest Point:** High audience intrigue; tracking consensus holdings across legendary "super-investors" (e.g., Warren Buffett vs. Michael Burry) is immediately captivating.
- **Biggest Problem:** SEC Form 13F-HR tables report holdings by 9-digit CUSIP numbers rather than stock ticker symbols. Translating CUSIPs to tickers without a paid institutional database (e.g., Bloomberg or WRDS) requires fragile scraping or incomplete mapping tables.
- **How to Fix Scope:** Limit the universe to 10 prominent equity hedge funds and pre-build an offline CUSIP-to-Ticker dictionary for their top 50 holdings, completely eliminating runtime ticker resolution failures.

### 4. GovContractPulse (Policy — agy0924)
- **Strongest Point:** Exposing the "September Spending Surge" (federal agencies dumping budget before fiscal year-end) and calculating HHI vendor concentration metrics offers great policy and analytical substance.
- **Biggest Problem:** USASpending.gov's API is notoriously finicky (as proven by our HTTP 422 spot-check failure) and returns massive, unwieldy datasets that risk overwhelming SQLite and pandas.
- **How to Fix Scope:** Pre-filter to two specific agencies (e.g., Department of Defense and Department of Veterans Affairs) for a single fiscal year and target three specific NAICS codes, avoiding open-ended queries.

### 5. MetroEquity311 (Policy — agy0924)
- **Strongest Point:** Exceptional local relevance and human impact; cross-referencing Boston 311 response lags with census income indicators exposes stark municipal service delivery disparities (the "Winter Heating Gap").
- **Biggest Problem:** 311 ticket duration can be distorted by administrative closure practices (e.g., closing tickets when inspected rather than when physically repaired).
- **How to Fix Scope:** Filter specifically to completed tickets with explicit `closure_reason` tags in three high-stakes categories (Residential Heating/Code Violations, Sanitation, Potholes), using median hours and IQR filtering to eliminate ticket abandonment outliers.

### 6. FinShield (Policy — agy0924)
- **Strongest Point:** Normalizing raw CFPB complaints by FDIC commercial bank deposits creates a mathematically sound, non-obvious metric that actually flags institutional compliance breakdowns before regulatory fines occur.
- **Biggest Problem:** Fuzzy entity matching between informal CFPB corporate strings ("JPMORGAN CHASE & CO.") and formal FDIC bank charters ("JPMorgan Chase Bank, N.A.") is error-prone.
- **How to Fix Scope:** Pre-build a deterministic mapping dictionary for the top 20 U.S. commercial banks; limit product categories to Checking Accounts, Credit Cards, and Mortgages for 2023–2024.

### 7. SupplyShield (Operations/Retail — agy8132b)
- **Strongest Point:** Combines live REST API queries with real-time web scraping (`BeautifulSoup`), solving a genuine grocery procurement problem (supplier recall liability) with multi-state risk mapping.
- **Biggest Problem:** Parsing free-text `distribution_pattern` strings to extract 2-letter state codes requires intricate regex that can fail on unusual geographical wording.
- **How to Fix Scope:** Restrict the vendor universe to 30 major packaged food and produce suppliers, using a tested regex state parser backed by a comprehensive `pytest` test fixture.

### 8. CleanPlate Ops (Operations/Retail — agy8132b)
- **Strongest Point:** Highly relatable, engaging visual analytics; analyzing municipal restaurant health inspections to identify recurring critical kitchen hazards (temperature abuse, vermin) across popular franchise chains.
- **Biggest Problem:** Municipal violation strings are heavily concatenated and messy, requiring significant string tokenization to isolate specific code infractions.
- **How to Fix Scope:** Scope strictly to the City of Chicago (using its verified, unthrottled SODA endpoint) across five major national chains (Subway, Chipotle, McDonald's, Dunkin', Starbucks) over the trailing 24 months.

### 9. ShelfPulse (Operations/Retail — agy8132b)
- **Strongest Point:** Outstanding operations management focus; directly models the post-pandemic retail "bullwhip effect" using SEC EDGAR XBRL facts and includes an interactive clearance markdown simulator.
- **Biggest Problem:** Harmonizing mismatched corporate fiscal year calendars (e.g., Walmart's fiscal year ends January 31, while Target's ends early February and Costco's ends August 31) can trip up pandas time-series joins.
- **How to Fix Scope:** Normalize reporting on trailing calendar quarters (Q1, Q2, Q3, Q4) for a fixed cohort of five retailers (WMT, TGT, COST, KR, HD) over the past 8 quarters.

### 10. SkillPulse (Labor/Real Estate/Energy — agy0924b)
- **Strongest Point:** Immediate personal appeal to MSBA students; calculating salary premiums for technical skills (Python, SQL, LangChain) is exciting and relevant.
- **Biggest Problem:** Severe data quality and selection bias; fewer than 20% of job postings report explicit salary numbers, and Arbeitnow listings are heavily European/remote-biased, rendering "regression salary premiums" statistically dubious.
- **How to Fix Scope:** Abandon econometric salary premium regression claims; reframe as a "Skill Demand & Keyword Density Tracker" across live postings, reporting frequency percentages and co-occurrence matrices.

### 11. MetroAfford (Labor/Real Estate/Energy — agy0924b)
- **Strongest Point:** Perfect synthesis of macroeconomic data (FRED mortgage rates) and spatial housing figures (Zillow ZORI rents and ZHVI home values); the "Mortgage Rate Shock Simulator" is an unbeatable presentation demo.
- **Biggest Problem:** Zillow CSV files are wide format with over 100 date columns, requiring memory-intensive `pd.melt()` operations that can confuse students if not carefully structured.
- **How to Fix Scope:** Limit analysis to the top 30 U.S. metropolitan statistical areas (MSAs); drop the parcel-level micro-tax stretch goal and stick strictly to the 5-factor rent-vs-buy model.

### 12. CarbonScope (Labor/Real Estate/Energy — agy0924b)
- **Strongest Point:** Direct local relevance to Boston and high financial stakes; calculating statutory BERDO 2.0 emissions penalties ($234/ton CO2e) for famous local commercial buildings is impressive.
- **Biggest Problem:** Severe data fetch vulnerability (the direct BERDO CSV link returns HTTP 403 Forbidden due to S3 redirection), and long-term penalty forecasting through 2050 is highly speculative.
- **How to Fix Scope:** Replace the brittle CSV download link with direct CKAN API queries; bound forecasts strictly to the 2025 and 2030 statutory deadlines.

---

## 4. Top 5 Overall Ranking

1. **MetroAfford (Rank 1 — 30/30):** Outstanding data reliability from Zillow and FRED, deeply intuitive business logic (rent-vs-buy breakeven), and an interactive mortgage shock slider that produces the single best live demo moment in the entire cohort.
2. **MetroEquity311 (Rank 2 — 30/30):** Flawless keyless CKAN API access, rigorous yet fully explainable datetime math, and a compelling local Boston policy narrative (the "Winter Heating Gap") that connects directly with faculty and students.
3. **MacroYield (Rank 3 — 29/30):** The most technically bulletproof financial proposal, combining zero-auth Treasury and CBOE feeds with an institutional-grade 4-way regime classification model that avoids any messy scraping or API bot-gates.
4. **CleanPlate Ops (Rank 4 — 29/30):** Highly practical operations management analytics with an immediate visual hook, allowing the audience to inspect health inspection failure rates and unannounced audit risks across household restaurant brands.
5. **ShelfPulse (Rank 5 — 29/30):** Uniquely bridges corporate accounting and supply chain operations, extracting clean SEC EDGAR XBRL facts to model the retail bullwhip effect and simulate the working capital impact of clearance markdowns.

---

## 5. Merged Proposal: FoodSafetyOps — End-to-End Retail & Restaurant Food Safety Compliance Platform

Combining the strongest elements of **CleanPlate Ops** (store-level municipal health inspection auditing) and **SupplyShield** (upstream federal supply chain recall intelligence), **FoodSafetyOps** bridges the gap between supplier contamination outbreaks and frontline store sanitation.

### 1. Name & Pitch
- **Name:** FoodSafetyOps
- **One-Sentence Pitch:** An enterprise food safety and quality assurance platform that synchronizes openFDA supply chain recall notices with municipal restaurant health inspection records to detect systemic contamination exposure, isolate store-level hygiene breakdowns, and automate store remediation workflows.

### 2. Problem & Decision-Maker
- **The Problem:** In grocery retail and multi-unit restaurant operations (e.g., Chipotle, Panera, Trader Joe's), food safety failures occur at two distinct levels: (1) **Upstream Sourcing Contamination** (wholesalers shipping produce tainted with *Listeria* or *Salmonella*), and (2) **Downstream Kitchen Execution** (individual franchisee units failing temperature control or cross-contamination protocols). Currently, procurement managers and field operations auditors operate in separate silos: procurement tracks federal recall alerts via email bulletins, while district managers receive delayed municipal inspection notices. When an outbreak occurs, executives cannot easily determine whether a store failure was caused by internal kitchen negligence or a tainted upstream supplier batch.
- **Primary Decision-Maker / User:**
  - **Director of Quality Assurance & Brand Standards** at national restaurant chains and retail grocers.
  - **VP of Franchise Operations** overseeing regional franchisee store compliance.
  - **Food Safety Compliance Auditor** responsible for dispatching emergency store audit teams.

### 3. Data Sources & Live Reachability Verification
Both data sources were tested live on 2026-11-10 and verified 100% keyless, unthrottled, and legal:
1. **openFDA Food Enforcement REST API**
   - **Endpoint:** `GET https://api.fda.gov/food/enforcement.json`
   - **Verified:** HTTP 200 OK (0.22s latency); returns structured JSON containing `recalling_firm`, `classification` (Class I, II, III), `distribution_pattern`, `reason_for_recall`, and `status`.
   - **Cost & Terms:** 100% free U.S. Federal Government open data; 240 req/min without key.
2. **City of Chicago Food Inspections SODA REST API**
   - **Endpoint:** `GET https://data.cityofchicago.org/resource/4ijn-s7e5.json`
   - **Verified:** HTTP 200 OK (0.19s latency); returns `dba_name`, `license_`, `facility_type`, `risk`, `results` (Pass/Fail), `violations`, `latitude`, `longitude`.
   - **Cost & Terms:** 100% free municipal open data via Socrata SODA; keyless up to 1,000 records per query.

### 4. Technical Pipeline (5 Steps)
1. **Fetch:** An OOP `DataSyncManager` dispatches asynchronous GET requests to openFDA (pulling active Class I & II recalls) and Chicago SODA API (pulling store inspections for target retail/restaurant chains over trailing 18 months).
2. **Clean & Cross-Reference:** `pandas` standardizes chain brand names, parses individual violation codes from concatenated comments, extracts state distribution codes from recall text, and tags food categories (Produce, Poultry, Dairy, Prepared Goods).
3. **Store:** Persists records into normalized `SQLite` (`foodsafety_ops.db`) tables:
   - `chains` (`chain_id`, `brand_name`, `total_units`)
   - `stores` (`store_id`, `chain_id`, `address`, `zip_code`, `lat`, `lon`, `risk_tier`)
   - `inspections` (`inspection_id`, `store_id`, `date`, `result`, `critical_violation_count`)
   - `supplier_recalls` (`recall_id`, `recalling_firm`, `category`, `classification`, `initiation_date`, `distribution_states`)
4. **Analyze:** SQL queries and `pandas` calculate:
   - **Store Operational Compliance Index (SOCI):** First-time inspection pass rate, critical violation density, and repeat offender penalties.
   - **Recall Exposure Flag:** Flags stores operating in states currently subject to active Class I recalls matching their core product categories.
   - **Root-Cause Attribution:** Distinguishes between internal handling infractions (e.g., Code 38 handwashing, Code 32 sanitation) vs. product contamination risks (Code 3 cold-holding, Code 1 food source).
5. **Display:** CLI built with `argparse` (`foodsafety audit --chain "Chipotle"`, `foodsafety alerts --active`) and an interactive `Streamlit` dashboard featuring store pin maps color-coded by risk, recall correlation alerts, and automated remediation action plans.

### 5. Course-Topic Map
- **Python Package & CLI (`argparse`):** Structured package `foodsafetyops/` with commands: `sync`, `audit`, `recalls`, and `dashboard`.
- **OOP Classes & MVC Split:**
  - *Model:* `FoodFacility`, `InspectionEvent`, `RecallAlert`, `ComplianceScore`.
  - *Controller:* `IngestionPipeline`, `RiskScoringEngine`.
  - *View:* `TerminalReportView` and `StreamlitApp`.
- **Web API Integration:** Keyless consumption of two distinct REST APIs (openFDA + Socrata SODA) with robust error handling and pagination loops.
- **`pandas` / `NumPy`:** String tokenization, regex extraction, datetime conversions, multi-table joins, and GroupBy aggregations.
- **`SQLite` Relational Database:** Foreign keys linking chains, stores, inspections, and violation items; indexed SQL queries.
- **`pytest` Suite:** Unit tests verifying violation string tokenization, recall state extraction, and score weighting math.
- **Streamlit & GenAI Extension:** Interactive geospatial map showing store risk pins alongside active recall alerts; GenAI prompt converting technical health violation codes into a 3-bullet kitchen remediation checklist.

### 6. The Demo Moment
During the 5-minute presentation, the presenter searches a prominent national food chain in the Streamlit app. The screen displays an interactive Chicago map with 30 store locations. Three stores are highlighted in red for failing inspections due to critical refrigeration temperatures. 

At the same time, an alert banner flashes at the top of the dashboard: *"Active Class I FDA Recall: Fresh Express Romaine Lettuce (E. coli O157:H7) distributed to IL"*. The app cross-references the recall with store inspection logs, immediately identifying two stores that recently cited improper produce washing. The presenter clicks **"Generate Kitchen Action Directive"**: an integrated GenAI prompt drafts a targeted emergency action memo instructing store managers to immediately discard affected lettuce lots and recalibrate walk-in coolers, demonstrating end-to-end operational decision-making in under 60 seconds.

### 7. Scope for 2–3 Students in 4–5 Weeks
- **MVP:** Ingest openFDA recalls and Chicago food inspections for 5 major restaurant chains; compute store pass rates and critical violation counts in SQLite; basic CLI and Streamlit table.
- **Stretch Goal:** Interactive geospatial mapping in Streamlit, cross-referencing active recall categories with store inventory types, and GenAI remediation memo synthesis.

### 8. Project Risks & Mitigation
- **Data Access:** Zero risk. Both openFDA and Chicago SODA endpoints are 100% free, keyless, and verified live with fast response times.
- **Legal:** Official open government public domain data.
- **Scope Calibration:** Clean, realistic, and highly educational; requires real data engineering without getting bogged down in paid APIs or fragile web scraping.
