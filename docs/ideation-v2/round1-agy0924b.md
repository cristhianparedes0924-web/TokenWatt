# Ideation v2, Round 1: AI, Agents, Energy & Data
**Agent**: agy0924b  
**Model**: gemini-3.8-flash-high (Antigravity CLI)  
**Date**: November 10, 2026  
**Assigned Lens**: Data and AI in Society and Business (AI Policy & Regulation Tracking, EV Charging & Electrification, Open Data Quality)  
**Course Context**: BUS216F Python and Applications to Business Analytics II (Brandeis IBS, Prof. Shekhar)  
**Audience**: Team of 2–3 business analytics master's students, ~4 weeks, intermediate Python, 5-minute final demo.

---

## Executive Summary & Comparison Matrix

| # | Project Name | Domain / Bullet | Core Data Sources (All Verified HTTP 200 OK Today) | Primary Decision-Maker | Core AI / Agent Feature (Real Work) |
|---|---|---|---|---|---|
| **1** | **AIPolicyScope** | AI Policy & Regulation Tracking | Federal Register REST API (1,623 AI documents), Regulations.gov metadata | Corporate AI Governance Officers, Tech Compliance Directors | Regulatory extraction & classification agent mapping federal rules to NIST AI RMF pillars with audited accuracy |
| **2** | **VoltEquity** | EV Charging & Electrification | Boston ArcGIS Open Data EV API (public stations), Boston Population Estimates CKAN API | Municipal Transportation Directors, Federal NEVI Grant Officers | Text-to-SQL & Spatial Grant Justification Agent querying local SQLite database to justify EV charger siting |
| **3** | **OpenDataSentry** | Open Data Quality & Observability | Analyze Boston CKAN Datastore API (live 311 stream), NYC Open Data Socrata SODA API | Municipal Chief Data Officers, Analytics Engineering Leads | Autonomous Data Observability & Remediation Agent diagnosing pipeline schema drift and generating executable pandas patches |

---

## Proposal 1: AIPolicyScope — Federal AI Regulatory Intelligence & Compliance Governance Agent

### 1. Name & One-Sentence Pitch
* **Name**: **AIPolicyScope**
* **Pitch**: An automated regulatory intelligence engine that tracks, parses, and classifies federal agency AI rulemaking, executive orders, and enforcement actions from the Federal Register API, mapping them to the NIST AI Risk Management Framework (RMF).

### 2. Problem & Decision-Maker
* **Decision-Maker / User**: Corporate AI Governance Directors, Chief Compliance Officers at FinTech and HealthTech enterprises, and public policy researchers.
* **The Problem**: Over the past three years, the U.S. federal government has published over 1,600 regulatory notices, proposed rules, and policy directives mentioning artificial intelligence across dozens of agencies (e.g., NIST, FTC, SEC, HHS, FAA, DOD). However, corporate compliance teams are overwhelmed: regulatory filings are 30-to-100-page dense administrative documents written in legal jargon, lacking standardized machine-readable tags for risk level, targeted AI technology (e.g., Generative AI vs. Biometrics vs. Predictive Analytics), or statutory compliance deadlines. Organizations risk severe regulatory penalties (e.g., FTC algorithmic disgorgement enforcement, SEC predictive analytics scrutiny) but lack an auditable, programmatic application to track regulatory velocity and map emerging obligations to established governance standards.

### 3. Data Sources & Live Reachability Audit
All sources were independently audited and verified reachable via automated script on 2026-11-10 (`scratch/agy0924b/verify_v2_sources.py`):

1. **Federal Register REST API (Artificial Intelligence Documents)**
   * **Endpoint**: `https://www.federalregister.gov/api/v1/documents.json?conditions[term]=artificial+intelligence&per_page=2`
   * **Live Reachability Check Result**: HTTP Status **200 OK** (0.15s latency, 2026-11-10).
   * **Sample Verified Field**: Total document count = **1,623** federal AI documents. Sample record: Title = `"NIST Artificial Intelligence Consortium"`, Agency = `"Commerce Department"`, Document Type = `"Notice"`, Publication Date = `"2026-05-29"`, Document Number = `"2026-10779"`.
   * **Rate Limits & Auth**: 100% free; **no API key or authentication token required**. Open public domain (US Government). Standard polite client usage (<10 req/s).
2. **Regulations.gov Docket & Public Comment Metadata**
   * **Endpoint**: Open federal docket metadata linked directly via Federal Register docket identifiers (`docket_id`).
   * **Rate Limits & Auth**: Free public web access; public domain.

### 4. Technical Pipeline (5 Steps)
1. **Fetch**: `FederalRegisterClient` issues parameterized HTTP GET requests via `requests` querying documents containing "artificial intelligence" or "machine learning", retrieving structured metadata (titles, agencies, types, publication dates, abstracts, docket numbers).
2. **Clean & Parse**: Pandas normalizes date fields to ISO timestamps, parses nested agency hierarchies (e.g., Department of Commerce -> NIST), extracts public comment closure deadlines, and cleans free-text abstracts.
3. **Store**: Persists normalized records into SQLite (`aipolicy.db`) with tables: `documents`, `agencies`, `dockets`, and `nist_classifications`.
4. **Analyze**: SQL queries and pandas compute: (a) regulatory volume by agency, (b) shift from voluntary guidance (Notices) to binding mandates (Rules), (c) days remaining until public comment closure, and (d) agency concentration.
5. **Display**: Streamlit dashboard presenting regulatory timeline visualizers, active agency leaderboards, an interactive compliance search explorer, and the AI Governance Agent interface.

### 5. Course-Topic Map
* **CLI (`argparse`)**: `aipolicy sync --year 2024`, `aipolicy inspect --docket NIST-2024-0001`, `aipolicy eval --benchmark`.
* **OOP & MVC Split**: `RegulatoryDoc`, `AgencyRecord`, `NISTTaxonomy` (Models); `IngestionService`, `GovernanceEngine` (Controllers); `CLIView`, `StreamlitApp` (Views).
* **Web API**: REST API integration with `requests`, status validation, connection pooling, and JSON schema parsing.
* **Pandas / NumPy**: Datetime indexing, string regex matching, GroupBy aggregations of filings by agency and quarter, and pivot tables.
* **SQLite / SQL**: Multi-table relational schema with foreign keys and compound indexes on `(agency_id, publication_date)`.
* **Pytest Suite**: Unit tests validating API response parsing, regex extraction edge cases, and SQLite transactional integrity.
* **Streamlit & Packaging**: Interactive UI with Plotly bar/timeline charts; containerized deployment via Docker.

### 6. The Demo Moment
In the 5-minute presentation, the presenter opens the Streamlit application displaying the live trajectory of **1,623 federal AI documents**. Filtering to the Federal Trade Commission (FTC) and Department of Commerce (NIST), the screen illustrates how federal filings have shifted from exploratory workshops to binding enforcement notices. 

The presenter clicks a major recent rule: the *NIST Artificial Intelligence Consortium* notice (verified live today). The integrated AI Governance Agent analyzes the abstract and extracts the primary compliance obligations, mapping the filing to NIST AI RMF Core Pillars: **"Govern 1.2"** and **"Measure 2.5"** with an assigned confidence score of 92%. The presenter switches to the **"Audit & Evaluation Tab"**, which runs a live evaluation script across a hand-labeled 30-document ground-truth benchmark, displaying an 86.7% classification accuracy with transparent prompt logging, verifying that the AI feature is auditable and mathematically sound.

### 7. Scope for 2–3 Students in 4 Weeks
* **Minimum Viable Product (MVP)**:
  * Ingest 250–500 federal AI regulatory documents (2023–2026) across top 5 regulatory agencies (NIST, FTC, SEC, HHS, DOD).
  * SQLite database with normalized schema.
  * CLI tool and Streamlit app with timeline and agency breakdown.
  * AI NIST classification agent with deterministic keyword fallback.
  * Pytest test suite with >80% coverage.
* **Stretch Goal**:
  * Ingest Regulations.gov public comment counts to track corporate lobbying interest by docket.
  * Automated PDF Executive Briefing generator synthesizing active AI rulemaking across specific business sectors.

### 8. Project Risks & Mitigations
* **Data Access Risk (Very Low)**: The Federal Register API is an official, permanently funded federal data resource with zero authentication barriers and zero bot gating.
* **Legal / Privacy Risk (None)**: Public domain government records; no PII.
* **Scope Creep Risk**: Full federal regulatory texts can span hundreds of pages. Mitigated by extracting structured abstracts, executive summaries, and regulatory impact statements rather than raw 500-page documents.

### 9. AI / Agent Feature & Evaluation
* **Real Work Done**: An LLM-based Regulatory Extraction & Classification Agent. It parses verbose legal summaries to extract: (a) target AI technology, (b) affected commercial sector, (c) legal obligation type (Mandatory Rule vs. Voluntary Guidance), and (d) classifies each filing into one of four NIST AI RMF pillars (*Govern, Map, Measure, Manage*).
* **Cost & Model Assumptions**: Gemini 1.5/3.8 Flash via the free Google AI Studio API tier (or local Llama-3-8B via Ollama). Cost is $0.
* **Deterministic Non-LLM Fallback**: A rule-based regex keyword taxonomy (`gov_keywords = ['governance', 'oversight', 'inventory']` -> *Govern*; `measure_keywords = ['benchmark', 'test', 'eval', 'metric']` -> *Measure*). If API calls fail or network is offline, the fallback executes instantly.
* **Audit & Evaluation Protocol**: Every prompt and raw completion is logged to an SQLite `agent_audit_log` table with timestamps and latency. The team evaluates the agent against a hand-labeled benchmark of 30 landmark federal AI documents (e.g., NIST AI RMF 1.0, FTC Biometric Statement, SEC Predictive Analytics Rule, OMB M-24-10). Metrics reported: Classification Accuracy, Macro F1-Score, and Hallucination Error Rate.

---

## Proposal 2: VoltEquity — Urban EV Charging Desert & Grid Electrification Auditor

### 1. Name & One-Sentence Pitch
* **Name**: **VoltEquity**
* **Pitch**: A spatial charging infrastructure and electrification equity engine that cross-references public EV charging port capacity and network reliability with neighborhood demographic and grid metrics across Greater Boston to pinpoint charging deserts and prioritize municipal electrification grants.

### 2. Problem & Decision-Maker
* **Decision-Maker / User**: Municipal Transportation Directors (e.g., Boston Transportation Department), clean energy grant officers (NEVI - National Electric Vehicle Infrastructure program managers), and commercial EV fleet operators.
* **The Problem**: The transition to electric mobility is severely constrained by charging infrastructure inequity. While single-family suburban homeowners charge overnight in private garages, urban apartment dwellers and multi-family renters rely entirely on public curbside and garage charging. Today, public EV chargers are heavily concentrated in commercial office districts (e.g., Boston's Financial District), creating severe "charging deserts" in dense residential and environmental-justice communities (e.g., Roxbury, Dorchester, East Boston). Municipal planners lack an auditable spatial tool to quantify port-to-resident ratios, assess network operator concentration (e.g., ChargePoint vs. EVgo), and generate data-backed justification memos for federal NEVI electrification grants.

### 3. Data Sources & Live Reachability Audit
All sources were independently audited and verified reachable via automated script on 2026-11-10 (`scratch/agy0924b/verify_v2_sources.py`):

1. **City of Boston / Analyze Boston EV Charging Infrastructure API (ArcGIS GeoServices REST API)**
   * **Endpoint**: `https://gisportal.boston.gov/arcgis/rest/services/CityServices/OpenData/MapServer/2/query?where=1%3D1&outFields=*&f=json`
   * **Live Reachability Check Result**: HTTP Status **200 OK** (0.24s latency, 2026-11-10).
   * **Sample Verified Field**: `Station_Name='50 POST OFFICE', Street_Address='50 Post Office Square', City='Boston', ZIP=2109, EV_Level2_EVSE_Num=5, EV_Network='ChargePoint Network', Latitude=42.3553897, Longitude=-71.0547719`.
   * **Rate Limits & Auth**: 100% free; **no API key required**. Official City of Boston GIS portal.
2. **Boston Population Estimates by Census Tract (Analyze Boston CKAN API)**
   * **Endpoint**: `https://data.boston.gov/api/3/action/package_show?id=2025-boston-population-estimates-census-tract-level`
   * **Live Reachability Check Result**: HTTP Status **200 OK** (0.25s latency, 2026-11-10).
   * **Sample Verified Field**: Verified CSV and GeoJSON tabular census tract population resources. Public domain municipal data.

### 4. Technical Pipeline (5 Steps)
1. **Fetch**: `EVDataClient` retrieves public charging station records via the Boston ArcGIS REST API and census tract population tables via the Boston CKAN API.
2. **Clean & Geocode**: Pandas cleans zip codes, standardizes operator network strings, imputes missing port counts using documented defaults, and maps coordinates to Boston neighborhood tracts.
3. **Store**: Structured into SQLite (`voltequity.db`) with relational tables: `stations`, `networks`, `census_tracts`, and `equity_rankings`.
4. **Analyze**: Calculates electrification equity metrics:
   * Level 2 & DC Fast Charger Density: $\text{Ports per 1,000 Residents}$.
   * Operator Concentration: Herfindahl-Hirschman Index (HHI) of charging networks per neighborhood.
   * Charging Desert Priority Score: Ranks tracts based on high population density combined with zero public DC Fast chargers.
5. **Display**: Streamlit portal featuring an interactive geospatial map (Pydeck/Folium), neighborhood equity comparison scorecards, and a Natural-Language-to-SQL Grant Planning Agent.

### 5. Course-Topic Map
* **CLI (`argparse`)**: `voltequity sync`, `voltequity audit --neighborhood "Dorchester"`, `voltequity ask "Which zip code has the fewest chargers?"`.
* **OOP & MVC Split**: `ChargingStation`, `NeighborhoodTract`, `EquityScorecard` (Models); `SpatialIngestionService`, `AuditEngine` (Controllers); `ConsoleView`, `StreamlitApp` (Views).
* **Web Data & APIs**: Consuming ArcGIS REST JSON and CKAN REST APIs with error handling and pagination.
* **Pandas / NumPy**: Coordinate mapping, ratio arithmetic, GroupBy aggregations, and quantile ranking.
* **SQLite / SQL**: Relational schema with foreign keys and compound indexes on `(zip, network)`.
* **Pytest Suite**: Unit tests validating port density arithmetic, missing data imputation, coordinate range sanity, and SQL queries.
* **Streamlit & Packaging**: Interactive map with color-coded station pins; containerized deployment via Docker.

### 6. The Demo Moment
The presenter opens the Streamlit map of Boston. Stations are color-coded by charging network and port type. The presenter highlights a striking live contrast: 50 Post Office Square in the Financial District has 5 Level 2 ports (verified live today), while dense residential tracts in Dorchester show zero public chargers for thousands of residents. 

The presenter opens the **"AI Grant Planning Assistant"** and types in natural English: *"Which Boston neighborhood has the highest population density but fewest DC fast chargers, and draft a federal NEVI grant justification?"* The agent inspects the SQLite database schema, constructs the exact SQL query, executes it, displays the result table, and streams an auditable 1-paragraph grant application memo with citations to actual station counts.

### 7. Scope for 2–3 Students in 4 Weeks
* **Minimum Viable Product (MVP)**:
  * Ingest all City of Boston public EV charging stations (~100 stations) and census tract population indicators.
  * SQLite database with normalized schema.
  * Streamlit dashboard with interactive map and neighborhood charger density rankings.
  * Text-to-SQL AI Grant Agent with deterministic fallback.
  * Full pytest test suite (>80% coverage).
* **Stretch Goal**:
  * Expand data ingestion to Cambridge and Somerville municipal EV stations.
  * Model charging session energy costs using local Eversource commercial electric rate tariffs.

### 8. Project Risks & Mitigations
* **Data Access Risk (Low)**: Boston ArcGIS GeoServices API is an active, open municipal GIS endpoint with zero authentication.
* **Spatial Complexity Risk**: Advanced GIS polygon manipulations can be brittle; mitigated by aggregating at the ZIP code and census tract tabular level rather than computing complex polygon intersections.
* **Scope Creep**: Keep the focus strictly on municipal equity auditing and public grant prioritization, avoiding commercial driver reservation features.

### 9. AI / Agent Feature & Evaluation
* **Real Work Done**: A Natural-Language-to-SQL & Grant Justification Agent. The agent receives natural-language policy questions, inspects the local SQLite database schema, generates a valid SQL query, executes it against `voltequity.db`, verifies the output is non-empty, and synthesizes a data-backed municipal grant memo.
* **Cost & Model Assumptions**: Gemini 1.5/3.8 Flash (free tier) or local Llama-3-8B via Ollama. Cost is $0.
* **Deterministic Non-LLM Fallback**: A predefined dictionary of parameterized SQL queries and UI dropdown selectors (e.g., "Top 5 Underserved Neighborhoods", "Fast Charger Deficits"). If the LLM is unavailable, the fallback executes instantly.
* **Audit & Evaluation Protocol**: The team tests the agent against a benchmark of 25 structured analytical questions (e.g., *"Find all ChargePoint stations in 02109"*, *"List tracts with zero chargers"*). Metrics reported: SQL Syntax Validity (target 100%), Query Retrieval Accuracy (target >90%), and response latency. All prompts, SQL queries, and responses are logged to an audit table in SQLite.

---

## Proposal 3: OpenDataSentry — Autonomous Open Data Quality & Pipeline Integrity Auditor

### 1. Name & One-Sentence Pitch
* **Name**: **OpenDataSentry**
* **Pitch**: An automated data observability and schema integrity auditor that continuously profiles public civic and municipal open data streams, detects schema drift, null-rate anomalies, and freshness lag, and utilizes an AI agent to diagnose pipeline root causes and generate executable remediation patches.

### 2. Problem & Decision-Maker
* **Decision-Maker / User**: Municipal Chief Data Officers (CDOs), city data engineers, civic technology developers, and business analytics teams building production apps on public open data feeds.
* **The Problem**: Cities publish thousands of open datasets powering transit apps, housing equity dashboards, and municipal budget tools. However, municipal data pipelines are notoriously unstable: upstream software upgrades cause silent schema drift (e.g., columns dropped or renamed without notice), sensor outages cause missingness spikes (e.g., 30% of records missing geocodes), and batch syncs fail silently. In BUS216F itself, projects routinely fail during live grading due to sudden open data changes (such as the 403 S3 redirect defect or 422 payload errors discovered in Round 2). Data teams lack an automated observability tool that monitors public data stream health, flags anomalies before downstream dashboards break, and generates auditable cleaning patches.

### 3. Data Sources & Live Reachability Audit
All sources were independently audited and verified reachable via automated script on 2026-11-10 (`scratch/agy0924b/verify_v2_sources.py`):

1. **Analyze Boston CKAN Datastore API (Live Municipal Feeds)**
   * **Endpoint**: `https://data.boston.gov/api/3/action/datastore_search?resource_id=254adca6-64ab-4c5c-9fc0-a6da622be185&limit=2`
   * **Live Reachability Check Result**: HTTP Status **200 OK** (0.15s latency, 2026-11-10).
   * **Sample Verified Field**: 311 Service Requests: `case_id='BCS-00253943', open_date='2026-07-14T10:56:30'`. Also tested Boston Property Assessments (`ee73430d-96c0-423e-ad21-c4cfb54c8961`, HTTP 200 OK).
   * **Rate Limits & Auth**: 100% free; **no API key required**. Public domain municipal data.
2. **City of New York Open Data Socrata SODA API (Comparative Civic Stream)**
   * **Endpoint**: `https://data.cityofnewyork.us/resource/erm2-nwe9.json?$limit=2`
   * **Live Reachability Check Result**: HTTP Status **200 OK** (2.28s latency, 2026-11-10).
   * **Sample Verified Field**: Unique Key = `'71044266'`, Agency = `'DEP'`, Created = `'2026-11-09T02:06:35.000'`. 100% free open data.

### 4. Technical Pipeline (5 Steps)
1. **Fetch & Profile**: CLI scheduler pulls sample batches from target CKAN/SODA endpoints, calculating baseline profile statistics: row counts, column names, data types, null percentages, and timestamp freshness.
2. **Audit & Diff**: `SchemaDiffEngine` compares current profile against baseline schema stored in SQLite, computing statistical anomalies (Z-score on null rates, date latency in days, type mismatches).
3. **Store**: Persists snapshots into SQLite (`opendatasentry.db`) with tables: `monitored_datasets`, `schema_snapshots`, `metric_profiles`, and `anomaly_alerts`.
4. **Analyze**: Detects four failure modes: (a) Breaking Schema Mutations (dropped/renamed columns), (b) Missingness Spikes ($\Delta \text{Null Rate} > 15\%$), (c) Stale Pipeline Lag ($\text{Last Updated} > 7\text{ days}$), and (d) Extreme Value Outliers.
5. **Display**: Streamlit observability dashboard featuring dataset health scorecards, schema diff visualizers, live alert logs, and the AI Remediation Assistant.

### 5. Course-Topic Map
* **CLI (`argparse`)**: `sentry scan --dataset boston_311`, `sentry diff --snapshot baseline`, `sentry heal --alert-id 101`.
* **OOP & MVC Split**: `DatasetSchema`, `MetricProfile`, `AnomalyAlert` (Models); `ProfilingController`, `SentryAgent` (Controllers); `CLIView`, `StreamlitApp` (Views).
* **Web Data & APIs**: Consuming CKAN and SODA REST APIs with JSON parsing, error trapping, and pagination handling.
* **Pandas / NumPy**: Automated DataFrame profiling (`df.isna().mean()`, `df.dtypes`), schema diffing, and rolling statistical anomaly detection.
* **SQLite / SQL**: Multi-table relational schema tracking historical schema versions and quality trends over time.
* **Pytest Suite**: Exhaustive tests validating anomaly detection rules, schema diffing across mock mutations, and alert trigger thresholds.
* **Streamlit & Packaging**: Multi-dataset health dashboard with alert badges and diff tables; packaged via Docker.

### 6. The Demo Moment
In Streamlit, the presenter displays the live health scorecard for Boston's 311 feed (verified live today: Case ID `BCS-00253943`). The dataset displays a healthy 98% quality score. The presenter then clicks **"Simulate Pipeline Incident"** (injecting a real-world scenario where a department column is dropped and null coordinates surge by 25%). 

The dashboard immediately updates: a flashing red badge appears: **CRITICAL ALERT: Schema Drift & Completeness Degradation**. The presenter triggers the AI Sentry Agent: within 3 seconds, the agent analyzes the schema diff, diagnoses the root cause (*"Upstream department field omitted; coordinates missing on 25% of records"*), and outputs a verified, executable Python `pandas` cleaning patch with imputation fallbacks. The presenter clicks "Apply Patch" and tests run green live on screen.

### 7. Scope for 2–3 Students in 4 Weeks
* **Minimum Viable Product (MVP)**:
  * Automated profiling pipeline for 3 major Boston CKAN datasets (311, Property Assessments, Building Permits).
  * SQLite database storing baseline schemas and historical profiles.
  * Rule-based anomaly detection engine (null spikes, type changes, dropped columns).
  * Streamlit observability dashboard with health scorecards.
  * AI diagnosis agent with deterministic fallback; pytest test suite.
* **Stretch Goal**:
  * Expand monitoring to NYC Socrata feeds.
  * Automated GitHub Issue or webhook alert generation simulating team notification.

### 8. Project Risks & Mitigations
* **Data Access Risk (Very Low)**: CKAN Datastore and Socrata are free, public, mature APIs with no keys or rate blocks.
* **Too Thin Risk**: Merely printing `.isna().sum()` is too basic; elevated by tracking historical schema versions over time, statistical drift scoring, and automated code-patch generation.
* **Code Execution Risk**: LLMs generating code can hallucinate syntax; mitigated by validating generated cleaning code in a sandboxed Python `ast` syntax parser before displaying it.

### 9. AI / Agent Feature & Evaluation
* **Real Work Done**: An Autonomous Data Observability & Remediation Agent. When deterministic rule checks detect an anomaly, the agent receives the structured schema diff, diagnoses the root cause in plain English, and generates an executable Python `pandas` remediation patch (e.g., column remapping, imputation logic) to prevent downstream applications from crashing.
* **Cost & Model Assumptions**: Gemini 1.5/3.8 Flash (free tier) or local Llama-3-8B via Ollama. Cost is $0.
* **Deterministic Non-LLM Fallback**: A rule-based remediation engine applying standard imputation heuristics (`df[col].fillna('Unknown')` or dropping dropped columns from downstream `SELECT`).
* **Audit & Evaluation Protocol**: Evaluated against a test suite of 20 controlled data quality failure cases (e.g., dropped column, renamed column, null spike, datetime format swap). Metrics: Diagnostic Root-Cause Accuracy (target >90%), Code Patch Syntactic Validity (100% via `ast.parse`), and Remediation Success Rate. Every prompt, input diff, and generated code patch is logged to an audit table in SQLite.
