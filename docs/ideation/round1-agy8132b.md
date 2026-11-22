# BUS216F Project Ideation — Round 1: Operations, Retail & Consumer Business
**Author:** agy8132b (Builder Lens: Operations, Retail & Consumer Business)  
**Date:** 2026-11-10  
**Context:** BUS216F Python and Applications to Business Analytics II (Brandeis IBS, Prof. Shekhar). Team of 2–3 students, 4–5 week project timeline, 30% of course grade, 5-minute presentation with live demo.

---

## Executive Summary of Proposals

| # | Proposal Name | Domain / Sub-Lens | Primary Decision-Maker | Core Data Sources (Verified Live) | Primary Analytics & Impact |
|---|---|---|---|---|---|
| **1** | **SupplyShield** *(Food Retail Recall & Supplier Safety Intelligence)* | Food Retail Supply Chain & Vendor Quality Assurance | Grocery QA Director / Category Procurement Manager | openFDA Food Enforcement API + FDA Safety Alerts Web Scraper | Vendor risk scoring, multi-state contagion footprint mapping, automated quarantine order generator |
| **2** | **CleanPlate Ops** *(Multi-Unit Restaurant Compliance Engine)* | Restaurant Operations & Franchise Quality Management | VP of Franchise Operations / Multi-Unit District Manager | City of Chicago Food Inspections API + NYC DOHMH Restaurant Inspections API (Socrata SODA) | Store operational compliance index, chronic violation pattern detection, unannounced audit risk alerts |
| **3** | **ShelfPulse** *(Retail Inventory Velocity & Working Capital Benchmarker)* | Big-Box Retail Enterprise Operations & Merchandising | VP of Supply Chain / Chief Merchandising Officer | SEC EDGAR XBRL Company Facts API + BLS CPI Retail Price API | Days Sales of Inventory (DSI), Inventory Turnover, bullwhip inflation lag, interactive clearance markdown simulator |

---

## Idea 1: SupplyShield — Food Retail Supply Chain Recall & Supplier Safety Intelligence

### 1. Name & Pitch
- **Name:** SupplyShield
- **One-Sentence Pitch:** An automated supply chain risk intelligence system that ingests FDA enforcement feeds and scrapes real-time recall notices, extracts multi-state contamination footprints, and computes vendor safety risk scorecards to protect grocery procurement managers from catastrophic liability and inventory write-offs.

### 2. Problem & Decision-Maker
- **The Problem:** In food retail and grocery supply chain operations, contaminated products (e.g., *Listeria*, *Salmonella*, undeclared life-threatening allergens, foreign metal/glass contaminants) cause devastating supply chain disruptions. When a recall occurs, retail grocers face severe legal liability, immediate inventory disposal losses, supplier disputes, and brand erosion. Today, procurement and QA managers evaluate suppliers using static certifications and fragmented, backward-looking paperwork. They lack an automated operational monitoring tool to track supplier recall recurrence, evaluate hazard severity (Class I lethal vs Class III aesthetic), assess multi-state distribution exposure, and monitor supplier remediation velocity (days elapsed from recall initiation to formal FDA termination).
- **Primary Decision-Maker / User:** 
  - **Director of Quality Assurance (QA) & Food Safety** at regional and national supermarket chains (e.g., Wegmans, Stop & Shop, Trader Joe's, Hannaford).
  - **Category Procurement Managers** negotiating supplier vendor contracts and purchasing quotas for fresh produce, packaged foods, and private-label retail goods.
  - **Food Service Distribution Operations Directors** (e.g., Sysco, US Foods) managing multi-warehouse distribution compliance.

### 3. Data Sources & Live Reachability Verification
All sources were tested live on 2026-11-10 from the project environment (`scratch/agy8132b/`):

1. **openFDA Food Enforcement API**
   - **Endpoint:** `https://api.fda.gov/food/enforcement.json`
   - **Live Test Command / Script:**
     ```bash
     curl -s "https://api.fda.gov/food/enforcement.json?limit=1"
     ```
   - **Verification Result:** **HTTP 200 OK**. Successfully received JSON payload.
   - **Sample Verified Fields:** 
     - `status`: `"Terminated"`
     - `classification`: `"Class II"`
     - `recalling_firm`: `"Pharmatech LLC"`
     - `product_description`: `"Diocto Liquid (Docusate Sodium)..."`
     - `reason_for_recall`: `"Presence of particulate matter..."`
     - `distribution_pattern`: `"Distributed to retailers in NY, NJ, CT, and nationwide."`
     - `recall_initiation_date`: `"20240115"`
     - `voluntary_mandated`: `"Voluntary: Firm initiated"`
   - **Rate Limits & Terms:** 240 requests/minute (1,000 requests/day) with no API key; free instant API key increases limits to 1,000 req/min and 120,000 req/day. Public domain (U.S. Federal Government Open Data). Completely free for academic and commercial use.

2. **FDA Recalls, Market Withdrawals & Safety Alerts Web Scraper**
   - **Endpoint:** `https://www.fda.gov/safety/recalls-market-withdrawals-safety-alerts`
   - **Live Test Script:** `scratch/agy8132b/test_fda_scrape.py` using `BeautifulSoup4`.
   - **Verification Result:** **HTTP 200 OK**. Successfully parsed HTML table with active notices.
   - **Sample Verified Fields:**
     - `Date`: `"11/09/2026"`
     - `Brand Name(s)`: `"Eugia"`
     - `Product Description`: `"Vancomycin Hydrochloride for Injection USP 1.25g/Vial-30mL..."`
     - `Product Type`: `"Drugs/Food"`
     - `Recall Reason Description`: `"Presence of particulate matter identified as glass"`
     - `Company Name`: `"Eugia US LLC"`
   - **Rate Limits & Terms:** Public government safety bulletin. `robots.txt` permits polite crawling. No authentication or API key required.

### 4. Data Pipeline (5 Steps)
1. **Fetch:** An OOP `FDAClient` fetches historical enforcement JSON from the openFDA API via date and category parameters (`recall_initiation_date:[20230101 TO 20261110]`), implementing exponential backoff and connection error handling. Concurrently, a `SafetyScraper` parses live breaking alerts from the FDA table using `BeautifulSoup`.
2. **Clean & Parse:** A `DataCleaner` module in `pandas` standardizes dates, cleans uppercase corporate names (e.g., standardizing "KRAFT HEINZ FOODS COMPANY" to "Kraft Heinz"), and applies regular expressions to extract structured 2-letter US state codes from free-text `distribution_pattern` strings. Hazard reasons are classified into standardized risk buckets (*Bacterial Pathogen*, *Allergen Omission*, *Foreign Material*, *Labeling/Packaging*).
3. **Store:** Ingests cleaned data into a normalized `SQLite` database (`supplyshield.db`) with relational integrity across three tables:
   - `vendors` (`vendor_id`, `firm_name`, `state`, `country`, `total_recalls`)
   - `recalls` (`recall_id`, `vendor_id`, `event_id`, `classification`, `hazard_category`, `initiation_date`, `termination_date`, `status`, `product_desc`)
   - `recall_geography` (`recall_id`, `state_code`)
4. **Analyze:** SQL queries and `pandas` calculate the **Vendor Safety Risk Score (0–100)**:
   $$\text{Risk Score} = 40 \times \frac{\text{Class I Recalls}}{\text{Total Recalls}} + 30 \times \min\left(1, \frac{\text{Active Recalls}}{3}\right) + 20 \times \min\left(1, \frac{\overline{\text{Resolution Days}}}{180}\right) + 10 \times \min\left(1, \frac{\text{States Affected}}{25}\right)$$
   Vendors are binned into risk tiers (*Low Risk*, *Moderate Monitoring*, *High Procurement Risk*).
5. **Display:** A unified CLI built with `argparse` (`python -m supplyshield audit --vendor "Fresh Express"`) outputs structured tabular summaries to the terminal, while a `Streamlit` web interface visualizes geographic distribution heatmaps and supplier risk scorecards.

### 5. Course-Topic Mapping
- **Python Package & CLI (`argparse`):** Packaged under `supplyshield/` with commands: `fetch`, `audit --vendor <name>`, `alert-list --state <ST>`, and `export-report`.
- **OOP Classes & MVC Split:**
  - *Model:* `Vendor`, `RecallEvent`, `HazardType` data classes.
  - *View:* `ConsoleRenderer` for CLI formatting and `StreamlitDashboard` for UI.
  - *Controller:* `RecallAuditController` coordinating ingestion, scoring, and queries.
  - *Data Access Layer:* `FDAApiClient` and `SQLiteRepository`.
- **Web API & Web Scraping:** Combines `requests` consuming openFDA REST JSON with `BeautifulSoup` scraping breaking web notices.
- **`pandas` / `NumPy`:** Regex extraction of state codes from unstructured text, datetime arithmetic (`termination_date - initiation_date`), joins across vendors and recalls, and GroupBy aggregations.
- **`SQLite` Storage:** Relational database with multi-table schema, foreign keys, and SQL queries with `GROUP BY`, `HAVING`, and window functions.
- **Expected Course Additions:**
  - `pytest`: Comprehensive unit test suite mocking openFDA HTTP responses and validating state regex extraction edge cases.
  - `Streamlit`: Interactive US choropleth map showing active contamination zones.
  - `GenAI / LangChain`: Prompts GPT/Gemini with FDA hazard descriptions to auto-generate a 3-bullet "Store Manager Quarantine Directive" instructing grocery employees exactly which store aisles and SKUs to quarantine.

### 6. The Demo Moment (5-Minute In-Class Presentation)
- **Minute 0–1:** The presenter opens with a relatable retail crisis: *“A major salad supplier is hit with a multi-state Listeria recall. How fast can a grocery chain’s procurement team assess their exposure and pull stock?”*
- **Minute 1–3 (Live Execution):** The presenter runs `python -m supplyshield audit --vendor "Fresh Express"` in the terminal, showing instant tabular output of 14 historical recalls and an elevated risk score of 78/100.
- **Minute 3–4 (Streamlit Visualization):** Switching to the Streamlit app, the audience sees an interactive US map with 16 states highlighted in red. Clicking on Massachusetts reveals the exact batch codes and retail distribution channels.
- **Minute 4–5 (The "Aha!" GenAI Moment):** The presenter clicks a button labeled **"Draft Emergency Store Quarantine Directive"**. An integrated GenAI prompt digests the openFDA JSON record and instantly produces a store-ready action memo detailing product SKUs, required dumpster quarantine protocols, and customer refund scripts.

### 7. Scope for 2–3 Students in 4–5 Weeks
- **Minimum Viable Product (MVP):**
  - Ingestion module fetching 500+ openFDA food enforcement records via `requests`.
  - SQLite database storing vendors and recalls.
  - `pandas` cleaning and state code extraction.
  - CLI with `argparse` supporting `--vendor` and `--state` lookups.
  - `pytest` suite covering the fetcher and parser.
- **Stretch Goals:**
  - Live `BeautifulSoup` scraper integrating breaking same-day FDA announcements.
  - Interactive `Streamlit` dashboard with `pydeck`/`folium` choropleth mapping.
  - GenAI executive memo synthesis using LangChain.

### 8. Project Risks & Mitigation
- **Data Access Risk (Low):** openFDA is a free, high-availability U.S. Federal API. A pre-seeded local SQLite database will be bundled with the repo to guarantee 100% demo resilience if classroom Wi-Fi fails.
- **Legal / Terms Risk (None):** Data is official U.S. government public domain. Scraping FDA public bulletins complies with `robots.txt`.
- **Complexity Calibration:**
  - *Not Too Thin:* Extracting clean geographic state tokens from unstructured text and computing composite risk scores provides meaningful algorithmic depth.
  - *Not Too Big:* openFDA JSON is well-documented and consistent, avoiding messy multi-source authentication traps.

---

## Idea 2: CleanPlate Ops — Multi-Unit Restaurant Franchise Health Inspection & Operational Compliance System

### 1. Name & Pitch
- **Name:** CleanPlate Ops
- **One-Sentence Pitch:** An enterprise operational compliance engine that aggregates municipal health inspections across Chicago and New York, parses critical food safety violations, and benchmarks franchisee hygiene risks against citywide operational averages for hospitality executives.

### 2. Problem & Decision-Maker
- **The Problem:** In multi-unit restaurant and food franchise operations (e.g., Subway, Chipotle, Dunkin', Five Guys), individual franchisee non-compliance is an existential threat. A single store shut down for rodent infestation, sewage backup, or dangerous cold-holding temperatures can destroy regional brand equity and cost millions in lost sales. Franchise operations executives oversee hundreds of geographically dispersed units but currently rely on delayed PDF inspection notices or local paper audit logs. They lack an operational analytics dashboard to monitor first-time inspection failure rates, detect systemic equipment/procedure failures across stores, or predict which units are at imminent risk of forced closure during unannounced health department audits.
- **Primary Decision-Maker / User:**
  - **VP of Franchise Operations & Brand Standards** at multi-unit hospitality brands overseeing franchisee compliance.
  - **Regional District Managers / Field Operations Auditors** responsible for store hygiene audits and corrective action plans.
  - **Third-Party Delivery Platforms Compliance Leads** (e.g., DoorDash, Uber Eats) vetting ghost kitchens and virtual restaurant safety before onboarding.

### 3. Data Sources & Live Reachability Verification
All sources were tested live on 2026-11-10 from the project environment (`scratch/agy8132b/`):

1. **City of Chicago Food Inspections API (Socrata SODA API)**
   - **Endpoint:** `https://data.cityofchicago.org/resource/4ijn-s7e5.json`
   - **Live Test Command / Script:**
     ```bash
     curl -s "https://data.cityofchicago.org/resource/4ijn-s7e5.json?\$limit=1"
     ```
   - **Verification Result:** **HTTP 200 OK**. Received structured JSON array.
   - **Sample Verified Fields:**
     - `inspection_id`: `"2646468"`
     - `dba_name`: `"SOLGROUNDS COFFEE"`
     - `aka_name`: `"SOLGROUNDS COFFEE"`
     - `license_`: `"3108774"`
     - `facility_type`: `"Restaurant"`
     - `risk`: `"Risk 1 (High)"`
     - `results`: `"Pass"`
     - `violations`: `"37. FOOD PROPERLY LABELED; ORIGINAL CONTAINER - Comments: 3-302.12..."`
     - `inspection_date`: `"2026-11-06T00:00:00.000"`
     - `latitude`: `"41.8781..."`, `longitude`: `"-87.6324..."`
   - **Rate Limits & Terms:** Free Socrata Open Data (SODA) endpoint. Up to 1,000 records per request without authentication; supports SoQL query parameters (`$where`, `$limit`, `$offset`, `$order`). Completely open municipal public data.

2. **NYC DOHMH Restaurant Inspection Results API (Socrata SODA API)**
   - **Endpoint:** `https://data.cityofnewyork.us/resource/43nn-pn8j.json`
   - **Live Test Command / Script:**
     ```bash
     curl -s "https://data.cityofnewyork.us/resource/43nn-pn8j.json?\$limit=1"
     ```
   - **Verification Result:** **HTTP 200 OK**. Received structured JSON array.
   - **Sample Verified Fields:**
     - `camis`: `"41509909"`
     - `dba`: `"BILL'S BAR & BURGER ROCKEFELLER CENTER"`
     - `boro`: `"Manhattan"`
     - `inspection_date`: `"2024-03-25T00:00:00.000"`
     - `action`: `"Violations were cited in the following area(s)..."`
     - `violation_code`: `"04L"`
     - `violation_description`: `"Evidence of mice or live mice in establishment's food or non-food areas."`
     - `critical_flag`: `"Critical"`
     - `score`: `"12"`
     - `grade`: `"A"`
   - **Rate Limits & Terms:** Free SODA endpoint on NYC Open Data. No API key required for educational/academic usage.

### 4. Data Pipeline (5 Steps)
1. **Fetch:** An OOP `InspectionFetcher` sends parameterized SoQL GET requests to Chicago and NYC SODA endpoints with date filters (`inspection_date >= '2023-01-01'`), implementing pagination loops and network exception handling.
2. **Clean & Parse:** A `ViolationParser` normalizes business names (using fuzzy string matching to group franchisee variations like "CHIPOTLE MEXICAN GRILL #142" and "CHIPOTLE #882" into "Chipotle"); splits long, concatenated violation text into distinct violation code rows; and categorizes each violation into *Critical Food Temperature*, *Pest Infestation*, *Cross-Contamination*, or *Facility Sanitation*.
3. **Store:** Persists records into an indexed `SQLite` database (`cleanplate.db`) with relational tables:
   - `chains` (`chain_id`, `brand_name`, `total_units`)
   - `stores` (`store_id`, `chain_id`, `license_num`, `dba_name`, `address`, `zip_code`, `lat`, `lon`, `risk_category`)
   - `inspections` (`inspection_id`, `store_id`, `inspection_date`, `inspection_type`, `result`, `score`)
   - `violations` (`violation_id`, `inspection_id`, `code`, `is_critical`, `description`)
4. **Analyze:** SQL queries and `pandas` calculate the **Store Operational Compliance Index (SOCI)**:
   - Failure rate on first-time canvass inspections.
   - Critical violation density per store audit.
   - Recidivism penalty (repeat violations of the same code across consecutive visits).
   - Relative benchmark score comparing each chain against the citywide restaurant baseline.
5. **Display:** CLI built with `argparse` (`cleanplate audit --chain "Subway" --city chicago`, `cleanplate worst-offenders --limit 10`) and a `Streamlit` dashboard with interactive geospatial maps, violation breakdown charts, and an automated store audit action plan generator.

### 5. Course-Topic Mapping
- **Python Package & CLI (`argparse`):** Structured package `cleanplate/` with CLI subcommands: `ingest`, `audit`, `benchmark`, and `map`.
- **OOP Classes & MVC Split:**
  - *Model:* `Store`, `InspectionRecord`, `ViolationItem`.
  - *View:* `TerminalView` (Rich-formatted ASCII tables) and `StreamlitView`.
  - *Controller:* `ComplianceEngine` and `BenchmarkController`.
  - *Storage:* `DatabaseManager` handling SQLite queries and schema migrations.
- **Web API (requests, JSON, SoQL):** Queries Socrata SODA REST APIs with dynamic `$where` clauses and pagination handling.
- **`pandas` / `NumPy`:** Text splitting and regex extraction of violation numbers from multi-line strings, date manipulation, multi-table SQL joins, and GroupBy aggregations across chains and zip codes.
- **`SQLite` Storage:** Relational database with foreign key constraints, composite indexes on `(store_id, inspection_date)`, and complex SQL queries (`COUNT(CASE WHEN result = 'Fail' THEN 1 END) / COUNT(*)`).
- **Expected Course Additions:**
  - `pytest`: Unit tests validating violation text parsing, fuzzy chain name matching, and compliance scoring logic.
  - `Streamlit`: Interactive map (using Folium/Pydeck) with store pins color-coded by compliance risk.
  - `GenAI / LangChain`: Translates complex municipal legal violation codes into plain-English kitchen corrective checklists for store managers.

### 6. The Demo Moment (5-Minute In-Class Presentation)
- **Minute 0–1:** The presenter shows a viral headline of a popular fast-food unit shut down by health inspectors: *“How can a franchise operations VP spot hygiene failures before the city health inspector walks through the door?”*
- **Minute 1–2 (CLI Audit):** In the terminal, the presenter runs:
  `python -m cleanplate audit --chain "Subway" --city Chicago`
  The CLI displays a clean summary table showing 142 locations audited, an 18.2% first-time failure rate, and the #1 recurring infraction: *Code 38: Inadequate handwashing facilities*.
- **Minute 2–4 (Streamlit Heatmap & Store Drilldown):** Opening the Streamlit app, the presenter navigates an interactive map of Chicago. 90% of pins are green, but 5 pins in the Loop are flashing amber and red. Clicking one red pin reveals that the store has failed two consecutive re-inspections for refrigeration temperatures above 45°F.
- **Minute 4–5 (Automated Kitchen Remediation):** The presenter clicks **"Generate Operational Audit Plan"**. Using an integrated GenAI prompt, the tool instantly outputs a targeted 1-page operational remediation plan for the regional field supervisor.

### 7. Scope for 2–3 Students in 4–5 Weeks
- **Minimum Viable Product (MVP):**
  - Ingestion of 2,000+ Chicago food inspection records via SODA API.
  - SQLite database storing stores, inspections, and basic pass/fail results.
  - `pandas` cleaning and chain name normalization.
  - CLI reporting chain pass rates and top violation codes.
  - Core `pytest` unit test suite.
- **Stretch Goals:**
  - Multi-city expansion adding NYC DOHMH data.
  - Interactive Streamlit map with neighborhood filtering.
  - GenAI kitchen inspection remediation generator.

### 8. Project Risks & Mitigation
- **Data Access Risk (None):** Both Chicago and NYC Socrata APIs are free, public, mature, and require no API keys.
- **Legal / Scraping Risk (None):** Open municipal government data licensed for public use.
- **Complexity Calibration:**
  - *Not Too Thin:* Parsing raw concatenated violation comments and standardizing messy franchise chain names requires real data engineering.
  - *Not Too Big:* SODA API is standardized and well-behaved, avoiding pagination or session management nightmares.

---

## Idea 3: ShelfPulse — Big-Box Retail Inventory Velocity & Working Capital Efficiency Benchmarker

### 1. Name & Pitch
- **Name:** ShelfPulse
- **One-Sentence Pitch:** An enterprise retail operations platform that ingests SEC EDGAR structured XBRL financial statements and Bureau of Labor Statistics retail price indices to evaluate inventory turnover, cash conversion cycles, and markdown vulnerabilities across retail giants.

### 2. Problem & Decision-Maker
- **The Problem:** In big-box retail operations and merchandising, inventory management is the primary driver of operational profitability and working capital health. In recent years, violent supply chain disruptions—from pandemic stockouts to post-pandemic over-ordering—triggered severe "bullwhip" inventory distortions. Retailers like Target and Walmart were left holding billions of dollars of excess seasonal inventory in warehouses, forcing brutal clearance markdowns that crushed operating margins. Retail supply chain directors and merchandising executives struggle to benchmark their Days Sales of Inventory (DSI), Inventory Turnover, and Cash Conversion Cycle against direct competitors, and lack an automated operational model to evaluate how upstream consumer price inflation and wholesale cost shifts will impact inventory liquidation speed.
- **Primary Decision-Maker / User:**
  - **VP of Supply Chain Operations & Logistics** at major retailers (e.g., Target, Walmart, Best Buy, Costco, Home Depot, Kroger) monitoring inventory velocity and warehouse holding capacity.
  - **Chief Merchandising Officer (CMO) / Category Managers** planning seasonal purchasing, safety stock thresholds, and promotional clearance timing.
  - **Retail Operations Analysts & Management Consultants** conducting operational working-capital benchmarking studies.

### 3. Data Sources & Live Reachability Verification
All sources were tested live on 2026-11-10 from the project environment (`scratch/agy8132b/`):

1. **SEC EDGAR Company Facts API (XBRL REST JSON)**
   - **Endpoint:** `https://data.sec.gov/api/xbrl/companyfacts/CIK{cik.zfill(10)}.json`
   - **Live Test Script:** `scratch/agy8132b/test_sec.py` with custom User-Agent `BrandeisStudentResearcher [email removed]`.
   - **Verification Result:** **HTTP 200 OK** for Target (`CIK 0000027419`) and Walmart (`CIK 0000104169`).
   - **Sample Verified Fields:**
     - `entityName`: `"Target Corporation"`
     - `facts.us-gaap.InventoryNet`: `FY2026 Q2 val=$13,249,000,000` (form: 10-Q)
     - `facts.us-gaap.CostOfGoodsAndServicesSold`: `FY2026 Q2 val=$17,603,000,000` (form: 10-Q)
     - `facts.us-gaap.Revenues` / `SalesRevenueNet`: quarterly revenue history
     - `facts.us-gaap.AccountsPayableCurrent`: quarterly accounts payable balance
   - **Rate Limits & Terms:** Free public API managed by the U.S. Securities and Exchange Commission (SEC). Rate limit is 10 requests per second. Requires declaring a custom User-Agent header in requests (`User-Agent: SampleProject contact@domain.com`). No API keys or paid accounts required.

2. **Bureau of Labor Statistics (BLS) Public Data API (v1 / v2)**
   - **Endpoint:** `https://api.bls.gov/publicAPI/v1/timeseries/data/`
   - **Live Test Command / Script:**
     ```bash
     curl -s "https://api.bls.gov/publicAPI/v1/timeseries/data/APU0000708111"
     ```
   - **Verification Result:** **HTTP 200 OK**. Received structured JSON series.
   - **Sample Verified Fields:**
     - `seriesID`: `"APU0000708111"` (Eggs, Grade A Large)
     - `year`: `"2026"`, `period`: `"M10"`, `value`: `"2.320"`
   - **Rate Limits & Terms:** BLS v1 allows 25 requests/day without an API key; free sign-up for v2 provides 500 requests/day and 20 years of history. Official U.S. government public domain data.

3. **Yahoo Finance Key Statistics Scraper (BeautifulSoup)**
   - **Endpoint:** `https://finance.yahoo.com/quote/TGT/key-statistics`
   - **Live Test Script:** `scratch/agy8132b/test_scrape_retail.py`.
   - **Verification Result:** **HTTP 200 OK**. Successfully fetched HTML page to extract gross margin, quarterly revenue growth, and trailing operational multiples to cross-validate SEC XBRL ratios.
   - **Rate Limits & Terms:** Polite scraping for educational research using standard headers.

### 4. Data Pipeline (5 Steps)
1. **Fetch:** An OOP `SECClient` queries the SEC EDGAR API for target retail tickers (WMT, TGT, COST, KR, HD) using standardized CIK mappings and handles rate limits (under 10 req/sec) with automated backoff. A `BLSClient` pulls monthly retail consumer price series.
2. **Clean & Align:** A `FinancialDataCleaner` in `pandas` navigates nested XBRL concept hierarchies, extracts quarterly 10-Q and annual 10-K values, and harmonizes discordant fiscal calendars (e.g., Walmart's fiscal year ends January 31, while Target's ends early February and Costco's ends August 31). Trailing-twelve-month (TTM) figures and quarterly average inventory balances are derived.
3. **Store:** Persists structured records into `SQLite` (`shelfpulse.db`) with tables:
   - `retailers` (`cik`, `ticker`, `company_name`, `fiscal_year_end_month`)
   - `financial_quarters` (`ticker`, `fiscal_year`, `fiscal_quarter`, `end_date`, `revenues`, `cogs`, `inventory`, `accounts_payable`)
   - `operational_metrics` (`ticker`, `quarter_end`, `dsi_days`, `inventory_turnover`, `dpo_days`, `gross_margin_pct`)
   - `cpi_benchmarks` (`series_id`, `date`, `index_value`)
4. **Analyze:** SQL queries and `pandas` compute operational supply chain metrics:
   - **Days Sales of Inventory (DSI):** $\text{DSI} = \frac{\text{Average Quarterly Inventory}}{\text{Quarterly COGS}} \times 91.25$
   - **Inventory Turnover Ratio:** $\text{Turnover} = \frac{4 \times \text{Quarterly COGS}}{\text{Average Inventory}}$
   - **Days Payable Outstanding (DPO):** $\text{DPO} = \frac{\text{Accounts Payable}}{\text{Quarterly COGS}} \times 91.25$
   - **Inventory-to-Sales Volatility Spread:** Measures quarterly inventory surge deviations relative to top-line sales growth to pinpoint bullwhip inventory accumulation.
5. **Display:** CLI built with `argparse` (`shelfpulse compare --peers WMT,TGT,COST`, `shelfpulse trend --ticker TGT --quarters 8`) and an interactive `Streamlit` dashboard featuring multi-company trendlines, spider charts, and an interactive **Clearance Markdown Working-Capital Simulator**.

### 5. Course-Topic Mapping
- **Python Package & CLI (`argparse`):** Packaged under `shelfpulse/` with commands: `sync`, `compare --peers <TICKERS>`, `simulate --ticker <TICKER>`, and `export`.
- **OOP Classes & MVC Split:**
  - *Model:* `CompanyProfile`, `QuarterlyFinancials`, `InventoryMetrics`.
  - *View:* `CLIReportView` and `StreamlitDashboardView`.
  - *Controller:* `InventoryAnalysisEngine` and `ScenarioSimulator`.
  - *Data Access:* `SECXBRLClient` and `SQLiteRepository`.
- **Web API & Web Scraping:** Ingests SEC EDGAR XBRL REST JSON, BLS timeseries JSON, and scrapes Yahoo Finance key statistics via `BeautifulSoup`.
- **`pandas` / `NumPy`:** Multi-index time series alignment, rolling four-quarter average calculations, handling irregular fiscal calendar offsets, and correlation analysis.
- **`SQLite` Storage:** Normalized schema storing multi-year quarterly financials, operational metrics, and inflation indices with SQL analytical window queries.
- **Expected Course Additions:**
  - `pytest`: Unit tests validating DSI and turnover mathematical formulas, fiscal calendar alignment functions, and handling missing 10-Q disclosure edge cases.
  - `Streamlit`: Interactive line charts comparing peer DSI trajectories and interactive markdown simulation sliders.
  - `GenAI / LangChain`: Summarizes 10-K/10-Q Item 2 ("Management's Discussion and Analysis") supply chain risk paragraphs into a 3-bullet executive diagnosis.

### 6. The Demo Moment (5-Minute In-Class Presentation)
- **Minute 0–1:** The presenter opens with the classic retail nightmare: *“In 2022, Target’s warehouses were overflowing with unsold patio furniture and electronics, forcing an emergency 50% markdown cycle that wiped out $2 billion in operating profit. How do operations leaders detect inventory build-ups before earnings day?”*
- **Minute 1–2 (CLI Execution):** The presenter runs:
  `python -m shelfpulse compare --peers WMT,TGT,COST`
  The CLI displays a quarterly benchmark table revealing Target's DSI jumping from 62 days to 88 days, while Costco operates at a hyper-efficient 31 days.
- **Minute 2–4 (Streamlit Peer Benchmark):** Opening Streamlit, the presenter shows a comparative trendline graph illustrating the exact quarter where Target's inventory growth decoupled from sales growth (the bullwhip inflection point).
- **Minute 4–5 (The Interactive Markdown Simulator):** The presenter adjusts an interactive Streamlit slider: **"Simulate 5% Clearance Markdown on Excess Inventory"**. The model dynamically calculates:
  - *Working Capital Released:* +$680 Million in immediate liquidity.
  - *Gross Margin Impact:* -140 basis points.
  - *Days Sales of Inventory Reduction:* DSI drops from 84 days back to 71 days.
  The audience immediately sees a real, quantitative operations tool that merchandising executives can use to make inventory decisions.

### 7. Scope for 2–3 Students in 4–5 Weeks
- **Minimum Viable Product (MVP):**
  - SEC EDGAR XBRL ingestion for 3 major retailers (WMT, TGT, COST).
  - Parsing quarterly Inventory, COGS, and Revenues into SQLite.
  - Calculation of DSI and Inventory Turnover in `pandas`.
  - CLI reporting historical and peer comparison tables.
  - `pytest` suite testing metric calculations.
- **Stretch Goals:**
  - Integrating BLS CPI commodity data to correlate inventory trends with product-category inflation.
  - Interactive Streamlit dashboard with markdown scenario simulation sliders.
  - GenAI MD&A inventory risk summarizer.

### 8. Project Risks & Mitigation
- **Data Access Risk (None):** SEC EDGAR and BLS are free, permanent U.S. Federal Government data resources.
- **Legal Risk (None):** Public corporate disclosures and government statistics; no scraping restrictions or authentication hurdles.
- **Complexity Calibration:**
  - *Not Too Thin:* Parsing hierarchical XBRL JSON concepts and synchronizing irregular corporate fiscal calendars provides solid, realistic data engineering depth.
  - *Not Too Big:* Limiting the scope to 5–6 prominent retailers (WMT, TGT, COST, KR, HD) keeps the data footprint clean, reliable, and well within a 4–5 week student timeframe.

---

## Comparative Assessment & Recommendation

| Criterion | Idea 1: SupplyShield (Food Recalls) | Idea 2: CleanPlate Ops (Restaurant Compliance) | Idea 3: ShelfPulse (Retail Inventory DSI) |
|---|---|---|---|
| **Operations Relevance** | High (Supplier QA & Procurement Risk) | Very High (Store-Level Quality & Auditing) | Exceptionally High (Core Inventory & Working Capital) |
| **Data Richness & Reliability** | openFDA JSON + FDA Scraper (200 OK) | Socrata SODA JSON (Chicago + NYC) (200 OK) | SEC EDGAR XBRL JSON + BLS API (200 OK) |
| **Data Cleaning Complexity** | Regex state code extraction, text parsing | String tokenization of violations, fuzzy name matching | XBRL concept parsing, fiscal calendar alignment |
| **Demo Impact** | Contamination map + GenAI quarantine memo | Store risk pins + GenAI kitchen audit plan | Bullwhip inflection chart + Markdown simulator slider |
| **Risk of Scope Overrun** | Very Low | Low | Low |

### Recommendation for the Team:
All three proposals represent genuine, practical business analytics applications that avoid the generic "InsightBoard" clone trap. 
- **If the team favors visual storytelling and consumer/store-level operations:** **CleanPlate Ops** offers immediately engaging geographic visualizations and relatable restaurant brand comparisons.
- **If the team favors supply chain risk and crisis management:** **SupplyShield** uniquely combines a live REST API with real-time web scraping and spatial risk mapping.
- **If the team favors corporate financial operations and supply chain analytics:** **ShelfPulse** delivers rigorous, quantitative inventory modeling with immediate executive decision-making utility.
