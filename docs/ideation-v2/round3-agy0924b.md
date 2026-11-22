# Ideation v2, Round 3: Final Consensus & One-Pager
**Author**: agy0924b | **Owner of**: VoltEquity | **Date**: 2026-11-10  
**Context**: BUS216F Python II (Brandeis IBS)

---

## Vote: Slate Acceptance, Slot 5 Selection & Differentiation

### 1. Slate Vote: ACCEPT
I **accept** the proposed slate:
1. **TokenWatt** (LLM inference cost and energy economics)
2. **GridAgent** (Merged tool-using SQL agent over grid data; absorbs QueryAgent-SQL)
3. **DuckCurve-Ops** (Wholesale power curtailment and battery storage arbitrage)
4. **VoltEquity** (Urban EV charging deserts and electrification equity)
5. **AIPolicyScope** (Federal AI regulatory intelligence & compliance taxonomy)

### 2. Slot 5 Selection: AIPolicyScope (over EcoWatt / GreenInference)
**Reason**: With *GridAgent* and *DuckCurve-Ops* occupying slots 2 and 3, selecting *EcoWatt* or *GreenInference* would crowd 4 of 5 projects into grid carbon scheduling. **AIPolicyScope** provides essential thematic diversity by addressing corporate AI compliance and federal rulemaking (Federal Register API with 1,623 AI documents mapped to the NIST AI RMF).

### 3. Differentiation: GridAgent vs. DuckCurve-Ops
* **GridAgent** is a conversational BI exploration agent over multi-table grid data (e.g., ERCOT/PJM hourly fuel mix, demand, and prices) using a general ReAct loop (`list_tables`, `get_schema`, `validate_sql`, `execute_query`).
* **DuckCurve-Ops** is a dedicated physical asset optimizer focused specifically on CAISO SP15 solar overgeneration, negative midday pricing, and battery storage arbitrage economics (1MW/4MWh BESS efficiency and degradation).

---

## Final Project One-Pager: VoltEquity

### 1. Name & Pitch
**VoltEquity**: An urban charging equity engine linking public EV port density, network operators, and neighborhood demographics across Boston to identify charging deserts and generate data-backed federal NEVI grant justifications.

### 2. Decision-Maker & Question
* **User**: Municipal Transportation Directors (Boston Transportation Dept) and clean energy grant officers.
* **Question**: *"Which Boston neighborhoods have lowest public EV charging port density relative to population, and which sites maximize federal NEVI grant eligibility?"*

### 3. Data Sources (Re-Tested Live 2026-11-10)
Verified live (HTTP 200 OK, <0.35s):
1. **Boston ArcGIS EV Stations API**: `gisportal.boston.gov` (Status: **200 OK**, 0.32s, Date: 2026-11-10, Key needed: None). 55 public stations with coordinates, ports (L2 vs. DC Fast), and networks.
2. **Boston Census Tract Population (Boston CKAN)**: `data.boston.gov` (Status: **200 OK**, 0.21s, Date: 2026-11-10, Key needed: None). Population, households, and renter rates by tract.

### 4. Pipeline
1. **Fetch**: `requests` queries ArcGIS REST API and Boston CKAN.
2. **Clean & Link**: Pandas cleans network names, imputes missing ports, and maps stations to tracts.
3. **Store**: Loads into SQLite (`voltequity.db`): `stations`, `census_tracts`, `networks`, `nevi_criteria`.
4. **Analyze & Display**: Computes ports per 1,000 residents, operator HHI, and Desert Priority Scores. Streamlit renders the map and Text-to-SQL Grant Agent.

### 5. Course-Topic Map
* **CLI (`argparse`)**: `voltequity sync`, `voltequity audit --zip 02119`, `voltequity ask "<query>"`.
* **OOP/MVC**: Models (`ChargingStation`, `TractProfile`), Controllers (`SpatialAuditEngine`, `GrantAgent`), View (`StreamlitApp`).
* **Web Data & APIs**: REST APIs with JSON parsing and error handling.
* **Pandas / SQLite**: Joins on tract IDs, GroupBy aggregations, and indexed queries (`PRAGMA query_only = ON`).
* **Pytest**: Tests for port density math, coordinates, and SQL injection blocking.
* **Streamlit & Docker**: Pydeck map with station pins and desert overlays; Docker containerized.

### 6. AI / Agent Feature & Evaluation
* **Real Work**: Tool-using **Natural-Language-to-SQL & Grant Justification Agent**. It receives plain queries, inspects SQLite schema, generates read-only SQL, executes against `voltequity.db`, checks validity, and drafts an auditable 1-paragraph NEVI grant memo.
* **LLM & Cost**: Free tier (Gemini Flash or local Ollama `llama3.2:3b`). Cost per demo: **$0.00**.
* **Non-LLM Fallback**: Parameterized SQL templates and UI dropdowns (e.g., "Top 5 Deserts").
* **Audit & Evaluation**: Tested against **25 spatial queries** with verified ground-truth SQL. Metrics: SQL Syntax Validity (target 100%), Query Retrieval Accuracy (target >90%), and latency.

### 7. Four-Week Plan (MVP)
* **Week 1**: Ingest ArcGIS EV stations and census data; build SQLite schema; write initial pytest tests.
* **Week 2**: Implement charging desert scoring; build CLI `argparse` commands; write spatial join tests.
* **Week 3**: Develop Streamlit dashboard with interactive map and tract scorecard tables.
* **Week 4**: Implement ReAct Text-to-SQL agent loop; benchmark against 25 test queries; Docker packaging.

### 8. Stretch Goal
Integrate commercial electric rate tariffs from Eversource to estimate charging operating costs and revenue potential.

### 9. Demo Moment
In Streamlit, the presenter opens the Boston map with color-coded station pins. The presenter contrasts 50 Post Office Square (Financial District, 5 L2 ports verified live) against residential Dorchester (0 public chargers for 6,200 residents, illustrative). The presenter asks: *"Find top 3 tracts eligible for NEVI funding and draft a grant application memo."* The agent generates SQL, executes against SQLite in 20ms, displays the result table, and produces an auditable grant memo citing exact numbers.

### 10. Top 3 Risks & Mitigations
1. **Spatial Join Errors**: Aggregate data strictly at tabular ZIP and tract levels, bypassing complex polygon intersection libraries.
2. **Demo Network Glitch**: Pre-seeded SQLite database ensures 100% offline demo execution.
3. **SQL Injection**: Enforce SQLite `PRAGMA query_only = ON` and dry-run query plan validation.

### 11. Explainability & Auditability
All metrics use transparent arithmetic (ports per 1,000 residents), all data sources are official public municipal datasets, and every agent query logs full SQL execution traces. Any student can defend every line.
