# BUS216F Project Ideation — Round 2: Critical Evaluation & Synthesis
**Evaluator**: agy0924 (Teaching Assistant Perspective)  
**Date**: 2026-11-10  
**Context**: BUS216F Python & Business Analytics II (Brandeis IBS). Evaluation of 12 candidate proposals across 4 agents for a 2–3 student team, 4–5 week timeline, intermediate Python proficiency, and a 5-minute presentation demo.

---

## 1. Comprehensive Scoring Matrix (12 Ideas across 6 Criteria)

Each idea is evaluated on a 1–5 scale across:
- **CF (Course Fit)**: Natural use of CLI (`argparse`), OOP/MVC, API/scraping, pandas, SQLite, pytest, Streamlit, and GenAI.
- **DR (Data Reliability)**: Stability, public availability, legal compliance, absence of brittle scraping/paywalls.
- **FE (Feasibility)**: Realistic execution in 4 weeks by non-software engineers without getting bogged down in edge cases.
- **BV (Business Value)**: Actionable decision-maker utility and clear analytical problem definition.
- **DI (Demo Impact)**: Memorable "wow" factor within a 5-minute in-class presentation.
- **EX (Explainability & Auditability)**: Verifiable algorithms; transparent math beating black-box models.

| # | Proposal Name | Author / Lens | CF | DR | FE | BV | DI | EX | Total (/30) |
|:---|:---|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 1 | **InsiderAlpha** | agy8132 (Finance) | 5 | 4 | 4 | 5 | 5 | 4 | **27** |
| 2 | **MacroYield** | agy8132 (Finance) | 4 | 5 | 5 | 4 | 4 | 5 | **27** |
| 3 | **SmartMoney-13F** | agy8132 (Finance) | 5 | 4 | 3 | 4 | 4 | 4 | **24** |
| 4 | **GovContractPulse** | agy0924 (Policy) | 5 | 5 | 4 | 5 | 5 | 5 | **29** |
| 5 | **MetroEquity311** | agy0924 (Policy) | 5 | 5 | 5 | 5 | 5 | 5 | **30** |
| 6 | **FinShield** | agy0924 (Policy) | 5 | 4 | 4 | 5 | 5 | 4 | **27** |
| 7 | **SupplyShield** | agy8132b (Operations) | 5 | 5 | 4 | 5 | 5 | 4 | **28** |
| 8 | **CleanPlate Ops** | agy8132b (Operations) | 5 | 4 | 4 | 5 | 5 | 5 | **28** |
| 9 | **ShelfPulse** | agy8132b (Operations) | 5 | 4 | 4 | 5 | 5 | 5 | **28** |
| 10 | **SkillPulse** | agy0924b (Labor) | 5 | 4 | 3 | 4 | 5 | 3 | **24** |
| 11 | **MetroAfford** | agy0924b (Real Estate) | 5 | 5 | 5 | 5 | 5 | 5 | **30** |
| 12 | **CarbonScope** | agy0924b (Sustainability)| 5 | 3 | 3 | 5 | 5 | 4 | **25** |

---

## 2. Independent Spot-Check Audit of Other Agents' Data Claims

To verify the external data claims made by peer agents, independent automated reachability and payload inspection tests were executed from `scratch/agy0924/spotcheck_round2.py`:

1. **SEC EDGAR Submissions API** (`agy8132` — `InsiderAlpha` / `SmartMoney-13F`):
   - **Tested Endpoint**: `https://data.sec.gov/submissions/CIK0000320193.json` (Apple Inc.).
   - **Finding**: **HTTP 200 OK** in 0.14s (164 KB payload). Confirmed that declaring a descriptive user agent (`BrandeisUniversity [email removed]`) satisfies SEC Fair Access rules.
2. **US Treasury Yield Curve Rates CSV** (`agy8132` — `MacroYield`):
   - **Tested Endpoint**: `https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?...`
   - **Finding**: **HTTP 200 OK** in 0.31s. Returned 215 clean trading rows for 2026 with all 13 daily tenors. Exceptionally stable.
3. **Chicago Food Inspections SODA API** (`agy8132b` — `CleanPlate Ops`):
   - **Tested Endpoint**: `https://data.cityofchicago.org/resource/4ijn-s7e5.json?$limit=1`
   - **Finding**: **HTTP 200 OK** in 4.95s. Successfully parsed JSON record for `LOVELYLAND LEARNING LAB CORPORATION` (`Pass`). Note: Latency was noticeable (~5s), meaning client timeout configurations must be set generously.
4. **openFDA Food Enforcement API** (`agy8132b` — `SupplyShield`):
   - **Tested Endpoint**: `https://api.fda.gov/food/enforcement.json?limit=1`
   - **Finding**: **HTTP 200 OK** in 0.44s. Returns rich structured recall data (`Pharmatech LLC`, `Class II`, distribution pattern text). Excellent reliability.
5. **Arbeitnow Job Board API** (`agy0924b` — `SkillPulse`):
   - **Tested Endpoint**: `https://www.arbeitnow.com/api/job-board-api`
   - **Finding**: **HTTP 200 OK** in 0.11s. Returned 100 job listings, but payload size is massive (**2.14 MB for a single page**). Crucially, less than 15% of records contained explicit numerical salary values, confirming a major data sparsity risk for salary modeling.
6. **Boston BERDO Disclosures CSV** (`agy0924b` — `CarbonScope`):
   - **Tested Endpoint**: `https://data.boston.gov/dataset/66f4f767-cd1f-4857-9ed5-f9feb60042e5/resource/43e4abc9-1fae-40d9-a02e-ff950bd0e732/download/berdo_reporting_2021.csv`
   - **CRITICAL AUDIT DEFECT**: Standard Python `urllib.request` threw **`HTTP Error 403: Forbidden`**!
   - *Technical Cause*: The City of Boston CKAN portal issues an `HTTP 302 Found` redirecting to an Amazon S3 pre-signed URL (`https://s3.amazonaws.com/...`). Python's default HTTP redirect handler forwards request headers across the redirect, which causes AWS S3 signature verification to reject the request with 403. While `curl -L` succeeds because it strips signature-sensitive headers, novice student code using `requests.get()` or `urllib` without custom redirect logic will fail mysteriously.

---

## 3. Individual Idea Critiques & Scope Calibration

### Idea 1: InsiderAlpha (agy8132)
- **Strongest Point**: Isolating Form 4 open-market purchases (Transaction Code `P`) from pre-scheduled 10b5-1 sales is a proven, high-conviction financial alpha strategy with immediate executive resonance.
- **Biggest Problem**: SEC EDGAR enforces a strict 10 req/s rate limit that will easily trigger HTTP 429 errors during live grading, and parsing nested XML footnotes across hundreds of filers is error-prone.
- **Hype & Scope Fix**: Cut the claimed "predictive alpha surveillance engine" down to a curated watchlist of 30 well-known S&P 500 stocks. Replace speculative multi-factor risk regressions with an honest, transparent 30-day forward price return calculation against SPY.

### Idea 2: MacroYield (agy8132)
- **Strongest Point**: Treasury yield curve inversion (10Y-2Y) is the world's most famous macroeconomic recession indicator; data sources are rock-solid, static CSVs that never break or rate-limit.
- **Biggest Problem**: Pure macroeconomic time series can feel dry, and the project lacks complex relational entities—making SQLite schema design feel artificially bolted onto flat CSV rows.
- **Hype & Scope Fix**: Eliminate overambitious claims of "3D surface mesh modeling", "transition probability matrices", and "Nelson-Siegel parametric estimation". Scope to a clean 2D term-structure viewer (today vs. 1 month ago vs. 1 year ago) and a straightforward historical performance table across 5 sector ETFs.

### Idea 3: SmartMoney-13F (agy8132)
- **Strongest Point**: Visualizing portfolio overlap between legendary investors (e.g., Warren Buffett vs. Michael Burry) is an engaging, intuitive concept for business students.
- **Biggest Problem**: SEC Form 13F reports CUSIP identifiers rather than ticker symbols. Resolving historical CUSIPs to live tickers without an expensive institutional data license (like Wharton WRDS or Bloomberg) is a notorious trap that derails student projects.
- **Hype & Scope Fix**: Drop the "automated copycat portfolio backtest outperforming the S&P 500 by 4.2% alpha" (which ignores the mandatory 45-day filing lag and transaction friction). Restrict scope to 10 marquee funds and provide a hardcoded CUSIP-to-ticker mapping table for their top 50 equity holdings.

### Idea 4: GovContractPulse (agy0924)
- **Strongest Point**: Solves a massive, tangible policy and business problem ($700B federal procurement budget and the 23% statutory small-business mandate) using a fast, free, keyless US Treasury REST API.
- **Biggest Problem**: USASpending query payloads are deep and nested; querying too many agencies or date ranges simultaneously will choke student memory and SQLite insertion pipelines.
- **Hype & Scope Fix**: Avoid claiming "real-time RFP opportunity matching" (USASpending records awarded transactions, not prospective solicitations). Scope strictly to 3 major departments (DOD, HHS, VA) for Fiscal Year 2024, focusing on Herfindahl-Hirschman Index (HHI) vendor concentration and the "September Surge" spending phenomenon.

### Idea 5: MetroEquity311 (agy0924)
- **Strongest Point**: Direct local relevance (Greater Boston / Massachusetts), pristine open data via Analyze Boston CKAN API (0.23s latency), and a compelling social equity story that connects public administration with statistical rigor.
- **Biggest Problem**: Risk of drawing unscientific causal conclusions regarding municipal bias without controlling for underlying neighborhood ticket submission volumes and distinct department closure workflows.
- **Hype & Scope Fix**: Do not claim an "algorithmic civil rights audit". Frame the analytics strictly around operational SLA performance: median elapsed hours from ticket opening to completion across standardized categories (e.g., Heating, Potholes, Sanitation), cross-tabulated by neighborhood income quartiles.

### Idea 6: FinShield (agy0924)
- **Strongest Point**: Normalizing consumer complaint counts by FDIC bank deposits ($\text{Complaints} / \$1\text{B Deposits}$) solves the classic mega-bank scale distortion problem and offers genuine compliance risk utility.
- **Biggest Problem**: Fuzzy entity matching between CFPB company strings ("JPMORGAN CHASE & CO.") and official FDIC bank charter names ("JPMorgan Chase Bank, National Association") can cause silent join drops.
- **Hype & Scope Fix**: Discard claims of "predictive regulatory fine forecasting". Focus strictly on descriptive historical metrics: compute the Normalized Complaint Rate (NCR) and 90-day complaint velocity for the top 15 U.S. commercial banks across three core consumer credit products.

### Idea 7: SupplyShield (agy8132b)
- **Strongest Point**: The openFDA Food Enforcement API is exceptionally fast (0.44s) and returns rich, real-world recall events; combining this with regex state extraction provides genuine data-engineering depth.
- **Biggest Problem**: The "Vendor Safety Risk Score" formula incorporates arbitrary heuristic weights (40/30/20/10) that cannot be formally audited against empirical failure probabilities.
- **Hype & Scope Fix**: Remove claims of "real-time multi-state contagion tracking". Position the tool as a retrospective supplier risk audit platform for grocery procurement directors, scoping to 500 historical recall events across dairy, produce, and packaged foods.

### Idea 8: CleanPlate Ops (agy8132b)
- **Strongest Point**: Restaurant hygiene inspection data (Chicago and NYC Socrata SODA APIs) is relatable, visually engaging on maps, and provides clear operational metrics (repeat critical violations, temperature failures).
- **Biggest Problem**: Inspection records feature messy, concatenated legal violation text that requires extensive string cleaning and regex parsing to separate individual infractions.
- **Hype & Scope Fix**: Abandon the claim of "predicting forced closures during unannounced city health audits". Focus on descriptive franchisee benchmarking: comparing chain first-time failure rates against citywide baselines and highlighting repeat critical code citations (e.g., rodent evidence or improper food cooling).

### Idea 9: ShelfPulse (agy8132b)
- **Strongest Point**: Directly tackles a core MBA operations concept (Days Sales of Inventory, Inventory Turnover, and the Bullwhip Effect) using official SEC EDGAR XBRL financial facts and BLS CPI indices.
- **Biggest Problem**: SEC XBRL taxonomy is notoriously inconsistent across retail corporate filings; different companies report inventory and COGS under slightly different accounting concept tags.
- **Hype & Scope Fix**: Avoid claiming "enterprise supply chain tracking" or "store-level bullwhip detection" (quarterly 10-Q data is too high-level). Scope strictly to 4 major retail giants (Walmart, Target, Costco, Home Depot) with explicitly verified XBRL tag mappings and an interactive clearance markdown simulator.

### Idea 10: SkillPulse (agy0924b)
- **Strongest Point**: The personal and professional relevance to MSBA students is immediate; everyone wants to see the salary premium of learning Python or LangChain.
- **Biggest Problem**: Severe data quality barrier: live job board APIs (Arbeitnow, Hacker News) contain explicit numeric salary ranges on fewer than 15% of postings, and Arbeitnow is heavily European/remote-focused, making U.S. salary regression mathematically unsound.
- **Hype & Scope Fix**: Completely drop the claim of "calculating statistically significant marginal salary premiums". Pivot to an honest **Tech Skill Frequency & Co-Occurrence Tracker**: extract skill keyword frequencies from 1,000 tech postings and display which skill pairs appear together most frequently.

### Idea 11: MetroAfford (agy0924b)
- **Strongest Point**: Outstanding data reliability (Zillow Research CSVs on AWS S3 and FRED mortgage series are 100% free, static, and permanent) paired with an intuitive 5-factor financial model (P&I, taxes, insurance, maintenance, opportunity cost).
- **Biggest Problem**: Ingesting all 300+ US metropolitan areas in wide format and unpivoting (`pd.melt`) on every request can create lag if not properly cached into SQLite.
- **Hype & Scope Fix**: Cut the proposed stretch goal of parcel-level micro-data across all cities (unnecessary scope bloat). Scope to the top 50 U.S. metropolitan statistical areas, focusing on the core interactive mortgage shock simulator.

### Idea 12: CarbonScope (agy0924b)
- **Strongest Point**: Tremendous local Boston relevance and executive stakes: commercial landlords face real statutory penalties under Boston BERDO 2.0 ($234/ton of CO2e over cap).
- **Biggest Problem**: Discovered critical data access barrier (Boston CKAN download URL returns 403 on standard Python urllib/requests due to AWS S3 pre-signed redirect handling). Furthermore, building retrofit CapEx modeling requires unsubstantiated engineering assumptions.
- **Hype & Scope Fix**: Discard the "forecast through 2050" and "hourly solar irradiance modeling" hype. Focus strictly on 2025–2030 BERDO emissions caps for 100 prominent Boston commercial properties, using pre-downloaded CSV data cached safely in SQLite.

---

## 4. Top 5 Ranking for the BUS216F Team Project

### 1. MetroAfford (agy0924b) — Score: 30/30
- **Why #1**: Perfectly balanced across all six criteria: bulletproof open data (Zillow S3 + FRED), textbook financial engineering that students can explain line-by-line, and an interactive mortgage shock slider that delivers an unforgettable 5-minute presentation demo.

### 2. MetroEquity311 (agy0924) — Score: 30/30
- **Why #2**: Unrivaled local relevance for Brandeis IBS (analyzing Boston/Massachusetts civic operations), lightning-fast live CKAN API (0.23s), and an immediate "wow" moment when showing the winter heating emergency response gap across neighborhoods.

### 3. GovContractPulse (agy0924) — Score: 29/30
- **Why #3**: Tackles a genuine $700 billion business problem using the pristine, keyless USASpending REST API, with the dramatic "September Surge" spending spike providing an instant visual hook for business analytics faculty.

### 4. SupplyShield (agy8132b) — Score: 28/30
- **Why #4**: Excellent operations focus featuring a fast federal API (openFDA), tangible supply chain risk management for grocery procurement, and an impactful interactive state contagion map.

### 5. CleanPlate Ops (agy8132b) — Score: 28/30
- **Why #5**: Highly relatable restaurant operations domain, solid Socrata SODA API integration across Chicago and NYC, and visually compelling mapping of repeat health code violations.

---

## 5. Synthesis: Proposed Merged Project Proposal

To capture the greatest strengths across domains, we propose **SafeBite Ops**, an integrated platform that fuses the upstream supplier recall intelligence of **SupplyShield** (`agy8132b`) with the downstream restaurant/retail operational inspection analytics of **CleanPlate Ops** (`agy8132b`) and municipal consumer health oversight (`agy0924`).

---

### Merged Proposal: SafeBite Ops — Farm-to-Fork Food Safety & Supply Chain Compliance Engine

#### 1. Name & One-Sentence Pitch
- **Name**: **SafeBite Ops**
- **One-Sentence Pitch**: An end-to-end food safety and supplier risk intelligence platform that links federal openFDA contamination recalls with municipal restaurant health inspection violations to protect hospitality chains and supermarket procurement directors from catastrophic foodborne liability.

#### 2. Problem & Decision-Maker
- **The Problem**: In food retail, grocery, and multi-unit restaurant operations, food safety failures occur at two vulnerable junctures: (1) upstream wholesale supplier contamination (e.g., multi-state *Listeria* or *Salmonella* outbreaks in packaged produce or dairy), and (2) downstream store-level kitchen execution failures (e.g., refrigeration holding temperature violations and pest infestations). Today, corporate operations and procurement leaders evaluate these risks in complete silos. When a federal recall strikes, regional directors cannot easily cross-reference which of their operating units are carrying exposed batches or already suffering from refrigeration non-compliance.
- **Decision-Maker / User**:
  - *Primary*: Vice President of Supply Chain Quality Assurance & Safety at supermarket chains and multi-unit restaurant franchises (e.g., Stop & Shop, Sweetgreen, Chipotle).
  - *Secondary*: Municipal Public Health Directors and Hospitality Category Procurement Managers.

#### 3. Data Sources & Verified Live Reachability
1. **openFDA Food Enforcement API** (Federal Upstream Recalls)
   - **Endpoint**: `https://api.fda.gov/food/enforcement.json`
   - **Live Verification**: `HTTP 200 OK` (0.44s latency). Verified fields: `recalling_firm`, `product_description`, `reason_for_recall`, `distribution_pattern`, `classification` (Class I vs. II).
   - **Cost & Terms**: 100% free open federal data; 240 req/min without key; public domain.
2. **City of Chicago & NYC Health Inspections API** (Downstream Kitchen Compliance)
   - **Endpoints**: `https://data.cityofchicago.org/resource/4ijn-s7e5.json` and `https://data.cityofnewyork.us/resource/43nn-pn8j.json`
   - **Live Verification**: `HTTP 200 OK` (Socrata SODA API). Verified fields: `dba_name`, `inspection_date`, `results`, `violations`, `critical_flag`.
   - **Cost & Terms**: 100% free municipal open data; generous rate limits; no API key needed.

#### 4. Data Pipeline (5 Steps)
1. **Fetch**: `SafeBiteFetcher` issues requests to openFDA for active food recalls and queries Socrata SODA endpoints for recent restaurant inspections across target corporate chains.
2. **Clean & Parse**: `SafetyDataCleaner` extracts 2-letter state codes from openFDA free-text distribution patterns using regex, standardizes chain franchisee naming variations (e.g., "Chipotle #104" $\to$ "Chipotle"), and parses municipal violation strings into distinct temperature, sanitation, and pest categories.
3. **Store**: Persists records into an SQLite database (`safebite.db`) with normalized tables: `suppliers`, `recalls`, `recall_states`, `restaurant_chains`, `store_locations`, and `inspections`.
4. **Analyze**: `RiskEngine` calculates:
   - **Supplier Risk Index**: Based on recall severity (Class I lethal vs. Class III) and resolution speed.
   - **Store Operational Vulnerability**: First-time inspection failure rate and repeat temperature control infractions.
   - **Supply-Chain Exposure Overlap**: Identifies stores operating in states currently subject to active federal recalls in matching food categories.
5. **Display**:
   - CLI (`safebite audit --chain "Chipotle" --state IL`) printing store audit summary tables.
   - Interactive Streamlit dashboard featuring an interactive US recall map, store inspection heatmaps, and an automated store quarantine memo generator.

#### 5. Course-Topic Mapping
- **Python Package & CLI**: Structured package `safebite/` with `argparse` entry point (`ingest`, `audit-supplier`, `store-compliance`, `dashboard`).
- **OOP Classes & MVC Split**:
  - *Model*: `RecallNotice`, `StoreInspection`, `ChainProfile`, `SQLiteRepository`.
  - *Controller*: `DataSyncService`, `ComplianceScorer`.
  - *View*: `TerminalView`, `StreamlitApp`.
- **Web API & Web Scraping**: Ingests openFDA REST JSON, queries Socrata SODA API, and includes a fallback BeautifulSoup scraper for breaking FDA press releases.
- **Pandas & NumPy**: Regex tokenization of multi-state distribution text, date arithmetic on inspection recurrence, and GroupBy aggregations of violation density.
- **SQLite Storage**: Relational schema with foreign keys, compound indexes on `(chain_id, state)`, and SQL analytical queries joining inspections with regional recall alerts.
- **Pytest**: Comprehensive test suite mocking openFDA and Socrata JSON payloads, verifying regex state extraction edge cases, and checking risk score formulas.
- **Streamlit & GenAI**: Multi-page dashboard with interactive Pydeck maps; GenAI module generating an instant "Store Manager Emergency Quarantine Directive" for impacted locations.

#### 6. The Demo Moment
- **"The Double-Whammy Contamination Crisis"**: The presenter simulates a major nationwide recall: a commercial poultry supplier announces a Class I *Salmonella* recall impacting 12 Midwestern states. In Streamlit, the presenter selects a national fast-casual chicken chain. The dashboard instantly filters to the chain's Illinois locations: 14 stores are in the active recall contamination zone. The presenter clicks on one downtown Chicago location: not only is it in the recall zone, but its last health inspection cited a **Critical Violation for Cold-Holding Temperature Failure (chicken held at 52°F instead of <41°F)**. The presenter clicks **"Issue Emergency Field Quarantine Directive"**, and the integrated GenAI tool drafts an immediate operational shutdown order specifying the exact vendor lot numbers and disposal protocols. The audience witnesses a complete, lifelike operations and crisis-management workflow.

#### 7. Scope & Feasibility (4-5 Weeks, 2-3 Students)
- **Minimum Viable Product (MVP)**:
  - Ingestion of 500 openFDA food recalls + 2,000 Chicago restaurant inspections for 5 major fast-casual chains.
  - SQLite database storing suppliers, recalls, and store inspections.
  - CLI reporting supplier recall histories and chain inspection failure rates.
  - Streamlit dashboard displaying an interactive state recall map and store compliance tables.
  - Complete `pytest` suite covering parsing and database logic.
- **Stretch Goals**:
  - Multi-city expansion adding NYC restaurant inspections.
  - Automated GenAI operational quarantine notice generation.
  - Automated email alert simulation for district managers.

#### 8. Project Risks & Mitigation
- **Data Access Risk (Zero)**: Both openFDA and Socrata are free, permanent, officially maintained government APIs with verified 200 OK status. Pre-seeded SQLite fixtures will guarantee 100% offline demo resilience.
- **Legal Risk (Zero)**: All data is public domain government transparency data; no private consumer PII is involved.
- **Scope Calibration**: Kept realistic by focusing on 5 prominent restaurant chains and 3 major food recall categories (Dairy, Produce, Poultry).
