# TokenWatt: Test Suite Report & Codebase Audit
**Authors / Auditors:** `agy0924b` (Builds 3–9), Build 10 Verification Wave (`blind-eval-qa`, `ai-nlp-engineer`, `backend-ui-engineer`, `docs-presentation-lead`)  
**Date:** 2026-11-14 (Build Step 10 Final)  
**Target Package:** `tokenwatt` (BUS216F Python II Team Project)  
**Environment:** Linux, Python 3.12.3, pytest 9.2.0  
**Test Suite Path**: `tests/` (verified 2026-12-07 on macOS Python 3.12.16, pytest 9.2.0: 226 passed)

---

## 1. Executive Summary

| Metric | Build Step 5 | Build Step 6 | Build Step 7 | Build Step 9 | Build Step 10 (Final) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Total Tests Collected** | 116 | 150 | 154 | 166 | **226** | **Full Suite Collected** |
| **Passing Tests** | 116 | 150 | 151 | 166 | **226** | **100% ALL TESTS PASS** |
| **XFail Tests** | 0 | 0 | 3 | 0 | **0** | **All Fixes Landed & Verified** |
| **Failed / Errored Tests** | 0 | 0 | 0 | 0 | **0** | **ZERO FAILURES** |
| **Execution Duration** | 1.82s | 3.55s | 4.04s | 6.11s | **6.14s** | **Verified Live (`.venv/bin/pytest -q tests`)** |
| **SPEC 3.6 Examples 1–3** | Exact float | Exact float | Exact float | Exact float | **Exact float** | **PASS** |
| **REVIEW-1 Regressions** | Initial check | 15 PASS | 15 PASS | 15 PASS / 0 XFAIL | **15 PASS / 0 XFAIL** | **100% RESOLVED** |
| **REVIEW-2 Regressions** | Not covered | Not covered | 1 PASS / 3 XFAIL | 4 PASS / 0 XFAIL | **4 PASS / 0 XFAIL** | **100% RESOLVED** |
| **REVIEW-3 Regressions** | — | — | — | — | **27 PASS / 0 XFAIL** | **DELIVERED & VERIFIED** |
| **AI Build 10 Hardening** | — | — | — | — | **16 PASS** | **DELIVERED & VERIFIED** |
| **Streamlit AppTest UI** | 1 smoke | 4 PASS | 4 PASS | 4 PASS | **10 PASS** | **DELIVERED & VERIFIED** |
| **Held-Out / Blind Eval Sets** | None | `heldout` (15) | `heldout` (15) | + `blind4` (12) | **6 sets / 79 cases** (`+blind5`) | **DELIVERED & SCORED** |

In Build Step 10 (Final), the team verified the entire codebase across **226 passing pytest tests (`0` failed, `0` xfail, 6.14s)** and a 79-case AI extraction benchmark (`docs/eval/SUMMARY.md`):
1. **`tests/test_ai_build10.py` (16 tests):** Verifies model-size masking, compound shifts, weekday operating denominators, open-class nouns & headcount filtering, shared periods, nullable `model_mention` schema rules, partial extraction preservation without fallback, bogus model rejection, `utilization_assumed` across both paths, memo slot-swap & verdict-flip rejection, and versioned model disambiguation.
2. **`tests/test_review3_regressions.py` (27 tests):** Regression suite covering `REVIEW-2` residual items (`#3`, `#4`, `#6`) and `REVIEW-3` architectural contracts, including `app/data.py:pick_offer` delegation to `storage.find_feasible_offers`.
3. **`tests/test_streamlit_app.py` (10 tests):** Expanded from 4 to 10 headless `AppTest` cases covering `pick_offer` delegation, `utilization_assumed` info surfacing, partial prompt-only/completion-only retention, `Local LLM` radio choice (`local-llm`) without `os.environ` mutation, and reachable `TOKENWATT_LLM_BASE_URL` health checks.
4. **Fresh Blind Dataset (`docs/eval/blind5-cases.json`):** Delivered 12 brand-new, hand-calculated blind workloads (`blind5-01` through `blind5-12`) prior to Phase C evaluation.

---

## 2. Test Execution Breakdown by Module (226 Tests Total)

### 2.1. `tests/test_ai_build10.py` (16 Tests — All Passed)
Verifies Build 10 AI extraction, schema validation, CLI partial handling, and memo hardening (`src/tokenwatt/ai/`, `cli_ai.py`):
* Model sizes (`7B`, `8B`, `70B`, `72B`) never treated as billion-token quantities.
* Compound shifts (`two 6-hour processing shifts`, `three 8-hour support shifts`, spelled-out hours) and weekday spans (`Monday through Saturday`, 5/6/4-day business/operating weeks).
* Open-class countable request nouns and headcount filtering (`team of 25 analysts`).
* Shared trailing/leading periods, `BF16` / `AWQ`, flexible latency (`1.3-second`, `800-ms SLA`, `latency budget is 0.9s`), target vs. peak burst utilization, `key=value`, and `<num> tokens of <role>` phrasings.
* `WORKLOAD_JSON_SCHEMA` allowing nullable `model_mention` while requiring numeric `requests` in `per_request`.
* Partial LLM extraction retaining prompt tokens when completion tokens are `None` (without dropping valid data via fallback), bogus model rejection vs. null model acceptance, and zero+zero rejection.
* `utilization_assumed` visibility on CLI `assist`, partial missing-completion CLI handling, memo currency/kWh/CO2 slot-swap rejection + verdict inversion fallback, and versioned model disambiguation (`Gemma 2 vs 3`, `Qwen 2.5 vs 3`, `Llama 3.1/3.2/3.3`, `Phi-4`, `Mistral Nemo`, `Mixtral 8x22B`).

### 2.2. `tests/test_ai_extract.py` (19 Tests — All Passed)
Verifies foundational natural language extraction (`src/tokenwatt/ai/`): unit parsing (`20M`, `500k`), canonical model mapping, precision/utilization parsing, independent periods, multiplier patterns, time conversions, LLM fallback on garbage/invalid JSON, memo verification, unconfigured provider error handling, and SPEC Section 7.4 tolerances.

### 2.3. `tests/test_ai_normalize.py` (9 Tests — All Passed)
Verifies `src/tokenwatt/ai/normalize.py`: `parse_number`, `normalize_period`, `compute_daily_volume` across `daily_totals` (including independent prompt/completion periods) and `per_request` (rates, shifts, seconds, weeks), end-to-end `normalize_workload`, and legacy dict normalization.

### 2.4. `tests/test_ai_rules_build9.py` (11 Tests — All Passed)
Verifies Build 9 rules generalization and evaluator logging: forward/reversed ms/s latency, BF16 preservation, labelled default utilization, continuous 24h per-second rates, monthly rates, hyphenated `N-token answer/reply/response`, completion synonyms, weekly working-day denominators, missing-quantity validation notes, evaluator `ai_log` persistence, and null expected field scoring.

### 2.5. `tests/test_benchmarks.py` (5 Tests — All Passed)
Verifies `src/tokenwatt/engine/benchmarks.py:lookup(...)` and `BenchmarkMatch`: proxy vs. verified classification (`Llama 2` vs `Llama 3.1`, `FP8` vs `INT8`), exact verified match, canonical family extraction, precision compatibility (`BF16 != FP16`), and nonexistent GPU returning `None`.

### 2.6. `tests/test_carbon.py` (14 Tests — All Passed)
Tests `src/tokenwatt/engine/carbon.py`: load factor scaling ($U=0.0 \rightarrow 0.30$, $U=0.50 \rightarrow 0.65$, $U=1.0 \rightarrow 1.00$), daily electricity draw across SPEC Examples 1–3 (`8.78`, `15.60`, `46.80` kWh/day), and EPA eGRID Scope 2 emissions (`0.348 kg CO2e/kWh`).

### 2.7. `tests/test_cli.py` (17 Tests — All Passed)
Tests `src/tokenwatt/cli.py` with isolated temporary SQLite databases: shorthand token parsing, `sync --offline`, `models --search`, `compare`, `breakeven`, non-zero exit codes on missing benchmarks/invalid inputs, and exact provenance labels.

### 2.8. `tests/test_cost.py` (13 Tests — All Passed)
Canonical verification of `src/tokenwatt/engine/cost.py` against SPEC 3.6 Examples 1–3: API daily costs (`$0.2750`, `$18.0000`, `$180.0000`), self-host rental rates (`$8.40`, `$38.40`, `$115.20`), unit costs per 1M tokens, 1-node break-even thresholds, and step-function volume tables.

### 2.9. `tests/test_fetchers.py` (9 Tests — All Passed)
Tests OpenRouter and Vast.ai ingestion clients (`src/tokenwatt/fetchers/`) with local fixtures (`tests/fixtures/`): string price conversion, MB-to-GB VRAM normalization, malformed row isolation, and mocked 3x exponential retry backoff raising `FetchError`.

### 2.10. `tests/test_formatting_and_offers.py` (6 Tests — All Passed)
Tests accounting currency formatting (`-$20.47`), `find_feasible_offers` VRAM/reliability filtering & ascending sort, and CLI `--show-offers` rendering.

### 2.11. `tests/test_infeasible_nodes.py` (2 Tests — All Passed)
Tests `compare()` and CLI display when node VRAM is insufficient (`feasible=False`, `nodes=0`, `self_cost_day=None`, `savings_day=None`, `cheaper="api"`, explicit `infeasible_reason`).

### 2.12. `tests/test_review1_regressions.py` (15 Tests — All Passed)
Verifies all 15 findings and follow-ups from `docs/REVIEW-1.md`.

### 2.13. `tests/test_review2_regressions.py` (4 Tests — All Passed)
Verifies `docs/REVIEW-2.md` findings `#1` (incomplete benchmark row cannot earn `verified`), `#6` (App & CLI handle `None`/out-of-range utilization safely), and `#8` (`find_feasible_offers` returns plain `OfferSelection` dataclass without bytecode inspection).

### 2.14. `tests/test_review3_regressions.py` (27 Tests — All Passed)
Comprehensive regression suite for `docs/REVIEW-3.md` and `REVIEW-2` residual items:
* **Memo Verification & Verdict Consistency (5 tests):** Rejects mutated figures or extra numbers (`verify_polished_memo_numbers`) and prevents verdict inversion across `api`, `self-host`, and `parity` (`generate_memo`).
* **Extractor Payload Validation & Null Model Handling (15 tests, incl. 12 parameterized invalid payloads):** Accepts valid `null` `model_mention` cleanly (`is_fallback == 0` in `ai_log`) while rejecting negative, `NaN`, `inf`, zero+zero, invalid precision, out-of-range utilization, or non-positive latency payloads (falling back to `rules` with `is_fallback == 1`).
* **Unstated Utilization Flagging (4 tests):** Confirms `utilization_assumed=True` + `"assumed 50%, not stated"` when utilization is omitted and `utilization_assumed=False` when stated, on both `normalize_workload` and `extract_workload`.
* **Dashboard Offer Delegation (3 tests):** Confirms `app/data.py:pick_offer` delegates directly to `storage.find_feasible_offers`, honors latest fetch snapshot (`MAX(fetched_at)`), filters insufficient VRAM while surfacing largest offer on shortfall, and prefers `reliability >= 0.95` with explicit fallback note.

### 2.15. `tests/test_sizing.py` (49 Tests — All Passed)
Verifies `src/tokenwatt/engine/sizing.py`: precision byte mappings (`fp16`/`bf16` 2.0, `fp8`/`int8` 1.0, `int4`/`awq` 0.5), 20% VRAM headroom, $w_{\text{in}}=0.10$ load weighting, daily capacity scaling, and relative/excess-token boundary ceiling arithmetic.

### 2.16. `tests/test_streamlit_app.py` (10 Tests — All Passed)
Headless Streamlit UI suite via `streamlit.testing.v1.AppTest` against isolated temporary SQLite DBs:
* `test_streamlit_app_smoke_spec_example_2`: Asserts `"API per day"` = `"$18.00"` and provenance rendering.
* `test_streamlit_app_infeasible_hardware`: 1x RTX 4090 for 70B INT8 displays `"infeasible"` and VRAM deficit reason.
* `test_streamlit_app_zero_load_chart`: Zero completion tokens + `w_in=0.0` avoids `ZeroDivisionError` and explains zero compute load.
* `test_streamlit_app_empty_database_handling`: Empty DB renders recovery controls without tracebacks.
* `test_pick_offer_delegates_to_find_feasible_offers_and_handles_snapshot_reliability_vram`: Verifies snapshot retirement, reliability fallback note, VRAM shortfall, and synthetic `id=0` -> `(None, "")` mapping.
* `test_ai_tab_surfaces_utilization_assumed_when_no_problems`: Asserts `"Utilization assumed at 50%"` info + caption without false `"Needs correction"` warnings.
* `test_ai_tab_partial_volume_keeps_valid_prompt_tokens_and_flags_missing`: Retains `8,000,000` prompt tokens and flags missing completion tokens.
* `test_ai_tab_local_llm_choice_uses_local_llm_provider_without_mutating_env`: Verifies `Local LLM` radio passes `"local-llm"`, checks `http://127.0.0.1:8765/v1/models`, displays `scripts/run_local_llm.sh` guidance when down, and leaves `os.environ` untouched.
* `test_ai_tab_local_llm_reachable_reads_env_and_omits_unreachable_warning`: Verifies custom `TOKENWATT_LLM_BASE_URL` probe (`http://127.0.0.1:9876/v1/models`) suppresses unreachable warning when alive.
* `test_ai_tab_missing_model_and_missing_prompt_keeps_completion_tokens`: Retains `2,500,000` completion tokens while flagging missing model and prompt tokens.

---

## 3. REVIEW-2 Residual & REVIEW-3 Verification Status (Build 10)

| Source / Finding | Severity | Description | Build 10 Status | Verification Evidence |
| :--- | :--- | :--- | :--- | :--- |
| **REVIEW-2 #3** | High | Invalid LLM quantities / missing model validation | **RESOLVED** | `extractor.py:validate_extracted_payload` accepts legitimate `null` `model_mention` with note while rejecting bogus non-empty model names, negatives, NaNs, and zero+zero (`test_ai_build10.py`, `test_review3_regressions.py`). |
| **REVIEW-2 #4** | High | Memo polish can swap numbers or flip verdict | **RESOLVED** | `memo.py:verify_polished_memo_numbers` checks typed metric counts & currency slot order; `verify_polished_memo_verdict` rejects verdict inversions (`test_ai_build10.py`, `test_review3_regressions.py`). |
| **REVIEW-2 #5** | Medium | Rules `<100k` threshold misclassifies daily totals | **RESOLVED** | Removed in Build 9 role-tagged grammar (`rules.py` + `normalize.py`). |
| **REVIEW-2 #6** | Medium | Silent 50% default utilization / NULL crashes | **RESOLVED** | `utilization_assumed=True` + `"assumed 50%, not stated"` across CLI, schema, and Streamlit AI tab (`test_review3_regressions.py`, `test_streamlit_app.py`). |
| **REVIEW-2 #7** | Medium | Eval calls omitted from `ai_log` | **RESOLVED** | `run_evaluation()` passes DB connection; all 79 Phase C `rules` & `local-llm` eval calls logged to `tokenwatt.db` `ai_log`. |
| **REVIEW-3 #1** | High | Rules drops/mis-scales common wording | **RESOLVED** | Build 9/10 grammar parser raises `rules` on `review3` (`0/10 -> 7/10`), `heldout` (`15/15`), `blind4` (`12/12`), `blind5` (`10/12`). |
| **REVIEW-3 #2** | High | Latency misses ms units / word order | **RESOLVED** | `extract_target_latency` handles forward/reversed `ms` and `s` patterns (`test_ai_rules_build9.py`, `test_ai_build10.py`). |
| **REVIEW-3 #3** | Medium | BF16 collapsed into FP16 | **RESOLVED** | `BF16` preserved distinctly across `rules.py`, `providers.py`, `normalize.py`, and `benchmarks.py`. |
| **REVIEW-3 #4** | Medium | Local LLM below acceptance target | **IMPROVED (83.5% overall; 91.7% blind4/blind5)** | `local-llm` reaches `95.0%` (`workloads`), `91.7%` (`blind4`), `91.7%` (`blind5`), `80.0%` (`review2`), `73.3%` (`heldout`), `60.0%` (`review3`), `83.5%` combined (`66/79`) with `2.5%` fallback. Remaining 3B errors on irregular prompts (`review3`, `heldout`) are openly documented in `docs/eval/SUMMARY.md`. |
| **REVIEW-3 #5** | Medium | Docker image DB path & runtime build | **UPDATED (Not built locally)** | `Dockerfile` updated (`ENV TOKENWATT_DB=/app/tokenwatt.db`, `COPY docs/eval/SUMMARY.md`, `tokenwatt sync --offline --db "${TOKENWATT_DB}"`), `Makefile` `verify` added; Docker CLI is absent in this environment (`command -v docker` unavailable), so image build awaits a Docker-capable host. |

---

## 4. Conclusion & Verification Sign-Off

* **Complete Green Suite:** `.venv/bin/pytest -q tests` -> **226 passed in 6.14s** (`0` failed, `0` xfail, `pytest 9.2.0`, Python `3.12.3`).
* **Evaluation Coverage:** **79 benchmark cases across 6 corpora** (`workloads.json`, `heldout.json`, `review2-cases.json`, `review3-cases.json`, `blind4-cases.json`, `blind5-cases.json`), evaluated live on both `rules` (**86.1%**, `68/79`) and `local-llm` (**83.5%**, `66/79`, **2.5%** fallback rate).
* **Full Audit & Course Compliance:** Zero skipped or relaxed assertions; all regressions verified end-to-end.
