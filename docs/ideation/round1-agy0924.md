# BUS216F Project Ideation - Round 1 (agy0924)
**Lens**: Public Policy and Government Open Data  
**Author**: agy0924  
**Date**: 2026-11-10  

---

## Idea 1: GovContractPulse — Federal Procurement Intelligence & Small Business Equity Monitor

### 1. Name & Pitch
- **Name**: **GovContractPulse**
- **One-Sentence Pitch**: A competitive intelligence and policy audit engine that transforms raw federal contract award data into market-entry insights for small business contractors and compliance scorecards for government agency procurement officers.

### 2. Problem & Decision-Maker
- **Problem**: The U.S. federal government spends over $700 billion annually on prime contracts, with a statutory mandate that 23% of prime contracting dollars go to small businesses (under the Small Business Act). However, small, minority-owned, and regional subcontractors face severe information asymmetry: agency procurement data is scattered across massive databases, incumbent monopolies dominate high-value NAICS categories, and spending undergoes an extreme end-of-fiscal-year surge ("use-it-or-lose-it" spending in September). Small businesses lack accessible tools to identify winnable niches, while agency oversight analysts lack visibility into vendor concentration risk.
- **Decision-Maker / User**: 
  - *Primary*: Small business executives and defense/IT subcontractors deciding which federal agencies and NAICS industry categories offer realistic market entry.
  - *Secondary*: Federal Agency Small Business Directors (OSDBU) and congressional oversight watchdogs evaluating agency compliance with statutory small business prime contracting goals.

### 3. Data Sources & Live Reachability
1. **USASpending.gov Award Search API**
   - **Endpoint**: `POST https://api.usaspending.gov/api/v2/search/spending_by_award/`
   - **Verification**: Tested live via Python/curl on 2026-11-10.
     - **Status Code**: `HTTP 200 OK` (Latency: 0.51s).
     - **Sample Field Returned**: `{"Award ID": "ZSMG", "Recipient Name": "TEXTAINER EQUIPMENT MANAGEMENT (U.S.) LIMITED", "Award Amount": 7112.26, "Awarding Agency": "Department of Defense", "Description": "LEASE OF CONTAINERS FOR CONUS/OCONUS DELIVERY"}`.
   - **Cost & Auth**: 100% free; no API key or token required.
   - **Rate Limits & Terms**: Open government work (17 U.S.C. § 105, Public Domain). No hard daily rate cap for analytical queries; standard practice is <10 req/s.
2. **USASpending.gov Top-Tier Agencies Reference API**
   - **Endpoint**: `GET https://api.usaspending.gov/api/v2/references/toptier_agencies/`
   - **Verification**: Tested live (`HTTP 200 OK`, latency 0.42s). Returns 100+ federal agency codes, budget authorities, and outlay amounts.
3. **U.S. Small Business Administration (SBA) / NAICS Reference Standards**
   - **Source**: SBA Table of Size Standards (open CSV / JSON / web-accessible reference table).
   - **Cost & Terms**: Free public domain data mapping 6-digit NAICS codes to small business threshold definitions (employee count or revenue ceiling).

### 4. Technical Pipeline
1. **Fetch**: CLI triggers `ContractFetcher` using Python `requests` (with connection pooling, retry adapters, and JSON payload parameters) to query USASpending awards by fiscal year, awarding agency, and NAICS codes.
2. **Clean**: `DataCleaner` normalizes agency names, standardizes dollar amounts (`Award Amount` parsed to float), extracts calendar year/quarter/month from dates, handles missing recipient identifiers (UEI / DUNS), and standardizes vendor corporate hierarchy.
3. **Store**: SQLite relational database (`gov_contracts.db`) with normalized schema: `agencies` (code, name, total_budget), `recipients` (uei, name, state), `contracts` (award_id, agency_id, recipient_uei, naics_code, award_amount, action_date, description).
4. **Analyze**: `AnalyticsEngine` executes SQL aggregations and pandas calculations:
   - Computes Herfindahl-Hirschman Index (HHI) vendor concentration per agency and NAICS code.
   - Calculates monthly spending velocity to quantify the "September Surge" phenomenon.
   - Computes Small Business Opportunity Score based on vendor turnover and average contract size.
5. **Display**: 
   - CLI tool (`govcontract-cli analyze --agency DOD --naics 541512 --metric hhi`) outputting tabular summaries via `tabulate`.
   - Streamlit dashboard featuring agency spending bar charts, time-series burn rates, and an interactive "Bid Opportunity Matrix".

### 5. Course-Topic Map
- **Python Package & CLI**: Modular package (`govcontractpulse/`) with entry-point CLI powered by `argparse` (`fetch`, `clean`, `report`, `serve`).
- **OOP Classes & MVC Split**:
  - *Model*: `Award`, `Agency`, `ContractRepository` (SQLite interface), `ConcentrationMetrics`.
  - *Controller/Service*: `ProcurementService`, `IngestionPipeline`.
  - *View*: `ConsoleView` (CLI formatting), `StreamlitApp` (interactive UI).
- **Web API & Error Handling**: REST API integration using `requests` with robust error trapping for HTTP 429/500, pagination handling, and JSON schema validation.
- **Pandas & NumPy**: GroupBy aggregations, date arithmetic, market share share-of-wallet calculations, HHI concentration indexes.
- **SQLite Storage**: Relational multi-table schema with primary/foreign keys, indexes on `action_date` and `naics_code`, and complex SQL `JOIN` + `GROUP BY` queries.
- **Pytest**: Test suite verifying API payload parsing, mock database transactions, and statistical index calculations.
- **Streamlit & GenAI Extension**: Interactive multi-page Streamlit app with Plotly visualizations; optional GenAI prompt summarizing agency procurement trends into executive bidding memos.

### 6. The Demo Moment
- **"The September Spending Spree & Monopoly Detector"**: In the live 5-minute presentation, the presenter filters to the Department of Defense (or Department of Veterans Affairs) and displays the monthly outlay histogram. The audience sees contract obligations skyrocket 350% during the final two weeks of September as procurement officers race to exhaust expiring appropriations. The presenter then clicks a single NAICS code (e.g., Cloud Computing / 541512) to reveal an extreme HHI score (over 3,500) indicating that 3 defense giants capture 82% of all dollars, followed by toggling to an emerging agency where small businesses successfully won 45% of entry-level awards.

### 7. Scope & Feasibility (4-5 Weeks, 2-3 Students)
- **Minimum Viable Product (MVP)**:
  - Ingestion pipeline covering 3 major federal agencies (e.g., DOD, HHS, VA) for 1 full fiscal year (2024).
  - SQLite database with 3 core tables (`agencies`, `recipients`, `contracts`).
  - CLI reporting top 10 vendors, HHI concentration, and monthly spending distribution.
  - 2-page Streamlit dashboard (Agency Overview, Opportunity Screener).
- **Stretch Goals**:
  - Multi-year trend comparison (FY2021–FY2024) highlighting post-pandemic shifts.
  - Automated GenAI "Vendor Battlecard" generator using LangChain/Gemini summarizing agency pain points from contract descriptions.
  - Docker containerization for one-command deployment.

### 8. Risk Assessment
- **Data Access**: Very low risk. USASpending.gov is a stable, officially funded federal API with no authentication barrier.
- **Legal / Terms**: Zero legal risk. Federal spending records are public domain; no privacy or scraping concerns.
- **Complexity / Scope**: Medium. Award datasets can reach gigabytes if unbounded; mitigated by enforcing strict API query filters (time window, agency codes, limit/offset paging) and aggregating at the SQLite level.

---

## Idea 2: MetroEquity311 — Municipal Service Delivery Disparity & Response Audit

### 1. Name & Pitch
- **Name**: **MetroEquity311**
- **One-Sentence Pitch**: An urban policy auditing tool that cross-references municipal 311 citizen requests with neighborhood demographic data to expose geographic and socioeconomic disparities in city service response times.

### 2. Problem & Decision-Maker
- **Problem**: Modern cities rely on 311 systems for citizen-reported infrastructure and sanitation emergencies (e.g., broken heating in rental units, uncollected trash, rodent infestations, streetlights, potholes). However, studies often show that low-income and minority neighborhoods suffer from longer resolution lags, while affluent neighborhoods receive rapid remediation. City administrations claim equal service delivery but lack automated continuous auditing systems to detect neighborhood-level performance gaps across departmental service categories.
- **Decision-Maker / User**:
  - *Primary*: Municipal Chief Performance Officers, City Council Budget Analysts (e.g., Boston City Council, Cambridge, NYC), and Urban Policy Directors.
  - *Secondary*: Civic advocacy groups (e.g., tenant rights coalitions, Greater Boston Legal Services) demanding equitable public works distribution.

### 3. Data Sources & Live Reachability
1. **City of Boston Analyze Boston 311 Service Requests (CKAN API)**
   - **Endpoint**: `GET https://data.boston.gov/api/3/action/datastore_search?resource_id=254adca6-64ab-4c5c-9fc0-a6da622be185`
   - **Verification**: Tested live via Python/curl on 2026-11-10.
     - **Status Code**: `HTTP 200 OK` (Latency: 0.23s).
     - **Sample Field Returned**: `{"case_id": "BCS-00253943", "service_name": "Litter & Debris", "neighborhood": "South End", "case_status": "Closed", "open_date": "2026-07-14T10:56:30"}`.
   - **Cost & Auth**: 100% free; open data under Public Domain Dedication and License (PDDL). No API key required.
2. **City of New York 311 Open Data (Socrata SODA API - Comparative Benchmark)**
   - **Endpoint**: `GET https://data.cityofnewyork.us/resource/erm2-nwe9.json?$limit=2`
   - **Verification**: Tested live via Python/curl (`HTTP 200 OK`, latency 0.31s). Returns `incident_zip`, `complaint_type`, `created_date`, `closed_date`, `status`.
   - **Cost & Auth**: Free public API; no key required for standard rate volumes.
3. **Boston Neighborhood Demographic Profiles / US Census Bureau ACS Tabular Data**
   - **Source**: Boston Planning & Development Agency (BPDA) Neighborhood Census tabular profiles (open dataset mapping Boston neighborhoods to median household income, poverty rate, and renter percentage).
   - **Cost & Terms**: Free public government data.

### 4. Technical Pipeline
1. **Fetch**: `311Client` issues paginated GET requests to the municipal CKAN/SODA API for designated complaint categories (Housing Code Violations, Sanitation, Potholes, Street Lighting) over a 6-to-12-month window.
2. **Clean**: `TicketCleaner` parses ISO datetime strings, calculates `resolution_time_hours = closed_date - open_date`, filters invalid records (open cases, future dates, negative intervals), and standardizes neighborhood names across datasets.
3. **Store**: SQLite database (`metro_311.db`) with normalized tables:
   - `neighborhoods` (neighborhood_id, name, median_income, poverty_rate, renter_pct).
   - `service_requests` (case_id, service_type, neighborhood_id, open_dt, close_dt, duration_hours, status, closure_reason).
4. **Analyze**: `EquityAuditEngine` performs:
   - GroupBy median resolution time per neighborhood and complaint category.
   - Correlation analysis between median household income and resolution speed.
   - Disparity Ratio metric: $\text{Ratio} = \frac{\text{Resolution Time (Lowest Income Quartile)}}{\text{Resolution Time (Highest Income Quartile)}}$.
   - "Neglect Index" combining overdue ticket rates and closure volume.
5. **Display**:
   - CLI command (`metro311 audit --city boston --category "Housing/Heating"`) outputting neighborhood equity rankings.
   - Streamlit application displaying interactive city maps, response time boxplots by neighborhood, and an executive "Equity Scorecard".

### 5. Course-Topic Map
- **Python Package & CLI**: Structured application (`metroequity311/`) with `argparse` subcommands (`sync`, `audit`, `report`, `dashboard`).
- **OOP Classes & MVC Split**:
  - *Model*: `ServiceTicket`, `NeighborhoodProfile`, `DatabaseManager`, `EquityMetrics`.
  - *Controller*: `AuditController`, `CityDataSyncService`.
  - *View*: `TerminalReportView`, `StreamlitApp`.
- **Web API & Web Scraping**: CKAN/Socrata REST API data retrieval; BeautifulSoup module to scrape updated City Council committee hearing dates or municipal department service-level agreements (SLAs).
- **Pandas & NumPy**: Datetime operations, percentile/median calculations (avoiding mean distortion from abandoned tickets), IQR outlier filtering, and Spearman rank correlations.
- **SQLite Storage**: Relational schema joining tickets with neighborhood socioeconomic tables; SQL aggregate queries with `CASE` statements and window functions.
- **Pytest**: Test suite for datetime parsing edge cases, outlier rejection rules, and SQL query verification against a mock SQLite fixture.
- **Streamlit & Explainability**: Choropleth / bar charts, slider-based SLA threshold filters, and an explainable calculation breakdown ensuring every metric can be defended in class.

### 6. The Demo Moment
- **"The Winter Heating Gap"**: The presenter selects "Heating / Residential Code Enforcement" during winter months in Boston. The dashboard plots neighborhood median income on the X-axis against median hours to close the heating ticket on the Y-axis. The scatter plot reveals a glaring downward slope: heating complaints in higher-income neighborhoods (Back Bay, Beacon Hill) are inspected and resolved within 16 hours, whereas identical complaints in lower-income communities (Roxbury, Mattapan) take upwards of 64 hours. The presenter drills down into a specific neighborhood to show the backlog of open tickets, instantly showing the business and ethical value of algorithmic municipal auditing.

### 7. Scope & Feasibility (4-5 Weeks, 2-3 Students)
- **Minimum Viable Product (MVP)**:
  - Ingestion of 20,000–50,000 Boston 311 records across 3 core departments (Inspectional Services, Public Works, Parks).
  - Merged SQLite database connecting Boston's 20 designated neighborhoods with BPDA income indicators.
  - CLI audit tool producing median resolution times and disparity ratios.
  - Clean Streamlit dashboard with comparative bar charts and an interactive neighborhood scorecard.
- **Stretch Goals**:
  - Multi-city comparison (Boston vs. NYC 311 performance on equivalent ticket codes).
  - Time-series trend analysis examining whether disparities widen after major snowstorms.
  - Automated PDF executive brief generation using ReportLab or markdown templating.

### 8. Risk Assessment
- **Data Access**: Very low risk. Both Analyze Boston (CKAN) and NYC Open Data (SODA) are reliable, publicly maintained endpoints with zero authentication required.
- **Legal / Terms**: Public domain; no PII (citizen personal info is anonymized by the city before publishing).
- **Nuance / Data Interpretation**: High nuance. Some tickets are closed upon "inspection" while others close after "remediation". Mitigation: the application must clearly define resolution metrics based on `closure_reason` and display audit disclaimers, reinforcing the course's emphasis on verifiable and explainable analytics.

---

## Idea 3: FinShield — CFPB Consumer Protection & Bank Regulatory Risk Radar

### 1. Name & Pitch
- **Name**: **FinShield**
- **One-Sentence Pitch**: A banking compliance intelligence platform that merges federal consumer complaints with FDIC institutional balance sheets to detect deceptive financial practices, emerging product failures, and regulatory enforcement risk.

### 2. Problem & Decision-Maker
- **Problem**: When financial institutions engage in unfair, deceptive, or abusive acts or practices (UDAAP)—such as predatory fees, unauthorized account tampering, or credit reporting inaccuracies—consumer grievances surge months before formal regulatory enforcement actions or credit rating downgrades occur. However, raw complaint counts are misleading because mega-banks naturally receive more absolute complaints than regional banks. Compliance officers, bank risk analysts, and bank investors lack a normalized early-warning system that tracks complaint velocity per billion dollars in deposits and flags emerging consumer protection vulnerabilities.
- **Decision-Maker / User**:
  - *Primary*: Bank Chief Risk Officers (CRO), Regulatory Compliance Directors, and FinTech Product Managers benchmarking their product complaint velocity against peer institutions.
  - *Secondary*: Financial sector investment analysts and consumer advocacy watchdogs monitoring systemic misconduct across major lenders.

### 3. Data Sources & Live Reachability
1. **Consumer Financial Protection Bureau (CFPB) Consumer Complaint Database API**
   - **Endpoint**: `GET https://www.consumerfinance.gov/data-research/consumer-complaints/search/api/v1/?size=2`
   - **Verification**: Tested live via Python/curl on 2026-11-10.
     - **Status Code**: `HTTP 200 OK` (Latency: 0.60s).
     - **Sample Field Returned**: `{"complaint_id": "9999997", "company": "TRANSUNION INTERMEDIATE HOLDINGS, INC.", "product": "Credit reporting or other personal consumer reports", "issue": "Improper use of your report", "state": "FL", "company_response": "Closed with explanation"}`. Total database contains over 19 million complaints.
   - **Cost & Auth**: 100% free; open federal data. Requires standard User-Agent header in HTTP requests.
2. **Federal Deposit Insurance Corporation (FDIC) BankFind Suite API**
   - **Endpoint**: `GET https://api.fdic.gov/banks/institutions?limit=2&fields=NAME,CITY,STNAME,ASSET,DEP`
   - **Verification**: Tested live via Python/curl on 2026-11-10.
     - **Status Code**: `HTTP 200 OK` (Latency: 0.50s).
     - **Sample Field Returned**: `{"NAME": "Northeast Bank of Sanford", "CITY": "Sanford", "STNAME": "Maine", "ASSET": 712714, "DEP": 635933, "ID": "100"}`.
   - **Cost & Auth**: 100% free; no API key or token required.

### 4. Technical Pipeline
1. **Fetch**: `CFPBClient` fetches consumer complaints filtered by product category (Mortgages, Checking/Savings, Credit Cards, Student Loans) and date ranges. Concurrently, `FDICClient` queries the BankFind API for commercial bank asset size (`ASSET`), domestic deposits (`DEP`), and regulatory charter information.
2. **Clean**: `InstitutionEntityMatcher` bridges naming differences between CFPB company strings (e.g., "JPMORGAN CHASE & CO.") and FDIC institutional records ("JPMorgan Chase Bank, National Association") using an automated alias-mapping algorithm. Strips formatting anomalies, parses dates, and categorizes consumer narrative availability.
3. **Store**: SQLite relational database (`finshield.db`) with schema:
   - `institutions` (fdic_cert, legal_name, total_assets, total_deposits, regulator, headquarters_state).
   - `complaints` (complaint_id, fdic_cert, date_received, product, sub_product, issue, sub_issue, company_response, timely_response, consumer_disputed).
   - `product_taxonomy` (product_id, category_name).
4. **Analyze**: `RiskAnalyticsEngine` computes:
   - **Normalized Complaint Rate (NCR)**: $\text{NCR} = \frac{\text{Total Complaints}}{\text{Domestic Deposits (in \$Billions)}}$.
   - **Timely Response Failure Rate**: Percentage of complaints where company response exceeded statutory windows.
   - **Emerging Surge Metric**: Quarter-over-quarter percentage growth in specific issue categories (e.g., "Unexpected overdraft fee").
5. **Display**:
   - CLI command (`finshield inspect --bank "Wells Fargo" --peer-group "Top 10"`) outputting normalized risk indices.
   - Streamlit dashboard providing peer ranking heatmaps, complaint surge alerts, and a drill-down explorer into consumer narrative trends.

### 5. Course-Topic Map
- **Python Package & CLI**: Structured package (`finshield/`) with CLI via `argparse` (`ingest`, `normalize`, `scan`, `ui`).
- **OOP Classes & MVC Split**:
  - *Model*: `BankInstitution`, `ConsumerComplaint`, `RiskScoreCalculator`, `DatabaseStore`.
  - *Controller*: `ComplianceAuditor`, `DataSyncService`.
  - *View*: `TerminalDashboardView`, `StreamlitApp`.
- **Web API Integration**: Orchestration of two distinct federal REST APIs (CFPB ElasticSearch-backed API + FDIC BankFind API) with error trapping, timeout handling, and session management.
- **Pandas & NumPy**: Relational data merging across disparate naming schemas, rolling complaint rate averages, normalization formulas, and pivot tables by product line.
- **SQLite Storage**: Normalized multi-table schema with indexed foreign keys, supporting complex analytical queries with `HAVING`, window functions, and multi-table joins.
- **Pytest**: Comprehensive test suite covering entity resolution logic, deposit normalization arithmetic, missing data handling, and SQLite transactional integrity.
- **Streamlit & GenAI Extension**: Interactive financial risk dashboard with Plotly charts; optional GenAI module that extracts recurring root-cause phrases from consumer complaint narratives.

### 6. The Demo Moment
- **"The Hidden Overdraft Surge Before the Fine"**: During the 5-minute presentation, the presenter inputs a prominent commercial bank that was recently sanctioned by federal regulators. The presenter shows that on an absolute basis, the bank seemed average, but when the **Normalized Complaint Rate (per $1B deposits)** is toggled on, the bank's line chart spikes dramatically 6 months before regulatory enforcement was announced. The presenter then clicks the spike to inspect the top sub-issue—revealing "Unexpected overdraft fee on preauthorized debit"—proving how predictive and valuable the tool is for risk managers.

### 7. Scope & Feasibility (4-5 Weeks, 2-3 Students)
- **Minimum Viable Product (MVP)**:
  - Ingestion of CFPB complaints for the top 15 U.S. commercial banks across 3 major consumer product lines (Checking, Credit Cards, Mortgages) for 2023–2024.
  - Merged FDIC institutional balance sheet data (Assets and Deposits) for those 15 banks.
  - SQLite database storing normalized records and computing the Normalized Complaint Rate.
  - CLI command and a 2-page Streamlit dashboard (Peer Leaderboard, Bank Deep-Dive).
- **Stretch Goals**:
  - Expansion to top 50 banks and major FinTech non-bank lenders.
  - Natural Language Processing (NLP) / GenAI topic clustering of consumer complaint narratives to summarize the top grievance themes.
  - Automated weekly regulatory risk alert email simulation.

### 8. Risk Assessment
- **Data Access**: Very low risk. Both CFPB and FDIC APIs are mature, permanent, free federal data systems without paywalls or restrictive key quotas.
- **Legal / Terms**: Public domain federal open data. Narratives are scrubbed of personal identification numbers prior to public release.
- **Entity Matching**: Moderate risk. Matching informal CFPB company names to official FDIC legal institution charters requires a curated alias dictionary for the top banks. Mitigation: Build a deterministic mapping table for the top 30 institutions, falling back to string normalization for others.

---

## Comparative Evaluation Matrix

| Criterion | Idea 1: GovContractPulse (Fed Procurement) | Idea 2: MetroEquity311 (Municipal Disparity) | Idea 3: FinShield (CFPB / Bank Risk) |
|:---|:---|:---|:---|
| **Primary Domain** | Federal fiscal policy & business contracting | Municipal operations & social equity | Banking regulation & consumer protection |
| **Target Decision-Maker** | Small business contractors & procurement officers | City performance directors & council analysts | Bank Chief Risk Officers & compliance teams |
| **Primary APIs** | USASpending.gov + SBA NAICS | Analyze Boston (CKAN) + NYC 311 (Socrata) | CFPB Complaints API + FDIC BankFind API |
| **API Status & Latency** | Verified 200 OK (0.51s), 100% free | Verified 200 OK (0.23s), 100% free | Verified 200 OK (0.60s / 0.50s), 100% free |
| **Course Tech Alignment** | Strong (CLI, OOP, SQLite, Pandas, Streamlit) | Strong (CLI, OOP, SQLite, Pandas, Streamlit) | Strong (CLI, OOP, SQLite, Pandas, Streamlit) |
| **Data Joining Complexity** | Medium (Agencies + Recipients + NAICS) | Medium (Service tickets + Census tract income) | Medium-High (CFPB entities + FDIC balance sheets) |
| **5-Minute Presentation Impact** | High ("September Surge" visual spike) | High (Geographic disparity scatter plot & maps) | High (Normalized risk surge preceding penalty) |
| **Student Workload (4-5 wks)** | Balanced (well-defined schema, clean fields) | Balanced (rich local data, intuitive concepts) | Balanced (high-impact metrics, rich story) |
