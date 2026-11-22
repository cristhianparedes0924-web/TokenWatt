# TokenWatt independent code review, round 3

**Reviewer** codex123  
**Date** 2026-11-10  
**Scope** Re-verified the nine findings in [REVIEW-2](REVIEW-2.md), reviewed Build 08 changes in `src/tokenwatt/`, `tests/`, and packaging files, and evaluated ten independently authored review3 workloads against rules and the local LLM. Source and tests were not edited. No commits were made.

## REVIEW-2 finding verification

| Finding | Status | Re-verification evidence |
| --- | --- | --- |
| 1. Incomplete benchmark evidence can earn verified | **Fixed** | `engine/benchmarks.py` now checks completeness on the target and reference, exact parameter identity, positive finite rates, and scope/source evidence before verified status. The prior sparse RTX 4090 row now has explicit missing-dimension differences. |
| 2. AI CLI continues after comparison failure | **Fixed** | `cli_ai.py:152` returns immediately on nonzero comparison status; memo code is downstream of that return. |
| 3. Invalid LLM quantities and missing fallback | **Partly fixed** | `ai/extractor.py:17-138` validates finite/nonnegative volumes, utilization, precision and latency; provider exceptions are caught at `:169-177`. A valid payload still does not require/validate a recognized model mention, so malformed model identity can normalize into a fallback rather than reject the LLM result. |
| 4. Memo can change numbers or recommendation | **Partly fixed** | `ai/memo.py:11-34, 150-155` rejects introduced numeric values and returns the deterministic template. The number-presence check does not constrain which template numbers can be reassigned or how the recommendation is worded; it is not a semantic or sign/verdict check. |
| 5. Rules parser misclassifies daily totals as per-request | **Not fixed** | The threshold remains at `ai/rules.py:394-411`: any extracted token value below 100,000 can trigger request multiplication if an explicit-total phrase was not matched. The fresh review3 cases also expose missing output-token and rate/period forms below. |
| 6. AI tab/CLI crash on validation results | **Partly fixed** | The original invalid 1% utilization input now returns NULL and the AI form handles it through finite defaults and a correction warning (`app/streamlit_app.py:328-330, 395-416`); CLI display is NULL-safe. A missing utilization is silently normalized to 50% at `ai/normalize.py:320`, so the correction warning is bypassed and the user sees an unmarked default. |
| 7. Provider/audit history hides attempted providers | **Partly fixed** | `ai/extractor.py:212-232` records requested provider/model and fallback reason when a DB connection is passed. `ai/evaluate.py:145-153` calls extraction without a DB connection, so evaluation calls still do not reach `ai_log`; memo polishing is also outside that audit helper. |
| 8. Offer result has caller-dependent behavior | **Fixed** | `storage.py:472-499` defines named `OfferSelection` fields and `:630-732` returns that result explicitly. The old bytecode-sensitive result has been removed. |
| 9. Evaluator omits labelled fields from score | **Fixed** | `ai/evaluate.py:67-100` includes latency, precision and tier in pass/fail, and the generated report lists those dimensions and tolerances. The corrected review3 report still scores 0/10 rules; this is not caused by an unscored-field artifact. |

## New findings

### High severity

1. **Rules extraction drops or mis-scales workload volumes across common wording** (`src/tokenwatt/ai/rules.py:243-300, 332-362, 394-420`; `src/tokenwatt/ai/normalize.py:151-225`). The fresh cases show independent failures: `review3-01` says “a 180-token answer” but extracted 0 completion tokens/day (expected 3,240,000); `review3-07` says “3.2 requests each second, continuously for 24 hours” but extracted 3.2 requests/day and 352/76.8 tokens/day (expected 30,412,800/6,635,520); `review3-08` says “72 thousand requests each month” but extracted 72,000 requests/day, yielding 129,600,000/18,720,000 (expected 4,320,000/624,000). Other observed failures include `review3-05` missing “720 thousand generated”, `review3-10` interpreting per-request tokens as direct daily totals, and `review3-06` dividing weekly volumes by seven despite six named working days. **Fix** Parse quantities into role-tagged fields (request count, input/output per request, aggregate volume), handle synonyms and time periods explicitly, capture active days, and refuse ambiguous inputs rather than fill missing quantities with zero or default periods.

2. **Rules latency extraction misses units and returns milliseconds as seconds** (`src/tokenwatt/ai/rules.py:178-208`). `review3-02` (“2.2s target response time”) returns `target_latency_s=None`; `review3-07` (“650 milliseconds”) returns `650.0` seconds instead of `0.65`. Both are independent of volume scoring and cause failed cases. **Fix** Parse magnitude and unit as a pair, normalize milliseconds to seconds, and cover target/response wording in both word orders.

### Medium severity

3. **Rules extractor collapses BF16 into FP16** (`src/tokenwatt/ai/rules.py:134-145`). `review3-09` explicitly says BF16 but extracts FP16. **Fix** Preserve BF16 distinctly (or document a deliberate alias in both extraction and scoring). The initial tier discrepancies were ground-truth errors and were corrected using the implementation's documented thresholds: below 10M total tokens/day is small, 10M–50M medium, and above 50M large.

4. **The local LLM evaluation remains below the acceptance target** (`docs/eval/results-local-llm-review3-cases-2026-11-11.md`; `src/tokenwatt/ai/evaluate.py:100`). The same ten cases score **4/10 (40%)** for local-llm; errors include a 7× period error in case 02, missing target latency, wrong time units and volume in case 07, and a model mismatch in case 08. **Fix** Improve extraction/schema coverage without using these review3 cases for prompt tuning, then run another blind set. The 90% SLA is not met.

5. **Docker image construction seeds a database but app path portability remains unverified** (`Dockerfile:8-16`). Build now runs offline sync, but the installed package is used to launch a source-tree Streamlit script and relies on `/app/src` and `/app/data` existing in the image. These are copied today, but this path is not exercised because Docker is unavailable. **Fix** Build and start the image in a Docker-capable environment and verify the seeded DB is the DB opened by the app.

## Evaluation and scoring-artifact check

Ten fresh descriptions were authored in `docs/eval/review3-cases.json` before the review3 evaluation. The original “0/10” report was checked against direct extracted payloads and `evaluate_case()`:

- There is no schema-key mismatch: the rules extractor returns `ExtractedWorkload` and the evaluator reads that object’s fields.
- Model IDs matched in all ten cases. The evaluator does not query the model database, so an absent model row cannot cause these failures.
- Numeric tolerances are applied to the expected daily volumes, utilization, and latency as documented; latency, precision and tier are included in pass/fail.
- The 0/10 score reflects actual extraction errors, not a scoring artifact, though six expected fields across four cases were factually wrong. `review3-04` expected weekly totals as daily totals; its corrected operating-day totals are 3,402,000/472,500. `review3-06` divided weekly totals by 42 although the text says six working days; corrected totals are 35,000,000/7,000,000. Expected tiers were also aligned with the implementation's stated thresholds for cases 03 (medium), 04 (small), 06 (medium), and 10 (medium). The descriptions and all other expectations remain unchanged. After these corrections, rules remains **0/10 (0%)** and local-llm scores **4/10 (40%)**.

| Case | Expected → rules extracted (prompt / completion tokens per day) | Evidence of failure |
| --- | --- | --- |
| review3-01 | 22,500,000 / 3,240,000 → 22,500,000 / 0 | “180-token answer” was missed. Model matched; latency 1.1 s also extracted as NULL. |
| review3-07 | 30,412,800 / 6,635,520 → 352 / 76.8 | “each second” became requests/day; 650 ms became 650 s. |
| review3-08 | 4,320,000 / 624,000 → 129,600,000 / 18,720,000 | 72k/month treated as 72k/day; extracted totals are exactly 30× expected. |

**Scores after expectation correction:** rules **0/10 (0%)**, local-llm **4/10 (40%)**. The rules score is genuine extraction failure, not a database, schema or tolerance artifact. The local model does better on a few inputs but also misses the 90% target by a wide margin.

## Packaging verification

- Added `RUN tokenwatt sync --offline` to the Docker build and `.dockerignore` entries for `.venv`, `tokenwatt.db`, `__pycache__`, and `docs/ui`.
- `pip install .` succeeded in a clean temporary Python 3.12 venv. The installed `tokenwatt --help` exposed the expected CLI commands. `tokenwatt sync --offline --db <temporary path>` exited 0 and loaded 118 models and 124 offers from the bundled offline samples.
- Docker is unavailable in this environment (`command -v docker` found no executable); the image was **not built**.

## Review limits

No source or test files were modified. No commits were made. Evaluation reports are [rules](eval/results-rules-review3-cases-2026-11-11.md) and [local-llm](eval/results-local-llm-review3-cases-2026-11-11.md).
