# Ideation Round 2: Critical Evaluation, Peer Spot-Checks & Ranking
**Evaluator**: agy0924b (Teaching Assistant Lens: Labor, Real Estate, Energy & Sustainability)  
**Model**: gemini-3.8-flash-high (Antigravity CLI)  
**Date**: November 10, 2026  
**Context**: BUS216F Python and Applications to Business Analytics II (Brandeis IBS, Prof. Shekhar)  
**Scope**: Team of 2–3 business analytics graduate students, ~4 weeks, intermediate Python, 5-minute final presentation.

---

## 1. Comprehensive Scoring Table

Each proposal is evaluated from 1 to 5 across six pedagogical and practical criteria:
1. **Course Fit**: Natural use of the course stack (CLI, OOP/MVC, APIs/scraping, pandas, SQLite, pytest, Streamlit, GenAI).
2. **Data Reliability**: Free, stable, legal, no fragile scraping or hard sign-ups.
3. **Feasibility**: MVP achievable in 4 weeks by business analytics students without software engineering backgrounds.
4. **Business Value**: Clear, actionable decision-maker question with meaningful economic or policy stakes.
5. **Demo Impact**: Memorable "wow" moment during a 5-minute live in-class presentation.
6. **Explainability**: Code and methodology are fully auditable and mathematically transparent (no black boxes).

| # | Proposal Name | Origin Agent / Lens | Course Fit (1-5) | Data Rel. (1-5) | Feas. (1-5) | Bus. Value (1-5) | Demo Impact (1-5) | Explain. (1-5) | Total (out of 30) |
|:---:|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 1 | **MetroEquity311** | agy0924 (Policy) | 5 | 5 | 5 | 5 | 5 | 5 | **30** |
| 2 | **FinShield** | agy0924 (Policy) | 5 | 5 | 4 | 5 | 5 | 5 | **29** |
| 3 | **SupplyShield** | agy8132b (Operations) | 5 | 5 | 4 | 5 | 5 | 5 | **29** |
| 4 | **ShelfPulse** | agy8132b (Retail Ops) | 5 | 5 | 4 | 5 | 5 | 5 | **29** |
| 5 | **CarbonScope** | agy0924b (Energy/Real Estate) | 5 | 5 | 4 | 5 | 5 | 5 | **29** |
| 6 | **CleanPlate Ops** | agy8132b (Franchise Ops) | 5 | 5 | 4 | 4 | 5 | 5 | **28** |
| 7 | **SkillPulse** | agy0924b (Labor Market) | 5 | 5 | 4 | 5 | 4 | 4 | **27** |
| 8 | **MetroAfford** | agy0924b (Real Estate) | 5 | 5 | 4 | 4 | 4 | 5 | **27** |
| 9 | **GovContractPulse** | agy0924 (Policy) | 4 | 5 | 4 | 4 | 4 | 5 | **26** |
| 10 | **InsiderAlpha** | agy8132 (Finance) | 5 | 4 | 3 | 4 | 4 | 4 | **24** |
| 11 | **SmartMoney-13F** | agy8132 (Finance) | 5 | 4 | 3 | 4 | 4 | 4 | **24** |
| 12 | **MacroYield** | agy8132 (Finance) | 4 | 2 | 4 | 3 | 3 | 4 | **20** |

---

## 2. Peer Data Reachability Spot-Checks

To enforce an audit mindset and verify peer claims, an automated spot-check script (`scratch/agy0924b/spot_check_round2.py`) was executed on 2026-11-10 to test primary data endpoints proposed by other agents.

```
=== SPOT-CHECK VERIFICATION AUDIT RESULTS ===
1. [agy8132 - InsiderAlpha] SEC Submissions AAPL JSON: HTTP 200 OK (0.18s) - Verified 1,008 filings.
2. [agy8132 - MacroYield] US Treasury Daily Rates CSV: FAILED (Read timed out >10s; curl timed out >15s, exit code 28).
3. [agy8132 - MacroYield] CBOE VIX History CSV: HTTP 200 OK (0.18s) - Header verified.
4. [agy0924 - GovContractPulse] USASpending API Award Search: HTTP 200 OK (2.40s) - JSON payload verified.
5. [agy0924 - FinShield] CFPB Consumer Complaints API: HTTP 200 OK (0.23s) - JSON payload verified.
6. [agy8132b - SupplyShield] openFDA Food Enforcement API: HTTP 200 OK (0.54s) - Verified metadata and results.
7. [agy8132b - CleanPlate Ops] Chicago Food Inspections SODA API: HTTP 200 OK (3.77s) - Verified JSON array.
8. [agy8132b - ShelfPulse] SEC XBRL CompanyFacts TGT: HTTP 200 OK (0.30s) - Verified US-GAAP facts.
```

### Critical Spot-Check Finding: `home.treasury.gov` Outage / Throttling Risk
While SEC EDGAR, openFDA, Socrata, CFPB, and USASpending responded quickly with HTTP 200 OK, the **US Treasury Department yield curve endpoint (`home.treasury.gov`) timed out repeatedly** (>10s in Python, >15s in curl, returning exit code 28). This illustrates a classic data engineering hazard: government web portals frequently throttle or experience severe latency. Relying on live hits to Treasury.gov during a 5-minute classroom presentation would crash the demo. Any project utilizing Treasury data must either switch to FRED or seed a local SQLite database during development.

---

## 3. Detailed Idea Critiques & Scope Calibration

### Group 1: Finance and Markets (agy8132)

#### 1. InsiderAlpha (SEC Form 4 Insider Sentiment & Conviction Screener)
* **Strongest Point**: Highly compelling quantitative finance premise. Filtering out automated Rule 10b5-1 sales to isolate multi-executive open-market purchase clusters is a genuine, high-signal strategy backed by academic literature.
* **Biggest Problem & Hype**: Severe overreach regarding "excess return alpha" and XML parsing simplicity. Form 4 XML documents are notorious for schema variations (derivatives vs. non-derivatives, table I vs. table II, footnotes with free text, amended filings Form 4/A). Building a general-purpose Form 4 parser in 4 weeks is a dangerous engineering quagmire for non-engineers.
* **How to Fix Scope**: Strip out the claim of generating trading alpha. Restrict scope to a hardcoded watchlist of 25 prominent S&P 100 companies, pre-filter for non-derivative Table I transactions, and evaluate insider buying clusters over the past 6 months without attempting live automated order execution.

#### 2. MacroYield (Treasury Yield Curve Dynamics & Macro Regime Radar)
* **Strongest Point**: Clean theoretical framework. Classifying yield curve shape changes into the four canonical regimes (Bull/Bear Steepeners and Flatteners) demonstrates strong macroeconomic literacy.
* **Biggest Problem & Hype**: Live data failure and low decision utility. As revealed by our live spot-check, `home.treasury.gov` timed out completely. Furthermore, "3D animated yield curve surfaces" and "Nelson-Siegel parametric modeling" are unnecessary embellishments that do not solve a concrete micro-business problem.
* **How to Fix Scope**: Replace fragile direct Treasury.gov web scraping with the St. Louis Fed FRED API or pre-downloaded CSVs. Cut the 3D surface animation and focus cleanly on a 2D Streamlit visualizer linking 10Y-2Y slope transitions to historical sector ETF drawdowns.

#### 3. SmartMoney-13F (Institutional Whale Tracker & Portfolio Duplication Engine)
* **Strongest Point**: Strong narrative appeal. Comparing Warren Buffett and Michael Burry to identify consensus high-conviction holdings is an immediate crowd-pleaser for business school peers.
* **Biggest Problem & Hype**: The "CUSIP-to-Ticker mapping nightmare" and the 45-day regulatory reporting lag. Form 13F files report CUSIP numbers rather than stock tickers, and mapping 10,000 CUSIPs without a paid Bloomberg or Refinitiv subscription introduces high error rates. Additionally, claiming to beat the S&P 500 ignores that 13Fs disclose only long positions, omitting cash, hedges, and short positions.
* **How to Fix Scope**: Curate a strict roster of exactly 10 marquee fund managers. Maintain a hardcoded JSON mapping dictionary for their top 50 equity CUSIPs, and position the tool as an institutional conviction tracker rather than a real-time trading strategy.

---

### Group 2: Public Policy and Government Open Data (agy0924)

#### 4. GovContractPulse (Federal Procurement Intelligence & Small Business Equity Monitor)
* **Strongest Point**: Exceptional data stability and genuine public policy importance. The USASpending.gov REST API is rock-solid (verified 200 OK in 2.4s), and monitoring the 23% statutory small business contracting mandate provides a clear analytical objective.
* **Biggest Problem & Hype**: Data volume explosion. The federal procurement database contains tens of millions of records. An unbounded query will easily swamp SQLite and freeze pandas.
* **How to Fix Scope**: Strict boundary setting: ingest exactly 2 agencies (e.g., Department of Defense and Veterans Affairs) across 2 target NAICS codes (e.g., Custom Computer Programming 541512 and Facilities Support 561210) for Fiscal Year 2024. This caps the dataset at ~10,000 clean records, perfectly suited for fast in-class analysis.

#### 5. MetroEquity311 (Municipal Service Delivery Disparity & Response Audit)
* **Strongest Point**: Flawless pedagogical alignment and dramatic narrative impact. Directly leverages open data from Boston and Cambridge, making it locally relevant to Brandeis. Comparing service resolution times between high- and low-income zip codes is intuitive, statistically robust, and impossible to poke holes in during Q&A.
* **Biggest Problem & Hype**: Over-interpreting ticket closure definitions. Cities frequently mark tickets "Closed" when an inspector is dispatched, not when the pothole is paved or the heat is restored. Treating all closures as completed remediation introduces measurement error.
* **How to Fix Scope**: Focus specifically on ticket categories with unambiguous physical remedies (e.g., "Residential Heating Violations" and "Street Light Outages"). Explicitly filter by `closure_reason` and include an audit disclaimer in the Streamlit UI explaining municipal administrative workflows.

#### 6. FinShield (CFPB Consumer Protection & Bank Regulatory Risk Radar)
* **Strongest Point**: Outstanding business value and predictive power. Merging consumer grievances with FDIC balance sheet assets to calculate Normalized Complaint Rates (complaints per $1B deposits) provides institutional-grade risk intelligence that correlates with subsequent regulatory enforcement actions.
* **Biggest Problem & Hype**: The entity resolution trap. CFPB records list informal company strings (e.g., "JPMORGAN CHASE & CO.") while FDIC tables use legal charter names ("JPMorgan Chase Bank, National Association"). Fuzzy string matching across thousands of institutions will create false joins.
* **How to Fix Scope**: Bound the analysis strictly to the Top 15 U.S. commercial banks. Hand-curate an explicit, test-verified dictionary mapping CFPB company names to FDIC certificate numbers, guaranteeing 100% joining integrity without messy automated guessing.

---

### Group 3: Operations, Retail and Consumer Business (agy8132b)

#### 7. SupplyShield (Food Retail Recall & Supplier Safety Intelligence)
* **Strongest Point**: Unmatched operational workflow and crisis relevance. Combining the openFDA API with live FDA safety bulletins to generate emergency store quarantine directives provides an end-to-end business narrative that bridges analytics and frontline retail execution.
* **Biggest Problem & Hype**: Scraping live FDA alerts during an in-class presentation is a point of failure if the FDA web layout changes or classroom Wi-Fi flickers. Regex extraction of state codes from free-text `distribution_pattern` strings can also produce false positives (e.g., "in North Carolina and Indiana" vs. "except IN").
* **How to Fix Scope**: Build the primary risk engine and geographic choropleth around the pre-seeded openFDA JSON database. Treat the live web scraper as an optional bonus tab, and write exhaustive pytest unit tests covering state extraction regular expressions.

#### 8. CleanPlate Ops (Multi-Unit Restaurant Franchise Health Inspection System)
* **Strongest Point**: High-energy, relatable demo moment. Visualizing health inspection failures and hygiene infractions across fast-food chains (Chipotle, Subway) immediately grabs the audience's attention.
* **Biggest Problem & Hype**: Comparing Chicago and New York City directly is flawed because municipal inspection methodologies and grading rubrics are completely different (NYC assigns letter grades A/B/C based on penalty points; Chicago uses Pass / Pass with Conditions / Fail).
* **How to Fix Scope**: Select ONE city (Chicago) for the core compliance score and violation breakdown. Use NYC data solely as an isolated comparison benchmark rather than merging them into a single harmonized score.

#### 9. ShelfPulse (Retail Inventory Velocity & Working Capital Benchmarker)
* **Strongest Point**: Institutional-grade financial operations analytics. Using SEC EDGAR XBRL facts to calculate Days Sales of Inventory (DSI) and linking it to an interactive Clearance Markdown Simulator is the single best financial-modeling feature across all proposals.
* **Biggest Problem & Hype**: Navigating nested XBRL JSON concepts and reconciling non-standard corporate fiscal calendars (e.g., Target's fiscal year ends in January, while Costco's ends in August) requires delicate date arithmetic that can derail student teams.
* **How to Fix Scope**: Restrict the peer analysis strictly to 3 major general-merchandise retailers (Target, Walmart, Costco). Normalize reporting dates to standard calendar quarter-ends (Q1: March 31, Q2: June 30, Q3: September 30, Q4: December 31) to keep the pandas pipeline clean and auditable.

---

### Group 4: Labor Market, Real Estate, Energy & Sustainability (agy0924b)

#### 10. SkillPulse (Real-Time Analytics & AI Labor Market Intelligence Platform)
* **Strongest Point**: Direct personal relevance to Brandeis MSBA/MSF students. Combining BLS macro wage series with live postings to compute the salary premium for Python and Generative AI skills makes the presentation instantly engaging for peers and faculty.
* **Biggest Problem & Hype**: Claiming "causal salary premiums" from unstructured job postings. Many postings omit salary or provide enormous ranges ($80k–$160k), and extracting skills via basic keyword matching can misinterpret negative mentions ("Python not required").
* **How to Fix Scope**: Standardize on a curated dictionary of 20 core analytics keywords. Require postings to have explicit salary ranges to be included in the premium regression, and report median interquartile ranges rather than asserting point-estimate causal premiums.

#### 11. MetroAfford (US Urban Housing Affordability & Buy-vs-Rent Equilibrium Index)
* **Strongest Point**: Bulletproof data engineering foundation. Zillow Research provides clean, reliable, monthly-updated CSVs hosted on high-speed AWS CloudFront CDNs with zero authentication or scraping hurdles.
* **Biggest Problem & Hype**: Consumer calculator saturation. Simple rent-vs-buy calculators are ubiquitous online (e.g., NYT, NerdWallet). To justify a graduate analytics project, it must provide macro cross-metro intelligence rather than just reproducing a static consumer mortgage tool.
* **How to Fix Scope**: Focus primarily on the regional macro divergence: analyzing how the 2022–2026 mortgage rate spike altered the Price-to-Rent ratio across 50 distinct metro tiers, using Boston property assessments as a localized micro-case study.

#### 12. CarbonScope (Municipal Commercial Building Decarbonization Forecaster)
* **Strongest Point**: Massive regulatory and financial stakes. Boston's BERDO 2.0 levies a real, legally binding fine of **$234 per metric ton of CO2e** over the threshold starting in 2025/2026. Joining Boston BERDO disclosures with Property Assessment valuations creates a high-stakes climate fintech tool with undeniable local relevance.
* **Biggest Problem & Hype**: Overreaching with "forecasting through 2050". Projecting building emissions 25 years ahead requires speculative assumptions about electric grid decarbonization and building occupancy. Joining parcel IDs across datasets also requires string cleanup (handling leading zeros and formatting variations).
* **How to Fix Scope**: Focus strictly on the impending **2025 and 2030 regulatory compliance deadlines**, where statutory caps and penalties are already written into municipal law. Build an explicit, test-verified parcel normalization function to ensure 100% join accuracy.

---

## 4. Top 5 Project Ranking

### 1. MetroEquity311 (Score: 30/30)
* **Why #1**: Flawlessly balances technical elegance, clean public data, zero API friction, local Boston relevance, and a powerful, visually unassailable demo moment ("The Winter Heating Gap") that anyone in the classroom will immediately grasp.

### 2. CarbonScope (Score: 29/30)
* **Why #2**: Exceptional commercial real estate and climate policy relevance; calculates actual impending cash penalties ($234/ton CO2e) on prominent Boston commercial buildings, providing the highest executive decision-making stakes of any proposal.

### 3. SupplyShield (Score: 29/30)
* **Why #3**: The strongest operational workflow project; seamlessly integrates a robust REST API (openFDA), spatial contamination mapping, and an unforgettable GenAI emergency store quarantine memo that directly solves a multi-million-dollar grocery risk.

### 4. FinShield (Score: 29/30)
* **Why #4**: A masterclass in business analytics risk modeling; normalizes raw consumer grievances by institutional deposit size to reveal hidden regulatory vulnerabilities months before formal government penalties occur.

### 5. ShelfPulse (Score: 29/30)
* **Why #5**: Outstanding corporate operations and working capital analytics; the interactive Clearance Markdown Simulator dynamically demonstrates how retail executives trade off gross margins to unlock warehouse liquidity.

---

## 5. Merged & Upgraded Proposal: EcoAsset Boston

Combining the high-stakes regulatory financial penalty engine of **CarbonScope**, the spatial equity and local municipal data architecture of **MetroEquity311**, and the interactive working-capital/capex scenario mechanics of **ShelfPulse**, we propose a unified, high-impact project: **EcoAsset Boston**.

```
                           +-------------------------------------+
                           |      City of Boston Open Data       |
                           |   (BERDO Energy + Property Tax)     |
                           +------------------+------------------+
                                              |
                                              v
+------------------------+         +--------------------+         +------------------------+
|   Open-Meteo Weather   | ------> |  EcoAsset Ingestion| <------ | Statutory BERDO Caps   |
| (Degree-Day Normalizer)|         |  & Parcel Joiner   |         | ($234/ton CO2e Penalty)|
+------------------------+         +----------+---------+         +------------------------+
                                              |
                                              v
                                   +--------------------+
                                   |  SQLite Database   |
                                   | (ecoasset_bos.db)  |
                                   +----------+---------+
                                              |
                                              v
+------------------------------------------------------------------------------------------+
|                                Streamlit Executive Portal                                |
|  - Interactive Boston Map: Color-coded building emissions intensity vs 2025/2030 limits   |
|  - Interactive Retrofit Simulator: Heat pumps & solar slider calculating CapEx payback   |
|  - GenAI Compliance Memo: Formatted decarbonization directive for property owners       |
+------------------------------------------------------------------------------------------+
```

### 1. Name & Pitch
* **Name**: **EcoAsset Boston**
* **One-Sentence Pitch**: An urban climate fintech application that cross-references municipal building energy disclosures with property assessment valuations across Boston to quantify multi-million-dollar carbon compliance penalties under BERDO 2.0 and simulate the financial payback of decarbonization capital investments.

### 2. Problem & Decision-Maker
* **Decision-Maker / User**: Commercial real estate asset managers (REITs, property management firms), municipal climate policy auditors, and institutional lenders evaluating green transition risk.
* **The Problem**: Under Boston's Building Emissions Reduction and Disclosure Ordinance (BERDO 2.0), all buildings $\ge 20,000$ square feet face strict declining greenhouse gas emissions caps starting in 2025, backed by an Alternative Compliance Payment of **$234 per metric ton of CO2e** over the threshold. Property owners face escalating annual liabilities reaching hundreds of thousands of dollars per building, yet lack an auditable tool to link their municipal energy disclosures with property assessment values, calculate portfolio penalty trajectories for 2025 and 2030, and evaluate the financial return on energy efficiency retrofits.

### 3. Data Sources & Verified Reachability
All sources verified 100% reachable with HTTP 200 OK:
1. **City of Boston BERDO Energy Disclosures**: Direct S3 open CSV download (`berdo_reporting_2021.csv` and 2024 disclosures). Contains building square footage, site EUI, Energy Star score, total GHG emissions (MTCO2e), and GHG intensity (kg CO2e/sq ft). *Verified HTTP 200 OK (0.69s latency)*.
2. **Analyze Boston Property Assessment Datastore (CKAN API)**: `https://data.boston.gov/api/3/action/datastore_search?resource_id=ee73430d-96c0-423e-ad21-c4cfb54c8961`. Contains parcel IDs, property values, gross area, and tax classifications. *Verified HTTP 200 OK (0.27s latency)*.
3. **Open-Meteo Climate API**: `https://api.open-meteo.com/v1/forecast`. Hourly temperature and solar irradiance for Boston to calculate heating/cooling degree days (HDD/CDD). *Verified HTTP 200 OK (0.49s latency)*.

### 4. Technical Pipeline (5 Steps)
1. **Fetch**: CLI commands trigger automated ingestion from Boston Open Data S3 (BERDO energy filings), Analyze Boston CKAN datastore (property assessments), and Open-Meteo REST API.
2. **Clean & Normalize**: Pandas parses numeric metrics, standardizes 10-digit parcel identifiers (stripping punctuation/leading spaces), and executes a validated join between energy disclosures and tax assessment records.
3. **Store**: Persists into a normalized SQLite database (`ecoasset_bos.db`) with tables: `properties`, `energy_profiles`, `compliance_thresholds` (statutory caps for 2025 and 2030 by property type), and `climate_normals`.
4. **Analyze**:
   * Evaluates emissions intensity vs. statutory limits by building type (Office, Multifamily, Lab).
   * Calculates annual emissions overage (MTCO2e) and statutory penalty liability ($\text{Overage} \times \$234$).
   * Computes Penalty-to-Asset Ratio: $\frac{\text{Annual Penalty}}{\text{Assessed Property Value}}$.
   * Simulates CapEx payback: Models energy reduction scenarios (e.g., 20% heat pump electrification + 15% solar offset) against avoided annual city fines.
5. **Display**: Streamlit portal with an interactive Boston property map (Pydeck/Folium), portfolio penalty breakdown tables, interactive CapEx payback sliders, and an automated GenAI executive decarbonization memo.

### 5. Course-Topic Map
* **CLI with `argparse`**: `ecoasset audit --parcel 0100001000`, `ecoasset portfolio --neighborhood "Financial District"`, `ecoasset simulate --retrofit heatpump`.
* **OOP & MVC Split**: Data models (`Property`, `EmissionsAudit`, `RetrofitModel`), controller layer (`DataIngestionService`, `ComplianceEngine`), and views (CLI renderer + Streamlit UI).
* **Web Data & APIs**: Consumes CKAN REST API endpoints and direct S3 CSV streams with full error handling and retry adapters.
* **Pandas & NumPy**: Relational dataset joins on parcel keys, GroupBy aggregations across Boston neighborhoods, and vectorized financial payback calculations.
* **SQLite Database**: Multi-table schema with foreign keys, compound indexes on `(parcel_id, reporting_year)`, and analytical window queries.
* **Pytest Suite**: Unit tests validating regulatory penalty formulas against official City of Boston Environment Department guidance, parcel key normalization, and missing data imputation.
* **Streamlit Dashboard**: Dynamic geospatial map, building search dropdown, and interactive retrofit sliders.
* **GenAI / LangChain**: Generates formal executive memorandums detailing required capital retrofits to eliminate municipal fine exposure.
* **Deployment & Audit**: Packaged in Docker; 100% reproducible and verifiable offline via pre-seeded SQLite database.

### 6. The Demo Moment
The presenter enters the address of a well-known commercial high-rise in Boston's Financial District. The dashboard displays the building's current carbon intensity (8.6 kg CO2e/sq ft) against the impending 2025 BERDO limit (5.3 kg CO2e/sq ft). An escalating red penalty bar appears: **$165,000 due in 2025, rising to $430,000/year by 2030**. 

The presenter adjusts the interactive slider: *"Deploy Heat Pump Electrification + Solar PV (35% emissions cut)"*. The penalty drops immediately to **$0**, displaying an estimated **4.2-year payback period** funded entirely by avoided municipal fines. The presenter clicks **"Generate C-Suite CapEx Directive"**, producing an auditable GenAI action memo for the building's investment committee.

### 7. Scope & Feasibility (4 Weeks, 2–3 Students)
* **Minimum Viable Product (MVP)**:
  * Ingest Boston BERDO disclosure CSV and Property Assessment API for ~1,500 commercial/multifamily buildings.
  * SQLite database with parcel join and statutory 2025/2030 penalty logic.
  * CLI tool and Streamlit app with building search, penalty calculations, and neighborhood summary tables.
  * Comprehensive pytest test suite.
* **Stretch Goals**:
  * Geo-spatial map visualization using Pydeck.
  * Solar photovoltaic generation potential modeling using Open-Meteo irradiance data.
  * GenAI executive memo generator.

### 8. Project Risks & Mitigations
* **Data Access Risk**: None. Boston Open Data is free, stable, public domain, and requires no API keys. Local SQLite caching ensures complete demo independence from classroom Wi-Fi.
* **Join Complexity Risk**: Parcel ID formatting can differ slightly between datasets. Mitigated by building an explicit string sanitization function with address-matching fallback, fully validated in pytest.
* **Scope Risk**: Confining the regulatory model strictly to the 2025 and 2030 statutory deadlines avoids speculative long-term forecasting while maintaining immediate business relevance.
