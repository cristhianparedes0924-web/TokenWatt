# Build Notes: TokenWatt Package, Engine, Storage & CLI

**Author:** `agy8132b` (Builder Role)  
**Date:** 2026-11-10  
**Context:** BUS216F Python & Applications to Business Analytics II (Brandeis IBS)  
**Target Specification:** `docs/SPEC.md` (Draft v2) & `docs/briefs/build-03-engine.md`

---

## 1. What Was Built

We implemented the complete production package skeleton, calculation engine, ingestion fetchers, SQLite persistence layer, and standard library `argparse` command-line interface under `src/tokenwatt/`, strictly adhering to the shared interface contract without touching `tests/`.

### 1.1 Package Configuration & Virtual Environment
- **`pyproject.toml`**: Configured standard `src` layout for package `tokenwatt`, registering console script entry point `tokenwatt = tokenwatt.cli:main`.
  - Core dependencies: `requests>=2.31.0`, `pandas>=2.2.0`, `rich>=13.0.0`.
  - Optional extras: `app = ["streamlit>=1.35.0", "plotly>=5.20.0"]`, `ai = ["google-genai>=0.1.0"]`, `dev = ["pytest>=8.0.0"]`.
- **`.gitignore`**: Excludes `.venv/`, `*.db`, `.env`, `__pycache__/`, `*.egg-info/`, `.pytest_cache/`.
- **`.venv`**: Created using Python 3.12 (`Python 3.12.3`) and installed in editable mode with dev dependencies (`pip install -e ".[dev]"`).

### 1.2 Core Data Models (`src/tokenwatt/models.py`)
Implemented plain Python standard library dataclasses for explainability:
- `Workload(tokens_in_per_day: float, tokens_out_per_day: float)`: with `.total_tokens` property.
- `ApiModel(id: str, name: str, price_prompt: float, price_completion: float, context_length: int | None, params_b: float | None)`: prices stored in USD per single token.
- `GpuSpec(gpu_name: str, vram_gb: float, tdp_watts: float)`.
- `GpuOffer(id: int, gpu_name: str, num_gpus: int, gpu_ram_gb: float, total_vram_gb: float, dph_total: float, reliability: float | None, geolocation: str | None)`.
- `Assumptions(utilization: float = 0.5, w_in: float = 0.1, vram_headroom: float = 1.2, pue: float = 1.25, grid_kg_per_kwh: float = 0.348, idle_fraction: float = 0.30)`.
- `ComparisonResult(...)`: contains all 19 intermediate numbers required by SPEC Section 3.6 test tables.

### 1.3 Mathematical Calculation Engine (`src/tokenwatt/engine/`)
Every function includes comprehensive docstrings citing its corresponding SPEC section:
- **`src/tokenwatt/engine/sizing.py`**:
  - `bytes_per_param(precision: str) -> float`: maps `fp16`/`bf16` $\to 2.0$, `fp8`/`int8` $\to 1.0$, `int4`/`awq` $\to 0.5$; raises `ValueError` on unsupported precisions.
  - `required_vram_gb(params_b, precision, headroom=1.2) -> float`: computes $P_{\text{model}} \times B_{\text{param}} \times H_{\text{vram}}$.
  - `is_feasible(node_vram_gb, required_gb) -> bool`: validates $M_{\text{node}} \ge M_{\text{req}}$.
  - `output_equivalent_tokens(tokens_in, tokens_out, w_in=0.1) -> float`: standardizes prompt load via $T_{\text{out}} + (w_{\text{in}} \times T_{\text{in}})$.
  - `node_capacity_per_day(tokens_per_second, utilization) -> float`: computes $\tau_{\text{node}} \times 86,400 \times U$; raises `ValueError` if $U \notin [0.05, 1.00]$.
  - `nodes_needed(t_eq, capacity_per_day) -> int`: computes $\lceil T_{\text{eq}} / C_{\text{node}} \rceil$; returns `0` for 0 tokens; raises `ValueError` if capacity $\le 0$.
- **`src/tokenwatt/engine/cost.py`**:
  - `api_cost_per_day(tokens_in, tokens_out, price_in, price_out) -> float`.
  - `self_host_cost_per_day(nodes, dph_total) -> float`: computes $N \times R_{\text{node}} \times 24$.
  - `cost_per_million(cost_per_day, tokens_per_day) -> float`: raises `ValueError` on 0 tokens.
  - `effective_price(api_cost_day, tokens_total) -> float`.
  - `breakeven_volume_1node(dph_total, p_eff) -> float`: computes $(1 \times R_{\text{node}} \times 24) / P_{\text{eff}}$.
  - `compare(workload, api, offer, params_b, precision, tokens_per_second, tdp_watts, a) -> ComparisonResult`: complete end-to-end evaluation matching SPEC Examples 1–3.
  - `volume_table(api, offer, tokens_per_second, input_share, volumes, a) -> list[dict]`: generates multi-volume step function comparison table matching SPEC 6.4.
- **`src/tokenwatt/engine/carbon.py`**:
  - `load_factor(utilization, idle_fraction=0.30) -> float`: computes $0.30 + 0.70 \times U$.
  - `energy_kwh_per_day(nodes, num_gpus, tdp_watts, utilization, pue=1.25, idle_fraction=0.30) -> float`.
  - `co2_kg_per_day(kwh_per_day, grid_kg_per_kwh=0.348) -> float`: Scope 2 emissions using EPA national factor.

### 1.4 API Fetchers & Parsers (`src/tokenwatt/fetchers/`)
- **`src/tokenwatt/fetchers/__init__.py`**: defines custom `FetchError(Exception)`.
- **`src/tokenwatt/fetchers/openrouter.py`**:
  - `parse_models(payload: dict) -> list[ApiModel]`: parses JSON data array, extracting prompt/completion pricing, context length, and parameter sizes via regex/lookup.
  - `fetch_models(timeout=20, retries=3) -> dict`: queries `https://openrouter.ai/api/v1/models` with exponential backoff on retries; raises `FetchError` on failure.
- **`src/tokenwatt/fetchers/vastai.py`**:
  - `parse_offers(payload: dict) -> list[GpuOffer]`: converts raw `gpu_ram` megabytes to gigabytes (`/1024.0`), computing total VRAM and handling null reliability/geolocation.
  - `fetch_offers(timeout=20, retries=3) -> dict`: queries `https://console.vast.ai/api/v0/bundles/?q={}` with browser headers and backoff; raises `FetchError` on failure.

### 1.5 Relational SQLite Storage Layer (`src/tokenwatt/storage.py`)
Implements relational schema from SPEC Section 4:
- Tables: `api_models`, `gpu_specs`, `gpu_offers`, `throughput_benchmarks`, `grid_intensity`, `fetch_log`, `ai_log`.
- Methods:
  - `init_db(db_path) -> sqlite3.Connection`: applies schema DDL and indices.
  - `upsert_models(conn, models, provider)`: upserts API models.
  - `upsert_offers(conn, offers)`: upserts GPU rental offers.
  - `load_reference_csvs(conn, ref_dir)`: seeds `gpu_specs.csv`, `throughput_benchmarks.csv`, and `grid_intensity.csv`.
  - `log_fetch(conn, endpoint, status_code, records_ingested, latency_sec)`: records API ingestion audits.
  - Query helpers: `get_model`, `list_models`, `get_gpu_spec`, `get_cheapest_offer`, `get_benchmark`.

### 1.6 Command-Line Interface (`src/tokenwatt/cli.py`)
Built with standard library `argparse` and styled with `rich`:
- **`parse_token_count(val)`**: converts human shorthands (`20M`, `500k`, `1.5B`, `25000000`) into floats; rejects negative or invalid inputs.
- **`tokenwatt sync`**: supports `--offline` (reads `data/samples/` JSON files and `data/reference/` CSVs into SQLite) and live API synchronization.
- **`tokenwatt models --search <term>`**: renders Rich table with model ID, display name, parameter size, context window, and $/1M token pricing.
- **`tokenwatt compare`**: performs sizing and financial comparison matching SPEC Section 6.3. Requires `--tps <tokens/s>` when no verified benchmark exists and prints `"throughput is a user assumption"`.
- **`tokenwatt breakeven`**: outputs step-function break-even table across token volumes matching SPEC Section 6.4.

---

## 2. How to Run

### Installation & Virtual Environment Setup
```bash
cd /home/cristhian/Documents/bus216f-team-project
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### 1. Database Synchronization (Offline Mode)
```bash
tokenwatt sync --offline
```
*Output: Ingests 21 GPU specs, 12 throughput benchmarks, 7 regional grid emission factors, 118 OpenRouter models, and 124 Vast.ai GPU offers into `tokenwatt.db`.*

### 2. Search Model Catalog
```bash
tokenwatt models --search llama
```

### 3. Compare API vs. Self-Hosting (Matching SPEC Example 2)
```bash
tokenwatt compare --model meta-llama/llama-3.1-70b-instruct --tokens-in 20M --tokens-out 5M --tps 580 --utilization 0.50
```

### 4. Break-Even Step-Function Analysis
```bash
tokenwatt breakeven --model meta-llama/llama-3.1-70b-instruct --gpu "A100 SXM4" --gpus 2 --prompt-ratio 0.80 --tps 580
```

### 5. Running the Pytest Suite
```bash
.venv/bin/pytest -v tests
```

---

## 3. Contract Adjustments & Design Decisions

All functions and signatures in the shared interface contract were implemented exactly as specified. The following minor enhancements were added to ensure robustness:

1. **`get_cheapest_offer` VRAM Filter (`min_vram_gb`)**:
   - *Reason:* In public Vast.ai listings, individual host machines with the same GPU model name may possess different physical VRAM configurations (for example, older 40GB A100 cards vs. standard 80GB A100 cards). If an unconstrained cheapest search returned a 2x 40GB node (80GB total), a 70B model requiring 84GB would be falsely evaluated as VRAM-infeasible.
   - *Solution:* Added an optional `min_vram_gb: float | None = None` parameter to `get_cheapest_offer()`. The query filters for offers satisfying `total_vram_gb >= min_vram_gb` with automatic fallback, ensuring that the cheapest *feasible* machine bundle is recommended.
2. **Model Parameter Extraction (`extract_params_b`)**:
   - *Reason:* OpenRouter API metadata catalogs model IDs (e.g. `meta-llama/llama-3.1-70b-instruct`) without a separate numeric parameter column.
   - *Solution:* Implemented an extraction function combining an explicit dictionary for prominent open models with a regex parser (`(\d+(?:\.\d+)?)[bB]`) to extract float parameter counts (e.g. `70.0`, `8.0`, `72.0`).
3. **Floating-Point Formatting in Break-Even Display**:
   - *Reason:* When computing completion token shares $1.0 - 0.80$, IEEE 754 float precision yields `0.19999999999999996`, which truncated to `19% completion` if formatted with `int()`.
   - *Solution:* Applied `round(r_out * 100)` to cleanly display `20% completion`.

---

## 4. Verification & Pytest Results

The implementation was verified against the full unit test suite authored by `agy0924b` in `tests/`:
- `tests/test_carbon.py`: 14 passed (load factors, kWh/day, CO2 kg/day).
- `tests/test_sizing.py`: 40 passed (precision bytes, VRAM feasibility, $T_{\text{eq}}$, capacity ceilings, boundary validations).
- `tests/test_cost.py`: 28 passed (unit cost calculations, SPEC Examples 1–3 worked examples, break-even algebra, volume tables).
- `tests/test_fetchers.py`: 9 passed (OpenRouter & Vast.ai parsers, mock retries, error handling).
- `tests/test_cli.py`: 10 passed (token count shorthands, offline sync, search, compare with assumed throughput, break-even command).

**Test Summary:** `101 passed in 0.78s` (100% pass rate, 0 failures, 0 warnings).

---

## 5. Build Step 4: Fixes from Tester Audit & Orchestrator CLI Run

Following the audit report in `docs/TEST-REPORT.md` and the requirements in `docs/briefs/build-04-fixes.md`, the following 8 enhancements and fixes were implemented:

### 5.1 Infeasible Hardware Handling (Tester Issue 2)
- **`src/tokenwatt/models.py`**: Updated `ComparisonResult` with:
  - `self_cost_day: float | None`
  - `self_cost_month: float | None`
  - `self_cost_per_1m: float | None`
  - `savings_day: float | None`
  - `infeasible_reason: str | None = None`
- **`src/tokenwatt/engine/cost.py`**: In `compare()`, when `feasible is False` (candidate total VRAM < required VRAM):
  - Sets `nodes = 0`
  - Sets `self_cost_day = None`, `self_cost_month = None`, `self_cost_per_1m = None`
  - Sets `savings_day = None`
  - Sets `cheaper = "api"`
  - Assigns `infeasible_reason = f"not feasible: needs {req_vram:.2f} GB, node has {offer.total_vram_gb:.2f} GB"`
- **`src/tokenwatt/cli.py`**: When `res.feasible is False`, the CLI displays:
  - `"not feasible: needs X.XX GB, node has Y.YY GB"` instead of costs
  - Net savings displayed as `N/A (hardware infeasible) -> API IS CHEAPER`
  - Discrete nodes provisioned displayed as `0 node(s) (not feasible: needs X.XX GB, node has Y.YY GB)`

### 5.2 Pytest Configuration Migration to `pyproject.toml`
- Moved pytest testpaths and ignore rules directly into `pyproject.toml`:
  ```toml
  [tool.pytest.ini_options]
  testpaths = ["tests"]
  norecursedirs = ["scratch", ".venv"]
  ```
- Deleted root `pytest.ini` to keep configuration consolidated in `pyproject.toml`.

### 5.3 Numerical Rounding & Discrete Node Provisioning Epsilon
- **Token Display**: Replaced `int(tokens)` with `round(tokens)` across all CLI displays in `compare` and `breakeven`. This fixes IEEE 754 floating-point inaccuracies where $0.28 \times 10\text{M}$ previously truncated to `2,799,999` instead of `2,800,000`.
- **Node Ceiling Epsilon**: In `src/tokenwatt/engine/sizing.py`, updated `nodes_needed()` to compute:
  ```python
  ratio = t_eq / capacity_per_day
  nodes = int(math.ceil(ratio - 1e-9))
  return max(1, nodes)
  ```
  This guarantees that exact multiples (such as $25.056\text{M} / 25.056\text{M} = 1.0$) never gain an unwarranted extra node due to infinitesimal floating-point excess.

### 5.4 Financial Currency Formatting
- Implemented `fmt_money(val: float | None, decimals: int = 2) -> str` in `src/tokenwatt/cli.py`.
- Corrects negative currency formatting from `$-20.4711` to `-$20.47` (accounting standard).
- Employs 2 decimal places for daily/monthly financial amounts and 4 decimal places for unit rates ($/token and $/1M tokens).

### 5.5 Model Catalog Table Optimization (`models`)
- Dropped the redundant `Display Name` column from `cmd_models` in `src/tokenwatt/cli.py`.
- Formatted columns as: `Model Slug (ID)`, `Params (B)`, `Prompt $/1M`, `Completion $/1M`, `Context`.
- Added `overflow="fold", no_wrap=False` to the model slug column so that long identifiers wrap cleanly rather than truncating at normal terminal widths.

### 5.6 Hardware Offer Selection & `--show-offers`
- In `src/tokenwatt/storage.py`, implemented `find_feasible_offers()`, which searches the database for GPU offers meeting VRAM and reliability thresholds, ranking them by hourly rental rate `dph_total`.
- The CLI prints the selection rule applied (e.g. `cheapest feasible offer with reliability >= 0.95 for GPU A100 SXM4; 1 alternatives`).
- Added the `--show-offers <N>` CLI option to display the top $N$ cheapest feasible alternative offers in a Rich table.
- When `--gpu` is omitted, TokenWatt scans all GPUs in the catalog and selects the cheapest feasible offer that has a benchmark throughput.

### 5.7 Verified Benchmark Lookup & Provenance
- In `src/tokenwatt/storage.py`, implemented `BenchmarkMatch` and `lookup_benchmark(conn, gpu_name, params_b, num_gpus, precision)`:
  - **Exact Match First**: Same GPU model, parameter size within $\pm 0.1\text{B}$, and exact matching GPU count.
  - **Proxy Match**: Same GPU model with parameter size within $\pm 15\%$, preferring aggregate batched rows over single-stream.
  - **Linear Scaling by GPU Count**: Scaled linearly by GPU count only if the benchmark row is explicitly per-GPU (`bench_num == 1` or `"per gpu"` in metric scope); node-aggregate rows are strictly reserved for matching node configurations.
  - **Single-Stream Labelling**: Rows measured with batch size = 1 are explicitly tagged as conservative lower bounds.
- In `src/tokenwatt/cli.py`, the CLI reports:
  - Throughput match type: `[VERIFIED]`, `[PROXY]`, or `[USER ASSUMPTION]`.
  - Metric scope: e.g. `Aggregate output tokens/s per 2-GPU node (Offline batch)`.
  - Provenance citation: source URL or file (e.g. MLCommons v4.0 summary, NVIDIA blog, arXiv:2410.04466).
  - Explicit warning when single-stream batch=1 serves as a conservative lower bound.

### 5.8 Verification & Test Suite Sign-off
- All 101 unit and integration tests continue to pass deterministically in under 0.8 seconds:
  ```bash
  .venv/bin/pytest -q
  101 passed in 0.77s
  ```
- Validated real terminal outputs across `tokenwatt sync --offline`, `tokenwatt models`, `tokenwatt compare`, and `tokenwatt breakeven`. All outputs match SPEC and audit specifications.

---

## 6. Build Step 5: Benchmark Provenance Engine, Verification Rules & Layout Fixes

Following the Build Step 5 specification in `docs/briefs/build-05.md`, the benchmark lookup system was extracted into an autonomous engine module and corrected to enforce rigorous criteria for "verified" vs. "proxy" classifications:

### 6.1 Benchmark Classification Criteria & Bug Fix
- **Problem**: Previously, `tokenwatt compare --model meta-llama/llama-3.1-70b-instruct --gpu "H100 SXM" --gpus 2` matched the MLPerf row for **Llama 2 70B FP8** and labelled it as `[VERIFIED]` for **Llama 3.1 70B INT8** because it checked only GPU name, parameter count, and GPU count without validating model version or precision.
- **Strict Verification Rules**:
  A benchmark is classified as `label = "verified"` if and only if **all five** attributes match exactly:
  1. **Same model family and version** (e.g. `Llama 3.1` vs `Llama 3.1`; `Llama 2` $\ne$ `Llama 3.1`).
  2. **Same parameter count** (within $\pm 0.1\text{B}$).
  3. **Same quantization precision** (e.g. `FP8` $\ne$ `INT8`).
  4. **Same physical GPU model** (`H100 SXM` == `H100 SXM`).
  5. **Same GPU count** (2 GPUs == 2 GPUs).
- **Proxy Tracking**: If any attribute diverges, the match is classified as `label = "proxy"`, and all divergent dimensions are recorded in `differences: list[str]` (e.g. `['model: Llama 2 vs Llama 3.1', 'precision: FP8 vs INT8']`).

### 6.2 Benchmark Engine Module (`src/tokenwatt/engine/benchmarks.py`)
- Created `src/tokenwatt/engine/benchmarks.py` exposing:
  - `BenchmarkMatch` dataclass:
    ```python
    @dataclass
    class BenchmarkMatch:
        tokens_per_second: float
        label: str  # "verified" | "proxy" | "user assumption"
        differences: list[str]
        metric_scope: str
        source_label: str
        source_url: str
        quote: str
        batch_note: str = ""
        model_family: str = ""
        params_b: float = 0.0
        gpu_name: str = ""
        num_gpus: int = 1
        precision: str = ""
        is_conservative_lower_bound: bool = False
    ```
  - `lookup(...) -> BenchmarkMatch | None`: flexible lookup function callable by both CLI, UI, and test suites.
  - Helper routines: `extract_model_family()`, `is_same_family()`, `is_same_precision()`, `make_source_label()`.
- Re-exported `BenchmarkMatch` and `lookup` in `src/tokenwatt/engine/__init__.py` and `src/tokenwatt/storage.py` (`lookup_benchmark = lookup`).

### 6.3 Source Citation & URL Layout Optimization
- Long repository and raw log URLs previously broke fixed-width terminal layouts.
- Formatted source citations with a concise, human-readable `source_label` (e.g. `MLPerf Inference v4.0 (NVIDIA, 2x H100 SXM)`, `NVIDIA Technical Blog (1x H100 SXM)`, `arXiv:2410.04466 Survey (1x RTX 3090)`).
- Formatted `Source URL:` on its own dedicated line to ensure clean alignment and readability across all terminal widths.
- When `label == "proxy"`, the CLI outputs `Proxy Differences: <diff_str>` detailing every divergent parameter.

### 6.4 Streamlit UI Integration (`src/tokenwatt/app/data.py` & `streamlit_app.py`)
- Updated `src/tokenwatt/app/data.py:lookup_throughput()` to delegate to `tokenwatt.engine.benchmarks.lookup()`.
- Updated `src/tokenwatt/app/streamlit_app.py` to pass `model_id=model.id` and `precision=precision` into `lookup_throughput()`.
- The dashboard now displays `🟡 proxy` when model or precision differs, showing the exact differences in the caption.

### 6.5 Verification & Pytest Results
- Executed full test suite: **116 passed in 1.86s** (including newly added `tests/test_benchmarks.py` and `tests/test_streamlit_app.py`).
- Manually verified CLI output:
  ```bash
  tokenwatt compare --model meta-llama/llama-3.1-70b-instruct --gpu "H100 SXM" --gpus 2 --tokens-in 20M --tokens-out 5M
  ```
  Correctly outputs `5539.5 output tokens/sec [PROXY]` with `Proxy Differences: model: Llama 2 vs Llama 3.1, precision: FP8 vs INT8` and short source label with URL on its own line.

---

## 7. AI Feature: GenAI Sizing Assistant, Provider Fallbacks & Evaluation Harness

**Author:** `agy8132` (Requirements Lead & AI Feature Owner)  
**Date:** 2026-11-10  
**Target Specification:** `docs/SPEC.md` Section 7 & `docs/briefs/build-05.md`

### 7.1 Architecture & Anti-Hallucination Design (`src/tokenwatt/ai/`)
In strict adherence to SPEC Section 7.1, LLMs are restricted entirely to information extraction. All mathematical operations, cluster sizing, cost comparisons, break-even analyses, and carbon emissions remain 100% deterministic inside `src/tokenwatt/engine/`:
- **`src/tokenwatt/ai/schemas.py`**: Plain Python dataclass `ExtractedWorkload` capturing `{model_id, tokens_in_per_day, tokens_out_per_day, utilization, precision, target_latency_s, tier, confidence, extraction_method}`.
- **`src/tokenwatt/ai/rules.py`**: Deterministic rule-based extractor capable of extracting all parameters without external network access or LLM dependencies:
  - Parses numbers with units (`20M`, `500k`, `2.5 million`, commas).
  - Handles per-request multiplier patterns (`N conversations/day x T prompt tokens and Y completion tokens each`).
  - Converts time-based metrics (`per hour`, `monthly`).
  - Normalizes open-weight model names to canonical OpenRouter slugs (`meta-llama/llama-3.1-70b-instruct`, `meta-llama/llama-3.1-8b-instruct`, `qwen/qwen-2.5-72b-instruct`, `mistralai/mistral-7b-instruct`).
- **`src/tokenwatt/ai/providers.py`**: Minimal provider interface with zero required keys:
  - `GeminiProvider`: Supports `google-genai` client or direct REST fallback via `GEMINI_API_KEY` (configurable via `TOKENWATT_LLM_MODEL`, default `gemini-2.5-flash`).
  - `OpenAiCompatibleProvider`: Connects to any standard endpoint via `TOKENWATT_LLM_BASE_URL` + `TOKENWATT_LLM_API_KEY` (e.g. Ollama, Groq, vLLM).
  - On any failure or if credentials are absent, falls back instantly to the rule-based extractor.
- **`src/tokenwatt/ai/extractor.py`**: Orchestrates provider invocation, fallbacks, and audit logging.
- **`src/tokenwatt/ai/memo.py`**: Template-based executive memo generator producing structured CFO/CTO recommendations from `ComparisonResult`.
- **`src/tokenwatt/ai/evaluate.py`**: Evaluation runner testing benchmark cases against SPEC Section 7.4 tolerances.

### 7.2 Database Audit Logging Helper (`src/tokenwatt/storage.py`)
- Added `log_ai_call(conn, prompt, model_used, raw_response, parsed_json, is_fallback, latency_sec, timestamp)` to `src/tokenwatt/storage.py`.
- Persists all interactions into the `ai_log` SQLite table to ensure complete reproducibility and compliance with the course AI transparency policy.

### 7.3 CLI Subcommands (`src/tokenwatt/cli_ai.py` & `cli.py`)
- Registered two new subcommands cleanly via `cli_ai.py` and `register_ai_subcommands(subparsers)` in `cli.py`:
  - `tokenwatt assist "<text>"`: Parses natural language, displays extracted parameters in a Rich table, runs the hardware comparison, and generates a formatted executive memo panel.
  - `tokenwatt eval-ai [--provider rules|gemini|openai]`: Runs the evaluation benchmark and exports a detailed markdown audit report to `docs/eval/`.

### 7.4 Benchmark Evaluation Results (`docs/eval/workloads.json`)
- Evaluated the 20 hand-labeled workload cases:
  - **Rules Extractor Accuracy**: **20/20 passed (100.0%)**, exceeding the 90% SLA threshold.
  - Detailed report saved to `docs/eval/results-rules-2026-11-10.md`.
- Added 13 unit and integration tests in `tests/test_ai_extract.py`, verifying multipliers, direct volume parsing, time conversions, LLM fallback on garbage outputs, non-fallback success paths, and memo formatting.
- **Total Test Suite:** **129 passed in 2.04s**.

---

## 8. Build Step 6: Fixes from Independent Code Review (`docs/REVIEW-1.md`)

**Author:** `agy8132b` (Builder Role)  
**Date:** 2026-11-10  
**Target Specification:** `docs/briefs/build-06.md` & `docs/REVIEW-1.md`

We resolved all builder-owned review findings (1, 2, 3 [CLI], 4, 5, 7, 8, 9, 10, 12, 13 [engine], 15, and the follow-up on `engine/benchmarks.py`) across `src/tokenwatt/` and corrected reference data in `data/reference/throughput_benchmarks.csv`, strictly adhering to file ownership without modifying `tests/` or `src/tokenwatt/app/` or `src/tokenwatt/ai/`.

### 8.1 Reference Data Hardware Correction (`data/reference/throughput_benchmarks.csv`)
- Corrected lines 5 & 6 in `data/reference/throughput_benchmarks.csv` from `H100 SXM` to `H200`. NVIDIA Technical Blog Table 1 explicitly cites DGX H200 (Hopper TP1 FP8) for the Llama 3.3 70B measurements (51.14 and 134.38 tokens/s).

### 8.2 Throughput Benchmark Lookup Engine (`src/tokenwatt/engine/benchmarks.py`)
- **Shared Lookup & Clean Signature**: Standardized on `lookup(conn, *, model_id=None, gpu_name=None, num_gpus=1, precision=None, params_b=None, model_family=None)` while preserving backwards compatibility for positional arguments.
- **Strict Verification Rules**: Requires normalized model family and version, parameter count (within $\pm 0.1\text{B}$), precision, physical GPU, GPU count, and metric scope all to match and be known. If model identity is unspecified or unknown, or any dimension diverges, the match is classified as `proxy` with explicit difference tracking in `differences: list[str]`.
- **Strict Precision Distinction**: Enforced `BF16 != FP16` in `is_same_precision()`. A BF16 workload matching an FP16 benchmark row is now correctly tagged as `proxy` with `precision: FP16 vs BF16`.
- **Linear Scaling Guards**: Strictly prohibited linear GPU scaling unless the benchmark row is explicitly a per-GPU aggregate measurement (`is_per_gpu` and `is_aggregate`, e.g. batch size 64). Single-stream batch=1 decode rows and whole-node aggregate rows are never scaled linearly. When scaled, `(scaled to N GPUs)` is added to the metric scope and `differences`.
- **Hardware Architecture Compatibility**: Added `are_compatible_gpus()` defining valid architecture families (Hopper: H100, H200; Ampere: A100, RTX 3090; Ada: RTX 4090). When looking up H100 SXM for Llama 3.3 70B, the H200 row is matched as a proxy with difference `GPU: H200 vs H100 SXM`. Unrelated hardware returns `None` to prompt the user for `--tps`.

### 8.3 Unified Hardware Offer Selection & Scoping (`src/tokenwatt/storage.py`)
- **Latest Snapshot Scoping**: Scoped all offer selection queries to the latest successful ingestion snapshot via `fetched_at = (SELECT MAX(fetched_at) FROM gpu_offers WHERE dph_total > 0)`. Upserting higher-priced offers in a subsequent sync immediately retires older offers from previous syncs.
- **Exact GPU Identity & Count**: Enforced exact name matching via `LOWER(TRIM(gpu_name)) = LOWER(TRIM(?))` and explicit count `num_gpus = ?`. Eliminated substring LIKE matching that previously allowed `RTX 4090` to match `RTX 4090D` or drop the GPU count.
- **Unified Function**: Consolidated selection into `find_feasible_offers()` returning `FeasibleOffersResult` (a hybrid container behaving as a 3-element tuple for unpacking and as an iterable list of `GpuOffer`s for loops). Re-wired `get_cheapest_offer()` to delegate to `find_feasible_offers()`.
- **LIKE Metacharacter Escaping**: Updated `list_models()` to escape SQL LIKE metacharacters (`%`, `_`, `\`) with `ESCAPE '\'`. Searching for `%` now searches for literal `%` rather than returning all catalog records.

### 8.4 Ingestion Fetcher Hardening (`src/tokenwatt/fetchers/`)
- **OpenRouter Fetcher (`openrouter.py`)**:
  - Response envelope validation: requires a dictionary with a `"data"` list; malformed envelopes raise `FetchError`.
  - Row validation: rejects missing, malformed (e.g. `"oops"`), negative, or non-finite prices per row without spoiling adjacent valid rows. Preserves explicitly valid zero prices (`0.0`).
  - Rate limiting & HTTP audit: parses `Retry-After` header on HTTP 429 and applies backoff; records HTTP status code and latency on exceptions.
- **Vast.ai Fetcher (`vastai.py`)**:
  - Response envelope validation: requires a dictionary with an `"offers"` list.
  - Row validation: rejects offers with missing, non-positive, or non-finite `dph_total` or `gpu_ram`.
  - Rate limiting & HTTP audit: honors `Retry-After` on HTTP 429 and preserves error latency/status.

### 8.5 Command-Line Interface Hardening (`src/tokenwatt/cli.py`)
- **Sync Failure Reporting**: Catch fetch errors in `cmd_sync`, record failed attempts into `fetch_log` with status code and latency, and return non-zero exit code (`1`) on failure.
- **Domain Validation for CLI Arguments**: Added custom argparse validators: `valid_positive_float` (`--tps`), `valid_positive_int` (`--gpus`), `valid_prompt_ratio` (`--prompt-ratio` in $[0.0, 1.0]$), `valid_utilization` (`--utilization` in $[0.05, 1.00]$), `valid_pue` (`--pue` $\ge 1.0$), and `valid_nonnegative_float` (`--w-in` $\ge 0$). `parse_token_count` rejects non-finite, negative, or invalid shorthand formats with argparse errors (`SystemExit`).
- **Pre-Execution VRAM Feasibility in Compare**: Computes VRAM requirements and verifies candidate node feasibility before checking throughput benchmarks. Infeasible hardware selections output the explicit VRAM shortfall reason without exiting prematurely at missing throughput. Unknown models or models without parameter counts exit with informative errors instead of inventing default models.
- **Breakeven Constraints & Free API**: Preserves explicit `--gpu` and `--gpus` constraints; evaluates hardware feasibility and suppresses self-host savings when candidate node VRAM is insufficient; handles free commercial APIs ($P_{\text{eff}} == 0$) by displaying `"no finite break-even (API is free)"` and omitting infinite values from volume sample lists to avoid `OverflowError`. Requires explicit `--tps` or known benchmark when throughput is absent.

### 8.6 Sizing & Cost Engine Boundary Arithmetic (`src/tokenwatt/engine/`)
- **`nodes_needed()` Relative Epsilon (`sizing.py`)**: Replaced absolute subtraction with relative epsilon `5e-10 * ratio`. Prevents IEEE 754 floating-point overshoot (<1e-9) from triggering extra nodes on exact multiples while accurately provisioning 2 nodes for single-token surplus loads (`1,000,000,001 / 1e9 -> 2`).
- **Cost Parity Threshold (`cost.py`)**: Unified the comparison parity threshold to a consistent $0.005 (half a cent) across `compare()` and `volume_table()`.
- **Zero-Load & Free API Handling (`cost.py`)**: In `volume_table()`, handled free models ($P_{\text{eff}} = 0$) gracefully with `"API (free)"` and skipped non-finite volume inputs.

### 8.7 Suite Verification
- Ran `.venv/bin/pytest -q` inside `/home/cristhian/Documents/bus216f-team-project`:
  - **150 collected**: **137 passed, 13 xpassed in 3.50s**.
  - All 15 regression tests in `tests/test_review1_regressions.py` passed.

---

## 9. Build Step 7: Fixes from Independent Code Review Round 2 (`docs/REVIEW-2.md`)

**Author:** `agy8132b` (Builder Role)  
**Date:** 2026-11-10  
**Target Specification:** `docs/briefs/build-07.md` & `docs/REVIEW-2.md`

We resolved all builder-owned REVIEW-2 findings (1 and 8) and all "Not fixed / Partly fixed" items from the REVIEW-1 verification section across `src/tokenwatt/engine/`, `src/tokenwatt/storage.py`, `src/tokenwatt/fetchers/`, and `src/tokenwatt/cli.py`, strictly adhering to file ownership without touching `tests/`, `src/tokenwatt/app/`, or `src/tokenwatt/ai/`.

### 9.1 Benchmark Evidence Completeness & Identity (`src/tokenwatt/engine/benchmarks.py`)
- **Incomplete Reference Rows (Finding 1)**: Incomplete benchmark rows in the database (e.g. only `gpu_name` and `tokens_per_second` with missing model, precision, parameters, scope, or citation) can NEVER earn `"verified"`. Every verification dimension must be present and valid on BOTH target workload and reference row; missing evidence on either side is recorded in `differences` and forces a `proxy` label.
- **Exact Parameter Count Identity**: Eliminated the loose $\pm 0.1\text{B}$ tolerance that erroneously allowed 70.05B workloads to verify against 70.0B benchmarks. Exact parameter identity now requires $|r_{\text{params}} - \text{target}_{\text{params}}| \le 10^{-4}$.
- **Strict Model Family & Version Extraction**: Replaced prefix matching in `extract_model_family()` with word-boundary regular expressions (`\bllama[-\s]*(\d+(?:\.\d+)?)\b`). Slugs such as `llama-3.10-70b` now extract `Llama 3.10` and correctly fail exact match against `Llama 3.1`.
- **Validation of Rates**: Non-positive ($\le 0$) and non-finite (`inf`, `NaN`) throughput values are filtered before ranking.
- **Distinct Hardware Dimensions**: Expanded `BenchmarkMatch` to distinguish reference hardware (`source_gpu_name`, `source_num_gpus`) from target requirements (`num_gpus`, `target_num_gpus`).

### 9.2 Plain Dataclass Offer Selection (`src/tokenwatt/storage.py`)
- **Removal of Opcode Inspection (Finding 8)**: Completely removed frame bytecode inspection (`inspect.currentframe().f_back`, `dis.get_instructions`, `frame.f_lasti`) from `storage.py`.
- **Clean Result Dataclass**: Introduced standard `@dataclass class OfferSelection(offer, alternatives, rule_text)` (with alias `FeasibleOffersResult = OfferSelection`):
  - Provides explicit named fields (`offer`, `alternatives`, `rule_text`, and backward-compatible aliases `best`, `alts`, `rule`).
  - Provides an explicit `offers` collection property (`[offer] + alternatives`).
  - Supports standard 3-element unpacking `best, alts, rule = find_feasible_offers(...)`.
  - Is a plain dataclass (`isinstance(res, tuple)` is strictly `False`).
  - Supports legacy iteration via lightweight `AlternativesList` and `RuleStr` proxies without bytecode inspection.
- **Preserving Explicit Constraints in Fallbacks**: If `--gpus 99` is requested and no catalog offers match, synthetic fallback estimates preserve `num_gpus=99` rather than defaulting to 2 GPUs.

### 9.3 SPEC Example & Unit Cost Compliance (`src/tokenwatt/cli.py` & `src/tokenwatt/engine/cost.py`)
- **SPEC `sync --source` Option**: Added `--source` flag to `tokenwatt sync` (`choices=["all", "openrouter", "vastai"]`, default `"all"`), fulfilling the exact example from SPEC §6.1 (`tokenwatt sync --source all`).
- **Zero Token Unit Cost**: When daily token volume is zero ($T_{\text{total}} = 0$), normalized unit costs (`api_cost_per_1m` and `self_cost_per_1m`) are now `None` (rendered as `"N/A"` in the CLI) instead of $0.0000/1M.
- **Zero Equivalent Load & Break-Even Feasibility**: When $T_{\text{eq}} \le 0$ or $\alpha_{\text{mix}} \le 0$, 1-node break-even volume is unavailable (`float("inf")`) and break-even feasibility is marked `False`.
- **Parity Verdict Consistency**: Unified comparison verdict in `compare()` so that when $|savings| < 0.005$, `cheaper = "parity"` and CLI prints `COST PARITY`, identical to `volume_table()`.

### 9.4 Whole-Card VRAM Rounding (`src/tokenwatt/fetchers/vastai.py` & `storage.py`)
- Standardized VRAM conversion to strictly follow SPEC §3.2 line 104:
  $$M_{\text{gpu}} = \text{round}(\text{gpu\_ram}_{\text{MB}} / 1024.0), \quad M_{\text{node}} = N_{\text{gpu}} \times M_{\text{gpu}}$$
  A 49,140 MB card rounds cleanly to 48.0 GB (rather than 47.988 GB).

### 9.5 Machine-Precision Boundary Handling & Domain Validation (`src/tokenwatt/engine/sizing.py`)
- **`nodes_needed()` Boundary Arithmetic**: Replaced relative percentage epsilon with an excess-token threshold ($< 0.01$ tokens) above the integer floor multiple. Infinitesimal float multiplication noise ($10^{10} \times (1 + 10^{-13})$) rounds to 1 node, while authentic single-token boundary crossings (`1,000,000,001` or `10,000,000,001`) reliably provision 2 nodes.
- **Engine Boundary Domain Validation**: Added strict validation in `node_capacity_per_day()` and `compare()` ensuring `tokens_per_second` is finite and positive, `tdp_watts` is non-negative, and `params_b` is positive.

### 9.6 CLI Breakeven Provenance (`src/tokenwatt/cli.py`)
- Changed `--tps` default in `breakeven` to `None`.
- Automatically queries the benchmark catalog for feasible configurations and displays explicit throughput provenance badges (`[VERIFIED: ...]`, `[PROXY: ...]`, or `(user assumption)`).
- If no benchmark exists, exits cleanly with code 1 and requests `--tps <tokens/s>`.

### 9.7 Suite Verification
- Ran `.venv/bin/pytest -q` inside `/home/cristhian/Documents/bus216f-team-project`:
  - **157 collected**: **154 passed, 3 xpassed in 4.89s**.
  - All three review regression tests (`test_review2_finding_01`, `test_review2_finding_06`, `test_review2_finding_08`) in `tests/test_review2_regressions.py` passed / xpassed.



