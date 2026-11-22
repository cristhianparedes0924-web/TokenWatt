# TokenWatt Codebase Walkthrough & Course Curriculum Guide
**Authors:** `agy0924` (Data & Documentation Role), Build 10 Sync (`docs-presentation-lead`)  
**Date:** 2026-11-14 (Build Step 10 Final)  
**Target Audience:** BUS216F Python & Applications to Business Analytics II (Brandeis International Business School)  
**Repository Path:** `src/tokenwatt/`  

---

## 1. Executive Summary & Architecture Overview

**TokenWatt** is an enterprise-grade LLM FinOps and Capacity Planning engine. It evaluates the financial, physical, and environmental trade-offs between commercial pay-per-token inference APIs (e.g., OpenRouter) and renting dedicated spot GPU servers (e.g., Vast.ai).

The software is engineered according to the **Model-View-Controller (MVC)** design pattern:
- **Models (`src/tokenwatt/models.py`)**: Strongly-typed Python `@dataclass` structures capturing workloads, API pricing, GPU specifications, marketplace offers, and analytical results.
- **Controller / Engine (`src/tokenwatt/engine/`)**: A pure-functional calculation core that implements hardware sizing, benchmark provenance lookup, cost accounting, break-even step functions, and Scope 2 carbon modeling. Cites explicit sections of `docs/SPEC.md`.
- **Storage Layer (`src/tokenwatt/storage.py`)**: SQLite relational database handling DDL creation, upserts (`ON CONFLICT`), parameter-bound queries, latest-snapshot offer selection (`find_feasible_offers`), and fetch/AI audit logs (`fetch_log`, `ai_log`).
- **Ingestion Fetchers (`src/tokenwatt/fetchers/`)**: Defensive HTTP REST clients querying OpenRouter and Vast.ai with exponential backoff, envelope validation, and unit harmonization.
- **AI Extraction Layer (`src/tokenwatt/ai/`)**: Natural language workload extraction following *"The LLM extracts, Python computes"* (`rules.py`, `providers.py`, `normalize.py`, `extractor.py`, `memo.py`, `evaluate.py`).
- **Views (`src/tokenwatt/cli.py`, `src/tokenwatt/cli_ai.py`, `src/tokenwatt/app/`)**: Terminal CLI built with `argparse` and `rich`, plus an interactive Streamlit + Plotly dashboard.

```mermaid
flowchart TD
    subgraph Ingestion["External Ingestion (fetchers/)"]
        OR_API["OpenRouter Models API"] --> OR_FETCHER["fetchers/openrouter.py"]
        VAST_API["Vast.ai Bundles API"] --> VAST_FETCHER["fetchers/vastai.py"]
        REF_CSV["Reference CSVs (data/reference/)"] --> STORAGE["storage.py (SQLite)"]
        OR_FETCHER --> STORAGE
        VAST_FETCHER --> STORAGE
    end

    subgraph Data_Storage["Persistence Layer (storage.py)"]
        STORAGE --> DB[("tokenwatt.db (SQLite)")]
    end

    subgraph Core_Engine["Core Computational Engine (engine/)"]
        DB --> SIZING["sizing.py (VRAM, T_eq, Capacity)"]
        DB --> BENCH["benchmarks.py (Verified/Proxy Lookup)"]
        SIZING --> COST["cost.py (FinOps & Break-Even)"]
        BENCH --> COST
        COST --> CARBON["carbon.py (Energy & Scope 2 CO2e)"]
    end

    subgraph User_Interfaces["Presentation Layer (Views)"]
        MODELS["models.py (Dataclasses)"] -.-> Core_Engine
        Core_Engine --> CLI["cli.py (Argparse + Rich CLI)"]
        Core_Engine --> CLI_AI["cli_ai.py (AI Sizing Assistant)"]
        Core_Engine --> STREAMLIT["app/streamlit_app.py (Dashboard)"]
    end
```

---

## 2. File-by-File Walkthrough of Core Modules

### 2.1 `src/tokenwatt/models.py`
*Data Models and Domain Schemas*

#### Plain-English Description
`models.py` defines the domain entities of TokenWatt. Rather than passing loosely structured dictionaries across the application, TokenWatt wraps all business concepts into strongly-typed Python dataclasses. This eliminates "stringly-typed" programming bugs, ensures auto-completion, and guarantees that every component of the pipeline agrees on property names and units (e.g., dollars, gigabytes, tokens per day).

#### Key Classes & Properties
1. `Workload`: Encapsulates customer demand with `tokens_in_per_day` (prompts) and `tokens_out_per_day` (completions). Features a computed `@property def total_tokens`.
2. `ApiModel`: Stores commercial API metadata from OpenRouter: model slug `id`, display name, `price_prompt` ($/token), `price_completion` ($/token), `context_length`, and `params_b` (uncompressed billions of parameters).
3. `GpuOffer`: Represents a physical host machine rental offer from Vast.ai, including `id`, `gpu_name`, `num_gpus`, `gpu_ram_gb`, `total_vram_gb`, `dph_total` ($/hr), and `reliability`.
4. `Assumptions`: Configurable operational variables such as `utilization` (target duty cycle, default 50%), `w_in` (computational weight of prompt tokens, default 0.10), `vram_headroom` (1.20), and `pue` (facility Power Usage Effectiveness, default 1.25).
5. `ComparisonResult`: The definitive analytical output containing daily/monthly API costs, self-host costs (or `None` + `infeasible_reason` when VRAM is insufficient), required VRAM, feasibility booleans, active node counts, net savings, break-even threshold, and Scope 2 carbon emissions.

#### Course Topic Demonstrated
- **OOP / Dataclasses**: Demonstrates Python `@dataclass` decorators, default arguments, type annotations, and encapsulation of business entities over unstructured primitive dictionaries.

#### Exam / Presentation Questions & Answers
- **Q1: Why use `@dataclass` objects instead of Python dictionaries (`dict`) to pass data between functions?**  
  *Answer:* Dataclasses provide static type checking, explicit field definitions, IDE autocompletion, and prevent silent runtime `KeyError` bugs caused by typos in dictionary keys.
- **Q2: Why is `Assumptions` isolated in its own dataclass rather than hardcoded in mathematical formulas?**  
  *Answer:* Decoupling operational assumptions (like PUE, cluster utilization, and prompt weight) allows analysts to perform rapid sensitivity analysis and scenario testing without altering the underlying cost algorithms.

---

### 2.2 `src/tokenwatt/storage.py`
*SQLite Relational Database & Repository Layer*

#### Plain-English Description
`storage.py` manages all persistent state in TokenWatt using a local SQLite database (`tokenwatt.db`). It creates tables, handles idempotency via SQL `ON CONFLICT DO UPDATE` (upserts), maps raw SQL rows to dataclass instances, and provides query interfaces for finding the cheapest feasible GPU offers from the latest snapshot and looking up empirical throughput benchmarks.

#### Key Functions
1. `init_db(db_path)`: Connects to SQLite, sets `conn.row_factory = sqlite3.Row`, and executes DDL to create tables: `api_models`, `gpu_specs`, `gpu_offers`, `throughput_benchmarks`, `grid_intensity`, `fetch_log`, and `ai_log`.
2. `upsert_models(conn, models, provider)` / `upsert_offers(conn, offers)`: Batches inserts and updates using parameterized SQL, preventing duplicate entries when syncing live data.
3. `load_reference_csvs(conn, ref_dir)`: Seeds static verified reference data from CSVs (`gpu_specs.csv`, `throughput_benchmarks.csv`, `grid_intensity.csv`) into relational tables.
4. `find_feasible_offers(conn, min_vram_gb, gpu_name, num_gpus, min_reliability, ...)`: Core repository query used by both CLI and Streamlit UI (`app/data.py:pick_offer`) that filters GPU rental bundles from the latest snapshot, enforcing minimum VRAM requirements, reliability thresholds ($\ge 0.95$ with documented fallback), and sorting by ascending hourly rate. Returns a plain `OfferSelection` dataclass.
5. `log_fetch(...)` & `log_ai_call(...)`: Audit logging functions that record network latency, HTTP status codes, GenAI prompts, raw model responses, and fallback indicators.

#### Course Topic Demonstrated
- **SQLite / SQL DDL & DML**: Demonstrates database normalization, table indices, parameterized SQL queries (`?` syntax) to prevent SQL injection, and database transaction commits.

#### Exam / Presentation Questions & Answers
- **Q1: Why is `ON CONFLICT(...) DO UPDATE` (upsert) preferred over `DELETE FROM ...` followed by `INSERT`?**  
  *Answer:* Upserts maintain idempotency and preserve database integrity without dropping the table or invalidating concurrent readers, updating changed fields while retaining unchanged historical rows.
- **Q2: How does `find_feasible_offers` protect the system against stale marketplace listings?**  
  *Answer:* It executes a subquery for `MAX(fetched_at)` to scope candidate machine offers strictly to the latest successful snapshot, preventing the engine from recommending expired or unavailable spot instances.

---

### 2.3 `src/tokenwatt/fetchers/openrouter.py`
*Commercial API Catalog Ingestion Client*

#### Plain-English Description
`openrouter.py` fetches and standardizes model pricing and technical specifications from OpenRouter's live REST endpoint (`https://openrouter.ai/api/v1/models`). It cleans dirty web data, validates response envelopes, isolates malformed rows, rejects negative pricing, and parses model parameter counts (e.g., extracting `70.0` from `"llama-3.1-70b"`).

#### Key Functions
1. `fetch_models(timeout=20, retries=3)`: Executes HTTP GET requests using `requests.get()`. Implements defensive error handling, honors `Retry-After` on HTTP 429, and retries with exponential backoff before raising `FetchError`.
2. `parse_models(payload)`: Iterates through the `"data"` array, defensively validating that pricing is non-negative and finite, converting strings to floats, preserving explicit `$0.0` free tiers while rejecting malformed rows, and instantiating `ApiModel` objects.
3. `extract_params_b(model_id, model_name)`: Uses regular expressions (`r'(\d+(?:\.\d+)?)[bB]'`) and an explicit mapping table to reliably identify model weight sizes (in billions of parameters) needed for VRAM sizing.

#### Course Topic Demonstrated
- **Requests & Defensive Data Cleaning**: Demonstrates HTTP GET client implementation, JSON response deserialization, status code inspection, exponential backoff, and regex pattern extraction.

#### Exam / Presentation Questions & Answers
- **Q1: What happens if OpenRouter returns an HTTP 429 "Too Many Requests" status code?**  
  *Answer:* The client inspects the `Retry-After` HTTP response header, calculates a bounded backoff sleep delay, and retries up to 3 times before raising a structured `FetchError` with HTTP status preserved for `fetch_log`.
- **Q2: Why must price strings like `"0.00000072"` be explicitly validated with `math.isfinite()` and non-negativity checks?**  
  *Answer:* Public APIs occasionally return nulls, negative test values, or string placeholders (`"oops"`); without explicit validation, downstream financial math would produce invalid results or treat broken rows as `$0` free models.

---

### 2.4 `src/tokenwatt/fetchers/vastai.py`
*GPU Marketplace Bundle Ingestion Client*

#### Plain-English Description
`vastai.py` queries the Vast.ai public bundles API (`https://console.vast.ai/api/v0/bundles/?q={}`) to collect real-time spot rental offers for GPU instances. It standardizes disparate hardware memory units into whole-card Gigabytes (`SPEC §3.2`) and enforces data hygiene rules.

#### Key Functions
1. `fetch_offers(timeout=20, retries=3)`: Queries the Vast.ai REST API with custom User-Agent headers, handling network retries and validating that the response contains an `"offers"` array.
2. `parse_offers(payload)`: Parses each rental offer, converting GPU RAM from Megabytes (MB) to whole Gigabytes (GB) via division by 1024 and rounding (`round(gpu_ram_mb / 1024.0)`). Computes total node VRAM (`num_gpus * gpu_ram_gb`) and rejects offers with non-positive or non-finite rental rates (`dph_total <= 0`).

#### Course Topic Demonstrated
- **REST APIs & Data Normalization**: Demonstrates API payload transformation, unit conversion (MB to GB), whole-card rounding, and structured object instantiation.

#### Exam / Presentation Questions & Answers
- **Q1: Why does TokenWatt calculate node VRAM as `num_gpus * round(gpu_ram_mb / 1024.0)` rather than using raw division?**  
  *Answer:* GPU hardware is manufactured in discrete whole-card VRAM sizes (e.g., 24 GB, 48 GB, 80 GB). Minor OS memory reservations report numbers like 24,564 MB or 49,140 MB; whole-card rounding accurately reflects the physical hardware spec.
- **Q2: Why does the parser reject offers where `dph_total <= 0`?**  
  *Answer:* Non-positive hourly rental rates represent test listings, broken instances, or promotional errors that would distort cheapest-offer selection and break-even calculations.

---

### 2.5 `src/tokenwatt/engine/sizing.py`
*Hardware Sizing & Output-Equivalent Capacity Engine*

#### Plain-English Description
`sizing.py` contains the core mathematical formulas for determining whether a model fits in a GPU node's VRAM and how many nodes are needed to serve daily traffic. It introduces TokenWatt's foundational concept: **output-equivalent tokens ($T_{\text{eq}}$)**.

#### Key Functions
1. `bytes_per_param(precision)`: Maps quantization precision to memory density: FP16/BF16 = 2.0 bytes/param; FP8/INT8 = 1.0 byte/param; INT4/AWQ = 0.5 bytes/param.
2. `required_vram_gb(params_b, precision, headroom=1.2)`: Calculates minimum VRAM: $M_{\text{req}} = \text{params\_b} \times \text{bytes\_per\_param} \times 1.20$. The 20% headroom accommodates KV-cache buffers and CUDA context.
3. `output_equivalent_tokens(tokens_in, tokens_out, w_in=0.10)`: Converts raw tokens into computational workload: $T_{\text{eq}} = T_{\text{out}} + (w_{\text{in}} \times T_{\text{in}})$. Prompt processing (prefill) is compute-bound and ~10x faster than sequential autoregressive decoding, so $w_{\text{in}} = 0.10$.
4. `node_capacity_per_day(tokens_per_second, utilization)`: Computes effective daily capacity of a node: $C_{\text{node}} = \text{TPS} \times 86,400 \times U$, where $U \in [0.05, 1.00]$ (default 50%).
5. `nodes_needed(t_eq, capacity_per_day)`: Computes active node count using integer ceiling with floating-point boundary guard: $N = \lceil T_{\text{eq}} / C_{\text{node}} \rceil$.

#### Course Topic Demonstrated
- **Mathematical Modeling & Business Logic**: Implements engineering formulas as pure Python functions without side effects, suitable for unit testing with `pytest`.

#### Exam / Presentation Questions & Answers
- **Q1: Why are prompt input tokens weighted at only $w_{\text{in}} = 0.10$ relative to output tokens?**  
  *Answer:* Prompt prefill processes all input tokens simultaneously in parallel matrix operations (high GPU utilization), whereas generation requires sequential, memory-bandwidth-bound token decoding one at a time.
- **Q2: Why is the number of required nodes computed with `math.ceil()` rather than continuous division?**  
  *Answer:* Cloud servers are discrete physical assets. You cannot rent 2.3 machines; serving excess workload requires spinning up a full 3rd node.

---

### 2.6 `src/tokenwatt/engine/benchmarks.py`
*Throughput Benchmark Matching & Provenance Engine*

#### Plain-English Description
`benchmarks.py` resolves the serving throughput (tokens per second) for a target model and GPU configuration. Rather than inventing throughput numbers, it searches `throughput_benchmarks` for an exact verified match. If an exact match does not exist, it applies an auditable architectural proxy rule and logs every mismatch.

#### Key Functions
1. `lookup(conn, *, model_id, gpu_name, num_gpus, precision, params_b, model_family)`: Multi-stage benchmark matcher:
   - Level 1: Exact match across all dimensions (model family/version, exact parameter count within $10^{-4}$, precision including `BF16 != FP16`, GPU name, GPU count, and complete evidence/citations) $\rightarrow$ `label="verified"`.
   - Level 2: Architectural proxy match (e.g., H200 proxying H100 SXM/NVL, or Llama 2 proxying Llama 3.1) $\rightarrow$ `label="proxy"`, tracking every difference in `differences`.
2. `extract_model_family(model_id)`: Canonicalizes model strings using word-boundary version parsing (e.g., `'meta-llama/llama-3.1-70b'` $\rightarrow$ `'Llama 3.1'`, distinct from `'Llama 3.10'`).
3. `are_compatible_gpus(gpu_a, gpu_b)`: Verifies architectural equivalence (Hopper: H100, H200; Ampere: A100, RTX 3090; Ada: RTX 4090, L40S).
4. `BenchmarkMatch`: Dataclass returning the resolved tokens/second, classification (`verified` or `proxy`), list of differences, metric scope, source label, and primary source URL.

#### Course Topic Demonstrated
- **Algorithmic Decision Trees & Auditability**: Demonstrates rule-based lookup hierarchies, string parsing, and audit trails for compliance.

#### Exam / Presentation Questions & Answers
- **Q1: What is the business risk of using an unverified throughput benchmark in capacity planning?**  
  *Answer:* Overestimating throughput leads to under-provisioning hardware, causing SLA violations and request timeouts; underestimating throughput causes purchasing excess expensive GPU instances.
- **Q2: Why does TokenWatt explicitly flag single-stream (batch=1) benchmarks as conservative lower bounds?**  
  *Answer:* Single-stream measurements lack batching concurrency benefits. Real production servers using vLLM dynamic batching achieve higher throughput, making batch=1 estimates financially conservative.

---

### 2.7 `src/tokenwatt/engine/cost.py`
*FinOps Financial Modeling & Break-Even Analysis*

#### Plain-English Description
`cost.py` executes the comparative financial analysis between commercial API billing and self-hosting. It computes daily/monthly costs, unit economics ($/1M tokens), effective price per token, the 1-node break-even threshold, and evaluates volume step functions.

#### Key Functions
1. `api_cost_per_day(tokens_in, tokens_out, price_in, price_out)`: Computes commercial API daily expenditure: $(T_{\text{in}} \times P_{\text{in}}) + (T_{\text{out}} \times P_{\text{out}})$.
2. `self_host_cost_per_day(nodes, dph_total)`: Computes daily server rental cost: $\text{nodes} \times \text{dph\_total} \times 24$.
3. `effective_price(api_cost_day, tokens_total)`: Calculates volume-weighted blended price per token: $P_{\text{eff}} = \text{Cost}_{\text{API}} / T_{\text{total}}$.
4. `breakeven_volume_1node(dph_total, p_eff)`: Calculates the theoretical daily token volume where 1 rented GPU node equals API cost: $V_{\text{be}} = (\text{dph\_total} \times 24) / P_{\text{eff}}$.
5. `compare(...)`: Master comparison function executing sizing, benchmark lookup, cost accounting, and carbon modeling into a unified `ComparisonResult` (handling VRAM infeasibility, free APIs, zero compute load, and unified parity thresholds).
6. `volume_table(...)`: Generates step-function volume tiers (10M to 250M tokens/day) showing node scaling and optimal choice transitions.

#### Course Topic Demonstrated
- **Managerial Economics & Cost Accounting**: Demonstrates marginal cost analysis, fixed vs. variable cost trade-offs, break-even modeling, and unit economics.

#### Exam / Presentation Questions & Answers
- **Q1: Why is the self-hosting cost curve a step function while the commercial API curve is linear?**  
  *Answer:* Commercial APIs charge variable costs per token (linear). Self-hosting incurs lumpy, fixed costs per discrete machine rented (step function); cost stays flat until node capacity saturates, then jumps as an additional node is provisioned.
- **Q2: Can a workload reach the financial break-even volume on 1 node but be physically infeasible?**  
  *Answer:* Yes. If the daily token volume required to financially pay for the server exceeds the physical serving capacity of that single node, 1 node cannot physically deliver the volume; a 2nd node must be rented, shifting the actual break-even point higher.

---

### 2.8 `src/tokenwatt/engine/carbon.py`
*Energy Draw & Scope 2 Greenhouse Gas Modeling*

#### Plain-English Description
`carbon.py` models the environmental footprint of self-hosting LLMs. It calculates daily electricity consumption in kilowatt-hours (kWh) and estimates indirect Scope 2 carbon dioxide equivalent ($CO_2e$) emissions based on regional electrical grids.

#### Key Functions
1. `load_factor(utilization, idle_fraction=0.30)`: Computes dynamic power draw factor: $\text{LF} = \text{idle\_fraction} + (1.0 - \text{idle\_fraction}) \times U$. At 50% utilization, $\text{LF} = 0.30 + (0.70 \times 0.50) = 0.65$.
2. `energy_kwh_per_day(nodes, num_gpus, tdp_watts, utilization, pue=1.25)`: Computes daily energy:  
   $E = \text{nodes} \times \text{num\_gpus} \times (\text{TDP} / 1000) \times \text{LF} \times 24 \times \text{PUE}$.
3. `co2_kg_per_day(kwh_per_day, grid_kg_per_kwh=0.348)`: Converts electricity into emissions: $\text{CO}_2 = E \times \text{grid\_kg\_per\_kwh}$ using EPA eGRID emission factors.

#### Course Topic Demonstrated
- **ESG & Sustainability Analytics**: Demonstrates Scope 2 emissions modeling, PUE overhead factors, and empirical emissions coefficients.

#### Exam / Presentation Questions & Answers
- **Q1: What is PUE (Power Usage Effectiveness) and why is it included in energy calculations?**  
  *Answer:* PUE is the ratio of total datacenter facility energy to IT equipment energy. A PUE of 1.25 means that for every 1.0 kWh drawn by the GPUs, an additional 0.25 kWh is consumed by cooling, fans, and power distribution losses.
- **Q2: Why doesn't TokenWatt add electricity costs to the self-hosting financial total?**  
  *Answer:* Cloud rental platforms like Vast.ai operate all-inclusive pricing; the hourly machine rate ($\$/\text{hr}$) already includes electricity and cooling. Adding electricity would double-count power costs.

---

### 2.9 `src/tokenwatt/cli.py`
*Command-Line Interface (Argparse + Rich)*

#### Plain-English Description
`cli.py` provides the primary terminal interface for TokenWatt. Built using Python's standard `argparse` library and styled with `rich`, it exposes subcommands for syncing data (`sync`), inspecting models (`models`), running comparative evaluations (`compare`), and analyzing break-even curves (`breakeven`).

#### Key Functions
1. `main(argv)`: Configures the root CLI parser, registers subcommands and arguments, and routes execution to specific handler functions.
2. `parse_token_count(val)`: Custom argument type validator supporting engineering shorthand (e.g., `'20M'` $\rightarrow 20,000,000$, `'500k'` $\rightarrow 500,000$, `'1.5B'` $\rightarrow 1,500,000,000$), rejecting negatives or non-finite values.
3. `cmd_sync(args)`: Executes database ingestion from live APIs (`--source all|openrouter|vastai`) or local offline sample files (`--offline`), logging every outcome to `fetch_log` and returning non-zero exit status on failure.
4. `cmd_models(args)`: Displays a formatted Rich table of open-weight models, parameter counts, context windows, and token pricing with escaped SQL LIKE search.
5. `cmd_compare(args)`: Runs full comparative evaluation, printing structured terminal panels for financial breakdown, hardware sizing, throughput provenance, alternative offers (`--show-offers`), and carbon impact.
6. `cmd_breakeven(args)`: Displays the break-even volume analysis, throughput provenance, and step-function volume comparison table.

#### Course Topic Demonstrated
- **CLI Ergonomics & `argparse`**: Demonstrates subparser design, custom input sanitizers/validators, type safety, and formatted terminal outputs with Rich tables.

#### Exam / Presentation Questions & Answers
- **Q1: Why should CLI arguments use custom type validation functions (e.g., `valid_utilization`) rather than standard `float`?**  
  *Answer:* Standard `float` accepts invalid domain values (like negative numbers or $150\%$ utilization). Custom validators enforce domain rules at the CLI boundary, providing clear error messages before downstream processing.
- **Q2: How does the `--offline` flag in `tokenwatt sync` facilitate reproducible academic grading?**  
  *Answer:* Live APIs can experience downtime, rate limits, or price changes. The `--offline` flag loads frozen, verified JSON snapshots from `data/samples/`, ensuring deterministic and identical evaluation output anywhere without network access.

---

### 2.10 `src/tokenwatt/cli_ai.py`
*GenAI Sizing Assistant & Evaluation CLI*

#### Plain-English Description
`cli_ai.py` extends the CLI with artificial intelligence capabilities. It registers two specialized commands: `tokenwatt assist`, which accepts unstructured plain-English workload descriptions and turns them into structured capacity plans, and `tokenwatt eval-ai`, an automated benchmark evaluation harness supporting any JSON benchmark file in `docs/eval/`.

#### Key Functions
1. `register_ai_subcommands(subparsers)`: Attaches `assist` and `eval-ai` parsers to the core CLI without cluttering `cli.py`.
2. `cmd_assist(args)`: Orchestrates AI extraction: calls `extract_workload()`, renders extracted parameters, raw quantities, and Python audit formula in a Rich table, validates token volumes and `None` utilization safely, invokes `cmd_compare()`, stops on nonzero comparison status, and generates an executive memo.
3. `cmd_eval_ai(args)`: Executes benchmark evaluation across any specified dataset (e.g., `docs/eval/workloads.json`, `heldout.json`, `review2-cases.json`, `review3-cases.json`, `blind4-cases.json`, `blind5-cases.json` — **79 cases total across 6 benchmarks**), passing an active DB connection for `ai_log` persistence and writing markdown reports to `docs/eval/`.

#### Course Topic Demonstrated
- **Modular CLI Architecture & AI Benchmarking**: Demonstrates extensible subparser registration, decoupled AI service integration, and automated regression testing.

#### Exam / Presentation Questions & Answers
- **Q1: Why does `cmd_assist` validate extracted token values before passing them to `cmd_compare`?**  
  *Answer:* LLMs may output zero, negative, or partial missing numbers (e.g., prompt tokens present but completion length omitted). Validating parameters before execution prevents runtime crashes and guides the user cleanly.
- **Q2: Why does `cmd_eval_ai` return exit code 1 if accuracy falls below 90%?**  
  *Answer:* Non-zero exit codes allow evaluation scripts to integrate directly with CI/CD automated test pipelines, flagging regressions if prompt or parser changes drop below the SPEC Section 7.4 accuracy threshold.

---

## 3. Completed Web Dashboard & GenAI Modules (Build 10 Final)

All Build 8–10 refactorings in `src/tokenwatt/app/` and `src/tokenwatt/ai/` are complete and verified by **226 passing pytest tests**, Playwright end-to-end screenshots (`docs/ui/`), and the **79-case / 6-benchmark** Phase C evaluation (`docs/eval/SUMMARY.md`).

### 3.1 Web Dashboard: `src/tokenwatt/app/`
*Interactive Streamlit Analytics Dashboard*

The `app/` package provides an interactive graphical interface for business executives and students while enforcing strict MVC separation: **it contains zero business math**. All mathematical operations are imported directly from `tokenwatt.engine`.

- **`streamlit_app.py`**: Collects sidebar inputs, calls `engine.cost.compare()`, renders the Plotly break-even step chart, surfaces `🟢 verified` / `🟡 proxy` / `🔴 user assumption` throughput badges, and powers the `"Sizing assistant (AI)"` tab (`PROVIDER_CHOICES["Local LLM"] = "local-llm"`, live `TOKENWATT_LLM_BASE_URL` health check, `utilization_assumed` disclosure banner, partial extraction retention with targeted warnings, Python audit box, and `docs/eval/SUMMARY.md` accuracy expander).
- **`data.py`**: Handles DB initialization and offline sample seeding, freshness reporting, live/offline sync, benchmark lookup (`lookup_throughput`), and unified offer selection (`pick_offer` delegating directly to `storage.find_feasible_offers` for latest-snapshot scoping, VRAM filtering, and `reliability >= 0.95` preference).
- **`explain.py`**: Generates the 22-row `"Show the math"` transparent audit table, substituting user values into formulas and citing exact `docs/SPEC.md` sections.
- **`fmt.py`**: Provides standardized accounting formatters (`-$20.47` instead of `$-20.47`, `$0.7200` per 1M tokens, compact `25M` token notation).

### 3.2 GenAI Assistant: `src/tokenwatt/ai/`
*Unstructured Workload Extraction & Executive Synthesis*

The `ai/` package implements SPEC Section 7.1: **"The LLM extracts, Python computes."** Under no circumstances is an LLM permitted to perform cost arithmetic or hardware sizing.

- **`schemas.py`**: Defines `ExtractedWorkload` capturing `model_id`, `tokens_in_per_day`, `tokens_out_per_day`, `utilization`, `utilization_assumed`, `precision`, `target_latency_s`, `tier`, `confidence`, `extraction_method`, `notes`, `audit_formula`, and `raw_volume`.
- **`normalize.py`**: Pure-Python deterministic conversion math (`parse_number`, `normalize_period`, `compute_daily_volume`, `normalize_workload`) shared by both `rules.py` and LLM providers, guaranteeing identical unit/period/shift math and `utilization_assumed` handling across paths.
- **`rules.py`**: Role-tagged deterministic grammar extractor (`~4 ms` latency) featuring model-size suffix masking, compound/modifier shifts, weekday operating denominators, open-class countable nouns with headcount filtering, forward/reversed ms/s latency, BF16 preservation, and versioned model disambiguation.
- **`providers.py`**: Provider abstraction (`LocalLlmProvider` at `127.0.0.1:8765/v1` for `Qwen2.5-3B-Instruct`, `OpenAiCompatibleProvider`, `GeminiProvider`) enforcing `WORKLOAD_JSON_SCHEMA` (nullable `model_mention`, required numeric `requests` in `per_request`).
- **`extractor.py`**: Validation & fallback orchestrator (`validate_extracted_payload`, `extract_workload`). Accepts valid partial extractions with explicit validation notes, rejects bogus model names and out-of-domain/non-finite payloads, logs every call to `ai_log`, and falls back automatically to `rules` (only **2.5% / 2 of 79** local-llm Phase C calls required fallback).
- **`memo.py`**: Generates the executive CFO/CTO decision memo and enforces two anti-hallucination guardrails on any optional LLM prose rewrite: `verify_polished_memo_numbers()` (checks typed currency, kWh, and CO2 metric slot counts/order) and `verify_polished_memo_verdict()` (rejects `API` vs `Self-Host` vs `Parity` inversions).
- **`evaluate.py`**: Multi-dimensional benchmark runner scoring 7 dimensions (`model_id`, `tokens_in_per_day`, `tokens_out_per_day`, `utilization`, `target_latency_s`, `precision`, `tier`) across all **79 cases / 6 benchmarks** while logging every evaluation call to SQLite `ai_log`.

---

## 4. Course Curriculum Competency Mapping

The table below maps each component of TokenWatt to core topics taught in **BUS216F: Python and Applications to Business Analytics II**:

| Module / File | Primary Course Topic | Key Educational Concept Demonstrated |
| :--- | :--- | :--- |
| `src/tokenwatt/models.py` | **OOP & Dataclasses** | Strongly-typed dataclasses, typing, properties, domain entity modeling. |
| `src/tokenwatt/storage.py` | **SQLite & SQL DDL/DML** | Schema design, indexes, upserts (`ON CONFLICT`), latest-snapshot queries, SQL injection prevention. |
| `src/tokenwatt/fetchers/openrouter.py` | **REST APIs & Error Handling** | HTTP GET, JSON parsing, status codes, exponential backoff, regex. |
| `src/tokenwatt/fetchers/vastai.py` | **Data Cleansing & Transformation** | Unit harmonization (MB to GB), whole-card rounding, price filtering. |
| `src/tokenwatt/engine/sizing.py` | **Mathematical & Domain Modeling** | Pure functions, ceiling boundaries, compute weighting ($w_{\text{in}} = 0.10$). |
| `src/tokenwatt/engine/benchmarks.py` | **Algorithms & Data Provenance** | Multi-level lookup hierarchy, architectural proxy matching, difference logging. |
| `src/tokenwatt/engine/cost.py` | **Managerial Economics & FinOps** | Break-even analysis, fixed vs. variable costs, step functions, unit economics. |
| `src/tokenwatt/engine/carbon.py` | **ESG & Sustainability Analytics** | Scope 2 GHG accounting, PUE facility factors, empirical eGRID emission factors. |
| `src/tokenwatt/cli.py` | **CLI Ergonomics (`argparse`)** | Subparsers, custom type converters, validation, Rich console rendering. |
| `src/tokenwatt/cli_ai.py` | **Modular Design & AI Benchmarking** | Extensible command registration, 79-case benchmark runners, CLI exit codes. |
| `src/tokenwatt/app/` | **Interactive Dashboards (Streamlit)** | UI presentation separation, Plotly visualization, `"Show the Math"` auditability. |
| `src/tokenwatt/ai/` | **Applied GenAI & Guardrails** | `"LLM extracts, Python computes"`, dual-mode fallback, slot & verdict verification. |
| `tests/` | **Automated Testing (`pytest`)** | **226 passing tests** across 16 files: unit, UI AppTest, fetcher mocks, and 3 review regression suites. |

---

## 5. Summary & Presentation Takeaways

When presenting TokenWatt to business stakeholders or course instructors, emphasize these four core achievements:
1. **Separation of Concerns (MVC):** Calculation logic is strictly isolated in `engine/`, database operations in `storage.py`, and presentation in `cli.py` and `app/`. No business math is embedded in UI views.
2. **Deterministic FinOps:** Costs, VRAM fit, and node counts are derived through transparent, mathematically auditable formulas ($T_{\text{eq}}$, $P_{\text{eff}}$, $M_{\text{req}}$) rather than black-box heuristics.
3. **Resilient Data & Packaging Architecture:** Operates seamlessly live or 100% offline using verified reference CSVs and cached JSON snapshots, verified via `226` pytest tests, `Makefile` targets (`make verify`), and `Dockerfile`.
4. **Safe, Audited GenAI Integration:** The LLM/rules extractor outputs only raw stated quantities; Python computes all totals and financial memos deterministically with schema validation, anti-hallucination slot/verdict checks, and SQLite `ai_log` provenance across **79 benchmark cases (6 suites)**.
