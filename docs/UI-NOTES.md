# TokenWatt dashboard (UI notes)

## Run
```bash
.venv/bin/pip install -e ".[app]"
.venv/bin/tokenwatt sync --offline        # optional; the app seeds itself from data/samples if the DB is empty
.venv/bin/streamlit run src/tokenwatt/app/streamlit_app.py
# or via Makefile:
make app
```
DB: `tokenwatt.db` in the project root (override with `TOKENWATT_DB`). No API key is needed.  
Local LLM (optional): start in a separate terminal with `./scripts/run_local_llm.sh` (listens on `http://127.0.0.1:8765/v1`; override port/endpoint via `TOKENWATT_LLM_PORT` or `TOKENWATT_LLM_BASE_URL`).

## Files (`src/tokenwatt/app/`)
- `streamlit_app.py`: page layout, inputs, chart, panels, and the GenAI Sizing Assistant tab. All math is called from `tokenwatt.engine` (and `tokenwatt.ai` for extraction/memo).
- `data.py`: DB connection, freshness, sync (offline / live), shared offer selection (`pick_offer` -> `storage.find_feasible_offers`), benchmark lookup with provenance label.
- `explain.py`: rows of the "Show the math" table (formula with your numbers, value, SPEC section).
- `fmt.py`: number formatting (money 2 dp, $/1M 4 dp, thousands separators).

## On screen
- **Sidebar**: model, prompt/completion tokens per day (full numbers, `= 20M` caption), GPU type and count (cheapest feasible Vast.ai offer from the latest snapshot), precision (`fp16`, `bf16`, `fp8`, `int8`, `int4`, `awq`), utilization, `w_in`, PUE, grid region, throughput, data freshness + `Sync now` / `Load offline sample data`.
- **Throughput label**: `🟢 verified` (same model family & version, params, precision, GPU, GPU count), `🟡 proxy` (closest published figure, listing every difference), or `🔴 user assumption` (no data, or "Override throughput" ticked). Source link shown when present.
- **Verdict strip**: API vs self-host per day and per month, which is cheaper and by how much (or `Parity` when `|diff| < $0.0001`).
- **Break-even chart**: linear API line, discrete self-host step function starting at `$0` for volume `0`, current workload marker, 1-node break-even diamond, optional log x-axis.
- **Sizing and footprint**: VRAM required vs node, nodes needed, capacity per node, `T_eq`, electricity kWh/day, Scope 2 `CO2e` kg/day & kg/month (informational; Vast.ai pricing includes power).
- **Show the math**: 22 rows, each with substituted formula, value, and `docs/SPEC.md` section.
- **Infeasible node**: verdict strip and sizing panel show the exact VRAM shortfall (`not feasible`) instead of costs; self-host curve and green break-even marker are hidden.
- **Sizing assistant (AI) tab**: plain-English workload input -> Auto / Rules only / Local LLM extraction -> Audit Computation trace + Extracted Quantities -> editable form with targeted correction flags -> "Use these inputs" -> Dashboard sync + deterministic Engine Memo + "How accurate is the extractor?" (`docs/eval/SUMMARY.md`).
- **Sync now**: calls the OpenRouter and Vast.ai fetchers; on network failure shows the error and retains cached data.

## Build 10 changes (final UI & AI integration hardening)
- **Unified offer selection (`app/data.py:pick_offer`)**: Replaced custom SQL with delegation to `storage.find_feasible_offers`. The dashboard now honors the latest successful fetch snapshot (`MAX(fetched_at)`), enforces VRAM feasibility filtering (surfacing the largest node on VRAM shortfall so the UI explains the deficit), prefers `reliability >= 0.95` with an explicit fallback note when relaxed, and maps synthetic `id=0` fallbacks to `(None, "")` for missing-offer error messages.
- **Provider selection & endpoint probing (`app/streamlit_app.py`)**:
  - Updated `PROVIDER_CHOICES["Local LLM"] = "local-llm"` (instead of generic `"openai"`), routing cleanly to `LocalLlmProvider`.
  - Added `configured_llm_url()` and `local_llm_reachable()` probing `<TOKENWATT_LLM_BASE_URL>/models` (default `http://127.0.0.1:8765/v1`) without mutating `os.environ`. Supports custom ports via `TOKENWATT_LLM_PORT` / `TOKENWATT_LLM_BASE_URL`. Displays a clear startup hint (`scripts/run_local_llm.sh`) only when unreachable.
- **Transparent `utilization_assumed` & partial extraction warnings**:
  - When `ex.utilization_assumed` is `True` and utilization is valid, displays a clear info banner (`"Utilization assumed at 50% (not stated in text)"`) and slider caption without triggering a false `"Needs correction"` warning.
  - When an extraction succeeds partially (e.g., valid prompt tokens with missing completion tokens, or valid completion tokens with missing model), retains the extracted non-zero values in the editable form and emits targeted field-level `"Needs correction"` captions.
- **Audit trace & accuracy disclosure**: Surfaces `ex.audit_formula` (`Audit Computation`), `ex.raw_volume` (`Extracted Quantities`), `ex.latency_s`, and renders `docs/eval/SUMMARY.md` inside `"How accurate is the extractor?"`.

## Verified (AppTest + Playwright headless Chromium)
- **Automated UI Suite (`tests/test_streamlit_app.py`)**: **10/10 tests pass** (part of `226 passed` in `.venv/bin/pytest -q tests`), covering SPEC Example 2 defaults (`API per day` = `$18.00`), infeasible RTX 4090, zero-load chart, empty DB recovery, `pick_offer` delegation, `utilization_assumed`, partial volume retention, `Local LLM` unreachable fallback, and custom `TOKENWATT_LLM_BASE_URL` reachability.
- **Headless Chromium Playwright E2E Verification**:
  - Default dashboard (`docs/ui/dashboard-1440.png` refreshed 2026-11-13, `docs/ui/dashboard-1024.png`): 70B INT8, 20M/5M, 4x A100 SXM4, 580 tok/s assumption renders API **$18.00/day** (`$540.00/month`), Self-host **$38.47/day** (`$1,154.13/month`), 1 node, `84.0 GB` required VRAM, `31.20 kWh/day`, `10.86 kg CO2e/day`.
  - Rules & fallback assistant flows (`docs/ui/assistant-1440.png` refreshed 2026-11-13, `docs/ui/assistant-fallback-1440.png`).
  - **Live Local LLM (`Qwen2.5-3B-Instruct`) E2E flow (`docs/ui/assistant-llm-1440.png`, captured 2026-11-13)**: Verified live extraction against the local server (`Extractor used: LLM (local-llm)`, `4.43 s` latency, `20 req/min x 60 x 12 h x 900 = 12,960,000 prompt tokens/day; 20 req/min x 60 x 12 h x 180 = 2,592,000 completion tokens/day`, `"Use these inputs"` -> `"Sidebar updated"` + deterministic Executive Memo).

## Remaining minor gaps (honest disclosure)
- **Docker CLI unavailable locally**: `Dockerfile` was updated in Build 10 to seed `TOKENWATT_DB=/app/tokenwatt.db`, copy `docs/eval/SUMMARY.md`, and configure `TOKENWATT_LLM_BASE_URL=http://host.docker.internal:8765/v1`, but `command -v docker` is absent in this workspace so container image build/run remains to be verified on a Docker-enabled host.
- **Live network sync in Streamlit**: Automated UI tests run against offline SQLite snapshots; live OpenRouter/Vast.ai HTTP calls via the UI `Sync now` button were not run under pytest (fetcher HTTP retry/error handling is unit-tested in `tests/test_fetchers.py`).
- **UI memo generation & model filtering**: The AI tab renders the deterministic engine template (`generate_memo(res, None, model.name)`) directly rather than invoking an extra LLM polish pass; models without a known parameter count are excluded from the self-hosting selector; GPUs absent from `gpu_specs` default to `400 W` TDP with an explicit caption note.
