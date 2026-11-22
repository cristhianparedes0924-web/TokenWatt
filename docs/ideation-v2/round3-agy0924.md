# BUS216F Project Ideation v2 — Round 3: Consensus Vote & Final One-Pager
**Author:** agy0924 (Public Policy & Electricity Markets Lens)  
**Date:** 2026-11-10  
**Context:** BUS216F Python and Applications to Business Analytics II (Brandeis IBS, Prof. Shekhar)  

---

## Vote: Slate Acceptance, Slot 5 Pick & Differentiation

### 1. Slate Vote
**I ACCEPT the orchestrator's proposed slate:**
1. **TokenWatt** (LLM inference cost and energy) — Owned by agy8132b
2. **GridAgent** (Merged: SQL agent over grid data; absorbs QueryAgent-SQL) — Owned by agy8132
3. **DuckCurve-Ops** (CAISO solar curtailment and battery arbitrage) — Owned by agy0924
4. **VoltEquity** (EV charging deserts and public infrastructure equity) — Owned by agy0924b
5. **AIPolicyScope** (AI regulatory tracker and compliance auditor) — Slot 5 Selection

### 2. Slot 5 Selection: AIPolicyScope (vs. EcoWatt Dispatch / GreenInference)
- **Vote:** **AIPolicyScope** (agy0924b).
- **Concrete Reason:** **Thematic and Methodological Diversity**. Selecting EcoWatt Dispatch or GreenInference would allocate 4 out of 5 finalist slots to electricity grid / compute energy (TokenWatt, GridAgent, DuckCurve-Ops, EcoWatt/GreenInference), causing severe topic cannibalization. AIPolicyScope introduces vital regulatory and AI governance analytics, earned 5 points in cross-agent Borda voting, and runs on the 100% keyless, sub-second Federal Register REST API (1,623 AI regulatory documents verified live).

### 3. Differentiation: DuckCurve-Ops vs. GridAgent
While both projects touch wholesale electricity market data, they solve fundamentally different problems with distinct technical architectures:
- **GridAgent is an Exploratory SQL Navigation Agent:** Its core is a general-purpose ReAct tool caller (`list_tables`, `describe_table`, `run_select_query`) translating natural language questions into read-only SQL queries across tabular grid databases. It does not perform asset optimization or financial scheduling.
- **DuckCurve-Ops is a Physical Asset Dispatch Optimizer & Arbitrage Engine:** Its core is algorithmic financial and physical modeling of Battery Energy Storage Systems (BESS). It explicitly calculates electrochemical state-of-charge constraints ($10\% \le \text{SoC} \le 90\%$), round-trip efficiency losses ($\eta = 85\%$), and cell degradation penalties ($\$15/\text{MWh}$) to solve an hourly charge/discharge profit schedule against CAISO negative-pricing duck curves. Its AI component does not write SQL; rather, it acts as an executive dispatch analyst generating structured trading memos that audit congestion spread drivers and curtailment capture for investment committees.

---

# Final Project One-Pager: DuckCurve-Ops

### 1. Name and Pitch
**DuckCurve-Ops**: Quantitative battery storage dispatch optimization and wholesale LMP arbitrage engine turning CAISO midday solar curtailment into peak evening revenue.

### 2. Decision-Maker and Question
Commercial BESS Asset Manager / Energy Trader. Question: *"Given day-ahead LMP congestion spreads and solar curtailment forecasts across CAISO hubs (NP15/SP15), what 24-hour dispatch schedule maximizes net arbitrage profit under round-trip efficiency losses and battery degradation constraints?"*

### 3. Data Sources (Re-tested Live 2026-11-10)
- **CAISO OASIS LMP API (`PRC_LMP`)**: HTTP 200 OK (1.13s, 2026-11-10), keyless. Downloads ZIP with hourly Day-Ahead Market (DAM) nodal LMP ($/MWh) including energy, loss, and congestion components.
- **CAISO OASIS Renewable Forecast API (`SLD_REN_FCST`)**: HTTP 200 OK (0.87s, 2026-11-10), keyless. Hourly day-ahead solar and wind forecasts (MW).
- **Open-Meteo Solar API**: HTTP 200 OK (0.49s, 2026-11-10), keyless. Hourly Direct Normal Irradiance (W/m²) and temperature for California solar basins.

### 4. Pipeline
- **Extract**: Ingest CAISO OASIS binary ZIPs and Open-Meteo JSON via `requests` with retry backoff.
- **Clean & Normalize**: Unpack ZIPs in-memory (`io.BytesIO`), convert GMT to Pacific Time, align hourly LMP and solar MW in pandas.
- **Store**: Upsert into SQLite tables (`lmp_prices`, `solar_forecasts`, `dispatch_runs`).
- **Optimize**: Algorithmic engine solving charge (midday negative/low pricing) and discharge (evening peak) under state-of-charge (SoC) bounds.
- **Analyze & Serve**: CLI commands and Streamlit UI showing duck curve overlays and profit metrics.

### 5. Course-Topic Map
- **CLI & OOP/MVC**: `argparse` subcommands; MVC structure (`MarketDataIngester`, `BatteryAsset`, `DispatchOptimizer`, Streamlit/CLI views).
- **APIs & Data**: In-memory ZIP decompression (`io.BytesIO`), REST JSON, robust HTTP status checks.
- **pandas & SQLite**: Time-series alignment, rolling spreads, relational schema with composite keys, parameterized queries.
- **pytest**: Test suite validating 85% round-trip efficiency, SoC bounds, negative prices, mock API fixtures.
- **Streamlit & GenAI**: Interactive duck curve visualization, parameter sliders, automated dispatch memo agent.

### 6. AI / Agent Feature
- **Work**: Dispatch Strategy Agent ingests 24-hr LMP curves, curtailment hours, and dispatch schedules to draft an executive trading memo analyzing congestion, curtailment, and wear.
- **LLM & Cost**: Gemini 1.5 Flash (free tier) or local Ollama (`llama3.2:3b`), <$0.001 per demo call.
- **Non-LLM Fallback**: Deterministic heuristic rules (e.g., negative hours > 2 triggers "Deep Curtailment Opportunity" with tabular metrics).
- **Evaluation**: 25 hand-labeled CAISO scenarios (solar gluts, heatwaves). Metric: 100% numerical consistency (no hallucinated prices vs SQLite) and ≥90% regime classification accuracy.

### 7. MVP Week-by-Week (Weeks 1–4)
- **Week 1**: Ingestion for CAISO OASIS (`PRC_LMP`, `SLD_REN_FCST`), ZIP parser, SQLite schema, pytest suite.
- **Week 2**: `BatteryAsset` OOP model, dispatch optimizer (SoC, 85% efficiency, degradation penalty), unit tests.
- **Week 3**: Streamlit dashboard with duck curve charts, AI dispatch memo agent, rule-based fallback.
- **Week 4**: Integration tests, 25-scenario evaluation harness, CLI polish, presentation rehearsal.

### 8. Stretch Goal
Co-optimize battery capacity between wholesale LMP arbitrage and CAISO Ancillary Services (Regulation Up/Down).

### 9. Demo Moment
Live in Streamlit: User selects April 15 (peak duck curve) and sets a 10 MW / 40 MWh battery. The chart shows net load collapsing to negative prices (-$18.40/MWh illustrative) at 13:00 PT. The optimizer charges fully, then discharges during the 19:00 PT peak at $84.50/MWh (illustrative), earning $3,485 daily gross margin (illustrative). One click generates an AI executive memo detailing how dispatch captured curtailment while protecting cell health.

### 10. Top 3 Risks & Mitigations
1. **API Limits / Throttling**: Query daily/weekly windows; bundle static 2024 SQLite seed data.
2. **Optimization Complexity**: Restrict to deterministic linear dispatch with constant 85% efficiency and linear $15/MWh wear penalty.
3. **LLM Latency in Demo**: Instant (<50ms) rule-based heuristic memo fallback toggle.

### 11. Why the Team Can Explain Every Line
Optimization physics are pure arithmetic (usable energy = input × 0.85, profit = discharge revenue − charge cost − degradation). Database queries use standard SQL; the LLM prompt uses strict Pydantic/JSON schemas with zero black-box magic.
