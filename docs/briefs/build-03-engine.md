# Build step 3: package skeleton, engine and fetchers (builder) + tests (tester), in parallel

Spec: docs/SPEC.md (Draft v2). The user decided: published verified benchmarks only, nobody rents hardware.
agy0924 is rebuilding data/reference/throughput_benchmarks.csv right now, so code must NOT hard-code any
throughput number: throughput is always an input (from the table, or typed by the user as an assumption).

Project root: /home/cristhian/Documents/bus216f-team-project/. Python 3.12. No git commits.
Keep the code plain and explainable for business-analytics students: functions with docstrings and units,
dataclasses, no clever metaprogramming. Every formula function cites its SPEC section in the docstring.

## Shared interface contract (both agents code against exactly this)
src/tokenwatt/models.py (dataclasses):
- Workload(tokens_in_per_day: float, tokens_out_per_day: float)
- ApiModel(id: str, name: str, price_prompt: float, price_completion: float, context_length: int|None,
  params_b: float|None)            # prices in USD per token
- GpuSpec(gpu_name: str, vram_gb: float, tdp_watts: float)
- GpuOffer(id: int, gpu_name: str, num_gpus: int, gpu_ram_gb: float, total_vram_gb: float, dph_total: float,
  reliability: float|None, geolocation: str|None)
- Assumptions(utilization: float = 0.5, w_in: float = 0.1, vram_headroom: float = 1.2, pue: float = 1.25,
  grid_kg_per_kwh: float = 0.348, idle_fraction: float = 0.30)
- ComparisonResult(... every intermediate number from SPEC 3.6 tables: api_cost_day, api_cost_month,
  api_cost_per_1m, p_eff, t_total, t_eq, required_vram_gb, feasible, node_capacity_day, nodes,
  self_cost_day, self_cost_month, self_cost_per_1m, savings_day, breakeven_volume_1node,
  breakeven_feasible_1node, load_factor, energy_kwh_day, co2_kg_day, cheaper: "api"|"self-host")
src/tokenwatt/engine/sizing.py
- bytes_per_param(precision: str) -> float          # fp16/bf16=2, fp8/int8=1, int4/awq=0.5; ValueError otherwise
- required_vram_gb(params_b, precision, headroom=1.2) -> float
- is_feasible(node_vram_gb, required_gb) -> bool
- output_equivalent_tokens(tokens_in, tokens_out, w_in=0.1) -> float
- node_capacity_per_day(tokens_per_second, utilization) -> float   # ValueError if utilization not in [0.05, 1]
- nodes_needed(t_eq, capacity_per_day) -> int       # ceil; 0 tokens -> 0 nodes; ValueError if capacity <= 0
src/tokenwatt/engine/cost.py
- api_cost_per_day(tokens_in, tokens_out, price_in, price_out) -> float
- self_host_cost_per_day(nodes, dph_total) -> float
- cost_per_million(cost_per_day, tokens_per_day) -> float   # ValueError on 0 tokens
- effective_price(api_cost_day, tokens_total) -> float
- breakeven_volume_1node(dph_total, p_eff) -> float
- compare(workload: Workload, api: ApiModel, offer: GpuOffer, params_b: float, precision: str,
  tokens_per_second: float, tdp_watts: float, a: Assumptions = Assumptions()) -> ComparisonResult
- volume_table(api, offer, tokens_per_second, input_share, volumes: list[float], a) -> list[dict]
src/tokenwatt/engine/carbon.py
- load_factor(utilization, idle_fraction=0.30) -> float      # 0.30 + 0.70*U
- energy_kwh_per_day(nodes, num_gpus, tdp_watts, utilization, pue=1.25, idle_fraction=0.30) -> float
- co2_kg_per_day(kwh_per_day, grid_kg_per_kwh=0.348) -> float
src/tokenwatt/fetchers/openrouter.py: parse_models(payload: dict) -> list[ApiModel];
  fetch_models(timeout=20, retries=3) -> dict (raw payload; raises FetchError with a clear message)
src/tokenwatt/fetchers/vastai.py: parse_offers(payload: dict) -> list[GpuOffer] (MB -> GB = /1024);
  fetch_offers(timeout=20, retries=3) -> dict
src/tokenwatt/fetchers/__init__.py: class FetchError(Exception)

## agy8132b (Builder): implement src/ only
1. pyproject.toml (src layout, package `tokenwatt`, console script `tokenwatt = tokenwatt.cli:main`,
   deps: requests, pandas, rich; optional extras: app = streamlit, plotly; ai = google-genai; dev = pytest).
   Create .venv with python3.12 and `pip install -e ".[dev]"`. .gitignore (.venv, *.db, .env, __pycache__).
2. Everything in the contract above, plus src/tokenwatt/storage.py: SQLite schema from SPEC section 4,
   init_db(path), upsert_models, upsert_offers, load_reference_csvs(data/reference), log_fetch, queries.
3. src/tokenwatt/cli.py with argparse: `sync` (live fetch -> DB; `--offline` loads data/samples instead),
   `models --search`, `compare`, `breakeven`, matching SPEC section 6 output (rich tables OK). Token
   arguments accept 20M / 500k / 1.5B. If no verified benchmark exists for the model/GPU, `compare` requires
   `--tps <tokens/s>` and prints "throughput is a user assumption".
4. Run your own smoke test: `tokenwatt sync --offline`, `tokenwatt models --search llama`, a `compare` with
   `--tps 580` matching SPEC Example 2. Do not write tests in tests/ (the tester owns tests/).
5. Write docs/BUILD-NOTES.md: what you built, how to run, anything in the contract you had to change (and why).

## agy0924b (Tester / Auditor): implement tests/ only (do not edit src/)
1. tests/test_sizing.py, tests/test_cost.py, tests/test_carbon.py: assert every number in SPEC 3.6 Examples
   1-3 (use pytest.approx with sensible tolerances) via the contract functions and compare(); edge cases
   (0 tokens, utilization out of range, unknown precision, infeasible VRAM, exact multiples for ceil).
2. tests/test_fetchers.py: build trimmed fixtures in tests/fixtures/ from data/samples/*.json; test parsing
   (price strings -> floats, MB -> GB, missing fields), and fetch_* error handling with requests mocked
   (monkeypatch or unittest.mock; no real network in tests).
3. tests/test_cli.py: run the CLI via subprocess or main(argv) against a temp DB loaded offline.
4. When agy8132b's code exists (poll for src/tokenwatt/engine/cost.py every few minutes), run
   `.venv/bin/pytest -q` and write docs/TEST-REPORT.md: pass/fail per test, and an AUDIT section listing any
   bug you find in src/ (file:line, input, expected vs actual). Report bugs; do not fix src/ yourself.

Both: append to docs/ai-log/<your-name>.md. Reply only DONE and the path of your report (or NEED: ...).
