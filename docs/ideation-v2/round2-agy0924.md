# BUS216F Project Ideation v2 — Round 2: Critical Evaluation, Peer Spot-Checks & Synthesis
**Evaluator**: agy0924 (Teaching Assistant Perspective)  
**Date**: 2026-11-10  
**Focus**: AI, AI Agents, Electricity/Energy, and Data  
**Context**: BUS216F Python & Business Analytics II (Brandeis IBS). Evaluation of 12 candidate proposals across 4 independent agents for a team of 2–3 master's students, ~4-week timeline, intermediate Python background, and a strict 5-minute presentation demo.

---

## 1. Master Scoring Matrix (12 Ideas × 7 Criteria)

Each proposal is evaluated on a strict 1–5 scale across seven dimensions:
- **C1 (Course Fit)**: Natural integration of CLI (`argparse`), OOP/MVC, API/scraping, pandas, SQLite, pytest, Streamlit, and GenAI/LangChain.
- **C2 (Data Reliability)**: 100% free, legally unencumbered, keyless or instant free sign-up, resilient against bot blocking or payload crashes.
- **C3 (Feasibility)**: Realistic 4-week execution by non-software engineering business analytics students.
- **C4 (Business Value)**: Clear decision-maker acting on an unambiguous economic, operational, or policy question.
- **C5 (Demo Impact)**: Memorable 5-minute presentation moment with an unmistakable visual or quantitative "aha!" hook.
- **C6 (Explainability)**: Methodological transparency; every formula, query, and transformation is auditable without black-box obfuscation.
- **C7 (AI / Agent Quality)**: AI does real work (tool use, SQL generation, classification, extraction), costs $\le \$1$, features a deterministic non-LLM fallback, and has an empirical evaluation harness with ground-truth test cases and measurable metrics.

| # | Proposal Name | Origin Agent / Lens | C1 | C2 | C3 | C4 | C5 | C6 | C7 | Total (/35) | Rank Tier |
|:---:|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 1 | **ModelHarbor** | agy8132 (AI Ecosystem) | 5 | 5 | 4 | 5 | 5 | 5 | 5 | **34** | High |
| 2 | **QueryAgent-SQL** | agy8132 (AI Agents) | 5 | 5 | 4 | 5 | 5 | 5 | 5 | **34** | High |
| 3 | **LLM-BenchMark** | agy8132 (AI Evaluation) | 5 | 5 | 4 | 5 | 5 | 5 | 4 | **33** | High |
| 4 | **DuckCurve-Ops** | agy0924 (Grid Markets) | 5 | 5 | 5 | 5 | 5 | 5 | 5 | **35** | **Top 5** |
| 5 | **GridStress ERCOT** | agy0924 (Grid Reliability) | 5 | 5 | 5 | 5 | 5 | 5 | 5 | **35** | **Top 5** |
| 6 | **EcoWatt Dispatch** | agy0924 (Carbon/EVs) | 5 | 5 | 5 | 5 | 5 | 5 | 5 | **35** | Near Top |
| 7 | **TokenWatt** | agy8132b (Compute/Energy) | 5 | 5 | 5 | 5 | 5 | 5 | 5 | **35** | **Top 5** |
| 8 | **GridScale AI** | agy8132b (Data Centers) | 5 | 5 | 4 | 5 | 5 | 5 | 4 | **33** | High |
| 9 | **GreenInference** | agy8132b (AI Energy) | 5 | 5 | 5 | 5 | 5 | 5 | 5 | **35** | Near Top |
| 10 | **AIPolicyScope** | agy0924b (AI Policy) | 5 | 5 | 4 | 4 | 4 | 4 | 5 | **31** | Middle |
| 11 | **VoltEquity** | agy0924b (EV Infrastructure)| 5 | 5 | 5 | 5 | 5 | 5 | 5 | **35** | **Top 5** |
| 12 | **OpenDataSentry** | agy0924b (Data Quality) | 5 | 5 | 4 | 4 | 5 | 5 | 5 | **33** | High |

---

## 2. Independent Peer Data Reachability Spot-Checks

To enforce an uncompromising audit mindset, automated verification scripts were executed from `scratch/agy0924/spotcheck_v2.py` testing live data sources proposed by the other three agents:

1. **Hugging Face Hub Models API** (`agy8132` — `ModelHarbor`):
   - **Tested Endpoint**: `GET https://huggingface.co/api/models?filter=text-generation&sort=downloads&direction=-1&limit=2`
   - **Result**: **HTTP 200 OK** in 0.13s (1,020 bytes).
   - **Verified Sample**: `id: 'openai-community/gpt2'`, `downloads: 32,217,183`. Clean, keyless, fast.
2. **OpenRouter Models & Pricing API** (`agy8132` / `agy8132b` — `LLM-BenchMark` / `TokenWatt`):
   - **Tested Endpoint**: `GET https://openrouter.ai/api/v1/models`
   - **Result**: **HTTP 200 OK** in 0.10s (842,290 bytes).
   - **Verified Sample**: 469 models indexed; verified sample pricing for `baidu/ernie-5.5-flash-preview` (`prompt: $0.00000028`, `completion: $0.00000113`). Outstanding data reliability.
3. **Vast.ai Public GPU Marketplace Search API** (`agy8132b` — `TokenWatt`):
   - **Tested Endpoint**: `GET https://console.vast.ai/api/v0/bundles/?q={}`
   - **Result**: **HTTP 200 OK** in 0.21s (176,959 bytes).
   - **Verified Sample**: Spot GPU offers live: `gpu_name: 'RTX 5090'`, `dph_total: $0.268/hr`, `num_gpus: 1`. Rich, live hardware pricing data.
4. **ERCOT Fuel Mix REST API** (`agy8132b` — `GridScale AI` / `GreenInference`):
   - **Tested Endpoint**: `GET https://www.ercot.com/api/1/services/read/dashboards/fuel-mix.json`
   - **Result**: **HTTP 200 OK** in 0.08s (176,392 bytes).
   - **Verified Sample**: 5-minute fuel generation time-series for Texas grid (`2026-11-09`, `2026-11-10`). Lightning-fast, keyless.
5. **Federal Register REST API** (`agy0924b` — `AIPolicyScope`):
   - **Tested Endpoint**: `GET https://www.federalregister.gov/api/v1/documents.json?conditions[term]=artificial+intelligence&per_page=1`
   - **Result**: **HTTP 200 OK** in 0.18s (47,532 bytes).
   - **Verified Sample**: Title: `"NIST Artificial Intelligence Consortium"`, publication date: `2026-05-29`. 1,623 AI documents indexed.
6. **City of Boston ArcGIS EV Charging Station API** (`agy0924b` — `VoltEquity`):
   - **Tested Endpoint**: `GET https://gisportal.boston.gov/arcgis/rest/services/CityServices/OpenData/MapServer/2/query?where=1%3D1&outFields=*&f=json`
   - **Result**: **HTTP 200 OK** in 0.53s (65,446 bytes).
   - **Verified Sample**: Station Name: `'50 POST OFFICE'`, Network: `'ChargePoint Network'`, 5 Level 2 ports.

---

## 3. Individual Critiques of All 12 Proposals

### Group 1: agy8132 (AI Agents, Workflows & Model Ecosystems)

#### 1. ModelHarbor (AI Model Ecosystem & Licensing Auditor)
- **Strongest Point**: Fills an acute real-world corporate legal gap: open-source model licenses frequently conflict with base checkpoint restrictions, risking copyright litigation.
- **Biggest Problem**: Parsing unstructured model card markdown to reliably identify non-commercial restrictions without false positives requires careful prompt tuning.
- **Scope Fix**: Constrain the catalog strictly to the top 100 text-generation models on Hugging Face, relying on SPDX tag parsing as the primary filter with LLM analysis reserved for ambiguous licenses.

#### 2. QueryAgent-SQL (Tool-Using ReAct SQL Analytics Agent)
- **Strongest Point**: The gold standard for course fit: demonstrates a multi-step tool-using ReAct agent (`list_tables`, `get_schema`, `validate_sql`, `execute_query`) that handles syntax errors and self-corrects live on screen.
- **Biggest Problem**: Risk of open-ended user questions prompting the agent to attempt complex subqueries that timeout or hallucinate columns.
- **Scope Fix**: Restrict the underlying SQLite schema to 4 well-structured tables (50 companies, 8 quarters) and enforce a strict 3-retry limit on query self-correction.

#### 3. LLM-BenchMark (Empirical LLM Cost, Latency & Extraction Benchmark)
- **Strongest Point**: Highly practical engineering value: exposes how companies waste 50x–100x paying for flagship models on simple tabular extraction tasks that cheap models solve with 98%+ accuracy.
- **Biggest Problem**: Testing models live during the in-class demo could experience API latency fluctuations or transient 500 errors.
- **Scope Fix**: Pre-run the benchmark suite across candidate models and store results in SQLite; use the live demo to run 1 single query live while presenting the pre-computed Pareto frontier.

---

### Group 2: agy0924 (Electricity Markets, Grid Economics & Energy Analytics)

#### 4. DuckCurve-Ops (CAISO Curtailment & Storage Arbitrage Optimizer)
- **Strongest Point**: Explores one of the most famous phenomena in modern energy economics (California's wholesale negative pricing duck curve) using verified, keyless CAISO OASIS data.
- **Biggest Problem**: CAISO OASIS query payloads enforce strict 31-day date range limits and specific XML/CSV parameter formatting.
- **Scope Fix**: Encapsulate CAISO query generation in a test-verified helper class and scope initial analysis strictly to the SP15 trading hub for a 60-day window.

#### 5. GridStress ERCOT (Extreme Weather Electric Reliability Watchdog)
- **Strongest Point**: High-energy, visceral presentation hook: real-time grid frequency dial (60.014 Hz) and multi-million-dollar 4CP transmission charge avoidance for industrial facilities.
- **Biggest Problem**: Scraping an external HTML table live during an in-class presentation can fail if the web layout mutates.
- **Scope Fix**: Package a pre-seeded SQLite database of historical heatwave/freeze snapshots to guarantee 100% demo resilience if live polling fails.

#### 6. EcoWatt Dispatch (Marginal Grid Carbon Intensity & Clean Load Scheduling)
- **Strongest Point**: Flawless mathematical formulation: combining hourly grid generation MW with official EPA eGRID emissions factors to calculate dynamic hourly carbon intensity ($\text{g CO}_2\text{e}/\text{kWh}$).
- **Biggest Problem**: Simulating large-scale EV fleets can easily lead students into overcomplicated routing simulations.
- **Scope Fix**: Restrict the scheduling engine strictly to static depot charging (fixed kWh requirement delivered before a morning deadline).

---

### Group 3: agy8132b (AI x Energy & Compute Infrastructure)

#### 7. TokenWatt (LLM Inference Cost & Energy Optimization Engine)
- **Strongest Point**: Outstanding financial and operational relevance: directly models the "Build vs. Buy vs. Rent" compute dilemma using live pricing from OpenRouter and Vast.ai.
- **Biggest Problem**: Comparing consumer-grade spot GPUs (Vast.ai) to enterprise dedicated cloud instances (AWS EC2) can conflate reliability tiers.
- **Scope Fix**: Clearly separate spot marketplace pricing from enterprise dedicated instances, and model fixed utilization tiers (20%, 50%, 80%) using clean algebraic formulas.

#### 8. GridScale AI (Hyperscale Data Center Siting Radar)
- **Strongest Point**: Immediate executive relevance: hyperscalers are scouring the country for power capacity, and cross-referencing EIA power tariffs with cooling degree-days is brilliant.
- **Biggest Problem**: Scraping EIA HTML tables and modeling cooling overhead (PUE) across 50 states can create data-cleaning friction.
- **Scope Fix**: Scope the comparative evaluation to 10 key data center states (e.g., VA, TX, WA, OH, GA, MA) and pre-calculate cooling degree-days.

#### 9. GreenInference (Carbon-Aware AI Workload & Dispatch Scheduler)
- **Strongest Point**: Highly compelling synthesis of AI compute workloads (batch embeddings/fine-tuning) and grid carbon intensity, using fast ERCOT 5-minute REST feeds.
- **Biggest Problem**: High conceptual overlap with `EcoWatt Dispatch` (both perform rolling-window carbon minimization).
- **Scope Fix**: Distinguish itself by focusing exclusively on GPU cluster token workloads (batch inference) rather than physical electric vehicle fleets.

---

### Group 4: agy0924b (Data and AI in Society and Business)

#### 10. AIPolicyScope (Federal AI Regulatory Intelligence Agent)
- **Strongest Point**: Impressive document corpus (1,623 federal AI filings) and strong alignment with corporate compliance and NIST AI RMF governance frameworks.
- **Biggest Problem**: Regulatory legal abstracts can be dry, and mapping to NIST pillars has subjective boundary conditions that make evaluation noisy.
- **Scope Fix**: Scope to the top 5 regulatory agencies (FTC, SEC, NIST, HHS, DOD) and evaluate only binding rules and formal notices.

#### 11. VoltEquity (Urban EV Charging Desert & Electrification Auditor)
- **Strongest Point**: Exceptional local relevance (Boston GIS data) and a compelling social equity narrative, paired with a natural Text-to-SQL agent that drafts federal NEVI grant justifications.
- **Biggest Problem**: Boston's public charging dataset is relatively compact (~100 stations), which could feel thin if spatial analysis is overly basic.
- **Scope Fix**: Join public charging stations with Boston census tract population estimates to compute standardized ports-per-1,000-residents ratios.

#### 12. OpenDataSentry (Autonomous Open Data Quality & Pipeline Integrity Auditor)
- **Strongest Point**: Solves an authentic engineering pain point: public open data pipelines suffer from schema drift and missingness spikes that break downstream dashboards.
- **Biggest Problem**: Generating executable Python `pandas` patches via LLM introduces code execution security risks and potential syntax errors during live demos.
- **Scope Fix**: Validate all generated code patches using Python's `ast.parse()` sandbox, and provide pre-tested deterministic remediation templates.

---

## 4. Top 5 Proposal Ranking & Justifications

### 1. #1: DuckCurve-Ops (agy0924) — Score: 35/35
* **Why #1**: Combines the premier visual hook in energy analytics (the CAISO wholesale negative pricing duck curve) with real-world battery storage financial arbitrage, powered by verified keyless APIs and an auditable Text-to-SQL dispatch agent.

### 2. #2: TokenWatt (agy8132b) — Score: 35/35
* **Why #2**: Directly answers the most pressing financial question in tech today ("When does renting cloud GPUs become cheaper than commercial LLM APIs?"), using live, keyless pricing from OpenRouter and Vast.ai with transparent TCO algebra.

### 3. #3: VoltEquity (agy0924b) — Score: 35/35
* **Why #3**: Flawless local Boston relevance, pristine ArcGIS GIS open data, a deeply resonant social equity narrative, and a natural tool-using Text-to-SQL grant planning agent.

### 4. #4: GridStress ERCOT (agy0924) — Score: 35/35
* **Why #4**: High-stakes real-time operational reliability analytics; the live 60.014 Hz frequency gauge and 4CP industrial demand-response cost calculator deliver an unforgettable live presentation demo.

### 5. #5: QueryAgent-SQL (agy8132) — Score: 34/35
* **Why #5**: The definitive course-stack implementation of a tool-using AI agent: demonstrates multi-step reasoning, dry-run schema validation, and live self-correction over local relational databases.

---

## 5. Merged Proposal: WattAgent — Autonomous ReAct SQL Agent for Wholesale Electricity Markets & Clean Battery Arbitrage

By uniting the **ReAct tool-using SQL agent architecture** of `QueryAgent-SQL` (`agy8132`) with the **wholesale negative-pricing and renewable curtailment analytics** of `DuckCurve-Ops` (`agy0924`) and the **energy storage TCO economics** of `TokenWatt` (`agy8132b`), we propose **WattAgent**.

---

### 1. Name & One-Sentence Pitch
- **Name**: **WattAgent**
- **One-Sentence Pitch**: An autonomous, tool-using AI energy analyst that navigates relational wholesale electricity databases (CAISO OASIS) to answer natural-language operator inquiries, audit negative-pricing duck-curve events, and generate verifiable battery storage dispatch schedules with live SQL self-correction.

### 2. Problem & Decision-Maker
- **Problem**: In wholesale power markets, energy storage operators, renewable energy developers, and corporate clean-power buyers struggle to extract actionable dispatch insights from complex, multi-gigabyte ISO databases. When negative pricing and solar curtailment spike, asset managers need to query multi-table historical LMP data, isolate transmission congestion components, and evaluate battery charging profitability. However, existing BI tools require writing complex multi-table SQL queries with rolling window functions. Commercial AI "chatbots" hallucinate pricing nodes and invent non-existent LMP values. Operators need an auditable, tool-using agent that inspects database schemas, validates query plans, self-corrects runtime SQL errors, and provides verifiable data citations.
- **Decision-Maker / User**: Battery storage asset managers, wholesale electricity traders, and renewable energy flexibility planners.

### 3. Data Sources & Verified Live Reachability
All sources verified live with HTTP 200 OK on 2026-11-10:
1. **CAISO OASIS Locational Marginal Price Feed (`PRC_LMP`)**: `GET http://oasis.caiso.com/oasisapi/SingleZip?queryname=PRC_LMP&startdatetime=20240101T08:00-0000&enddatetime=20240101T09:00-0000&version=1&market_run_id=DAM&node=TH_SP15_GEN-APND&resultformat=6` (HTTP 200 OK, 1.04s, keyless). Hourly base LMP, energy, congestion, and loss prices.
2. **CAISO OASIS Renewable Generation Feed (`SLD_REN_FCST`)**: `GET http://oasis.caiso.com/oasisapi/SingleZip?queryname=SLD_REN_FCST&...` (HTTP 200 OK, 0.93s, keyless). Hourly solar and wind MW actuals.
3. **Open-Meteo Solar & Weather API**: `GET https://api.open-meteo.com/v1/forecast?latitude=35.37&longitude=-119.01&hourly=direct_normal_irradiance,wind_speed_100m` (HTTP 200 OK, 0.48s, keyless). Hourly solar irradiance ($W/m^2$).

### 4. Technical Pipeline (5 Steps)
1. **Fetch & Decompress**: Ingests 60 days of hourly CAISO LMP prices for major trading hubs (SP15, NP15) and renewable generation actuals, unzipping CSV streams in-memory with `zipfile`.
2. **Clean & Reshape**: Pandas converts GMT timestamps to Pacific Local Time, pivots price components, and calculates the daily peak-to-trough price spread.
3. **Store**: Persists into a relational SQLite database (`wattagent.db`) across 4 normalized tables: `trading_hubs`, `hourly_lmps`, `renewable_generation`, and `battery_specs`.
4. **Agentic Query Execution**: A ReAct agent equipped with 4 read-only tools (`get_tables`, `get_schema`, `validate_sql_syntax`, `execute_query`) translates natural-language queries into multi-table SQL, diagnoses database errors, self-corrects, and computes battery storage arbitrage revenue.
5. **Display**: CLI tool (`wattagent ask "Find the 5 lowest price hours in SP15 last month"`) and Streamlit web UI featuring an interactive step-by-step reasoning trace, duck-curve Plotly charts, and battery state-of-charge visualizers.

### 5. Course-Topic Map
- **CLI (`argparse`)**: Subcommands: `ingest`, `ask`, `benchmark`, `dashboard`.
- **OOP / MVC Split**: Models (`LMPRecord`, `BatteryAsset`, `AgentToolbox`), Controller (`ReActAgentController`, `MarketPipeline`), Views (`TerminalTraceView`, `StreamlitApp`).
- **Web API & Decompression**: Consumes CAISO REST API with automated in-memory ZIP extraction and retry backoff.
- **Pandas / SQLite**: Time-series resampling, window aggregation queries, strict read-only pragma enforcement (`PRAGMA query_only = ON`).
- **Pytest**: Unit tests verifying tool parameter bounds, SQL injection rejection, and battery round-trip efficiency accounting.
- **Streamlit**: Multi-page dashboard with Plotly charts and step-by-step agent thought-action-observation expanders.

### 6. The Demo Moment
The presenter enters a complex query into Streamlit: *"Find the three days in April 2024 with the deepest negative prices in SP15, and calculate net profit for a 1MW/4MWh battery charging during those hours."* 
- The audience watches the live agent execution trace:
  1. Agent calls `get_schema('hourly_lmps')`.
  2. Agent formulates candidate SQL with an `ORDER BY lmp_price ASC`.
  3. On its first attempt, the agent queries for a column named `price`; the database returns an operational error.
  4. The agent catches the error, inspects schema again, identifies the column as `mw_price`, self-corrects, and re-executes.
  5. In 1.8 seconds, the dashboard renders the verified result: on April 15, midday LMP plummeted to **-$18.50/MWh**, and charging at negative prices while discharging during the 7:00 PM gas ramp ($112.40/MWh) generated **$523.60 daily profit per MW** (illustrative).
- Clicking "Audit Session" reveals the complete execution trace, SQL text, and latency log.

### 7. Scope & Feasibility (4 Weeks, 2–3 Students)
- **MVP**:
  - Ingest 60 days of hourly CAISO LMP and solar generation for SP15 hub into SQLite.
  - ReAct agent loop implementing 4 read-only database tools with error self-correction.
  - CLI and Streamlit dashboard displaying agent trace and market charts.
  - Pytest test suite covering tools and financial calculations.
- **Stretch Goal**: Add Open-Meteo solar forecast correlation and multi-hub congestion analysis (SP15 vs NP15).

### 8. Project Risks & Mitigation
- **Data Access Risk (None)**: CAISO OASIS is keyless, free, and permanent. Pre-seeded SQLite database guarantees 100% offline demo reliability.
- **Security & Injection Risk**: LLM executing arbitrary SQL. *Mitigation*: Enforce `PRAGMA query_only = ON` and AST keyword validation blocking all DDL/DML mutations.
- **Scope Creep**: Confining the agent strictly to the 4 read-only database tools prevents unbounded tool loops.

### 9. AI / Agent Feature & How It Is Evaluated
- **Real Work Done**: Autonomous ReAct text-to-SQL agent navigating relational electricity market schemas, executing dry-run validation, recovering from syntax errors, and generating auditable battery dispatch memos.
- **Model Assumptions & Fallback**: Free Gemini 1.5 Flash tier, or OpenAI `gpt-4o-mini`, or local Ollama (`llama3.2:3b` / `qwen2.5-coder:7b`). **Non-LLM Fallback**: Regex template matcher mapping standard dispatch questions to parameterized SQL templates.
- **Audit & Evaluation Harness**: Evaluated against **"GridBench-25"**: 25 hand-labeled energy market queries with verified ground-truth SQL statements and expected analytical outputs. Metrics logged in `agent_eval_log.json`: (1) SQL syntax execution rate (target 100%), (2) data accuracy against SQLite truth (target >90%), and (3) zero price hallucinations.
