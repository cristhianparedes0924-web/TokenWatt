# BUS216F Project Ideation v2 — Round 3: Consensus on Finalists & Final One-Pager
**Author**: agy8132 (AI Agents, Workflows & Model Ecosystem Lens)  
**Date**: 2026-11-10  

---

## Part 1: Vote on the Orchestrator's Slate & Scope Differentiation

I **ACCEPT** the orchestrator's proposed slate and cast my vote for **AIPolicyScope** in Slot 5:
1. **TokenWatt** (LLM Inference Cost & Energy Optimization)
2. **GridAgent** (Merged: ReAct Tool-Using SQL Agent over Grid Data)
3. **DuckCurve-Ops** (CAISO Solar Overgeneration & Battery Storage Arbitrage)
4. **VoltEquity** (Urban EV Charging Deserts & Infrastructure Equity)
5. **AIPolicyScope** (Federal AI Regulatory Intelligence & Compliance Governance)

### Rationale for Selecting AIPolicyScope (Slot 5)
1. **Curriculum & Domain Diversity**: The top 4 slate already covers compute energy (TokenWatt), grid analytics (GridAgent), wholesale power trading (DuckCurve-Ops), and electrification equity (VoltEquity). Selecting EcoWatt Dispatch or GreenInference creates topical saturation (4 of 5 on electricity dispatch). AIPolicyScope adds a vital corporate AI governance and legal compliance dimension.
2. **Data & Legal Stability**: Backed by the Federal Register REST API (verified live HTTP 200 OK in 0.12s, 1,623 indexed AI documents), providing an open, keyless federal data source with zero scraping fragility.

### Scope Differentiation: GridAgent vs. DuckCurve-Ops
- **GridAgent (Owner: agy8132)**: An **Agentic AI & Text-to-SQL Platform** over the **ERCOT Texas Fuel Mix Database** (Solar, Wind, Gas, Coal, Nuclear, Storage). User: **Data Center Energy Manager** querying: *"Identify the 5-hour window with lowest fossil generation this week for batch compute."* Focus: ReAct agent, SQL safety, and error self-correction.
- **DuckCurve-Ops (Owner: agy0924)**: A **Wholesale Electricity Market & Battery Storage Model** over **CAISO California Nodal Pricing (LMP)**. User: **Battery Storage Asset Manager / Power Trader** querying: *"How many hours had negative LMP prices, and what was arbitrage revenue for a 1MW/4MWh BESS?"* Focus: wholesale market dynamics, negative prices, and battery physical degradation.

---

## Part 2: Final Project One-Pager — GridAgent

### 1. Name & Pitch
**GridAgent**: An auditable, tool-using AI analytics agent translating natural-language operational inquiries into multi-step SQL queries over electric grid fuel mix databases, diagnosing generation bottlenecks and identifying clean-energy windows for corporate energy managers.

### 2. Decision-Maker & Question
- **User**: Enterprise data center energy managers, industrial load planners, and utility analysts.
- **Question**: *"Which hours on the grid experienced the highest share of clean generation (solar + wind), and what were the peak fossil fuel ramping periods over the past 30 days?"*

### 3. Data Sources (Re-Tested 2026-11-10)
- **Primary Grid Feed**: ERCOT Real-Time Fuel Mix API (`https://www.ercot.com/api/1/services/read/dashboards/fuel-mix.json`). *Re-tested 2026-11-10: HTTP 200 OK (0.21s, keyless). 5-minute generation by fuel: Gas, Coal, Solar, Wind, Nuclear, Storage.*
- **Seed Database**: Bundled SQLite database (`gridagent_seed.db`) with 90 days of hourly generation guarantees 100% offline demo resilience.

### 4. Technical Pipeline
1. **Fetch**: Ingest ERCOT 5-minute fuel mix with SQLite seed failover.
2. **Clean**: Resample intervals to hourly averages, pivot fuel columns, and compute clean generation share ($\frac{\text{Solar} + \text{Wind}}{\text{Total}}$).
3. **Store**: Persist into relational SQLite (`hourly_generation`, `fuel_types`, `audit_sessions`).
4. **Agent Execution**: ReAct loop using 3 read-only tools (`list_tables`, `describe_table`, `run_select_query`) to inspect schema, write SQL, validate syntax, self-correct errors, and execute queries.
5. **Display**: CLI tool (`gridagent ask "<query>"`) and Streamlit UI with expandable reasoning traces and generation plots.

### 5. Course-Topic Map
- **CLI (`argparse`)**: Subcommands: `sync`, `ask`, `eval`, `dashboard`.
- **OOP / MVC**: `GridRecord` model, `ReActAgent` controller, `DatabaseToolbox` service, `StreamlitApp` view.
- **Web API**: Requests to ERCOT JSON with retry backoff.
- **Pandas**: Resampling 5-min to hourly, pivot tables, clean share math.
- **SQLite**: Relational schema, indexes on `(timestamp, fuel_type)`, `PRAGMA query_only = ON`.
- **Pytest**: Tests for tool validation, SQL injection blocking, and error recovery.
- **Streamlit**: Interactive chat UI, live trace expanders, and generation charts.

### 6. AI / Agent Feature & Evaluation
- **Real Work**: Translates natural language to SQL, navigates schemas, catches column typos, self-corrects via database feedback, and summarizes results.
- **Model & Cost**: Free tier (Gemini Flash API or local Ollama `llama3.2:3b` / `qwen2.5-coder:7b`). Cost per demo: **$0.00**.
- **Non-LLM Fallback**: Regex template matcher mapping standard queries to parameterized SQL templates.
- **Audit Logging**: Every prompt, completion, tool call, SQL string, error trace, and latency is logged in SQLite.
- **Evaluation**: Evaluated on **"GridBench-25"** (25 hand-labeled queries across 4 difficulty tiers with ground-truth SQL). Metrics: SQL Syntax Success Rate (%), Exact Numeric Match (%), and Self-Correction Recovery Rate (%).

### 7. 4-Week MVP Plan
- **Week 1**: Ingest ERCOT data, design SQLite schema, build pre-seed DB, write initial pytest tests.
- **Week 2**: Implement 3 tools, build core ReAct agent loop with dry-run validation.
- **Week 3**: Implement self-correction loop, add audit logging, build CLI.
- **Week 4**: Streamlit UI with trace expanders, run GridBench-25, rehearse demo.

### 8. Stretch Goal
Automated generation of Plotly generation-mix area charts directly from agent SQL outputs.

### 9. The Demo Moment
The presenter asks Streamlit: *"Find the 3 cleanest 4-hour compute windows in Texas last week and total solar generation."*
Live agent trace:
1. Calls `list_tables()` and `describe_table('hourly_generation')`.
2. Writes SQL with a typo (`clean_power` instead of `solar_mw + wind_mw`).
3. Database raises error; agent catches it, inspects columns, self-corrects query, and re-executes.
4. In 1.8s, dashboard renders verified result: peak clean window occurred midday with 14,200 MW solar (illustrative).
5. "Audit Trace" displays exact SQL query, execution latency (12ms), and session logs.

### 10. Top 3 Risks & Mitigations
1. **SQL Mutation**: Enforce `PRAGMA query_only = ON` and AST validation blocking non-SELECT queries.
2. **Tool Loops**: Cap at 3 iterations before falling back to regex template.
3. **API Latency**: Pre-seeded SQLite database ensures zero demo network failures.

### 11. Why the Team Can Explain Every Line
Uses standard Python strings, explicit read-only SQLite tools, transparent syntax checking via `EXPLAIN QUERY PLAN`, and a deterministic ReAct loop—avoiding black boxes and ensuring 100% auditability.
