# Build step 5: four parallel tasks

State: 101 tests pass; CLI works; Streamlit dashboard works (docs/UI-NOTES.md, docs/ui/*.png).
Nobody rents hardware; all throughput is verified / proxy / user assumption. No git commits.
Project root: /home/cristhian/Documents/bus216f-team-project/. Each agent appends to docs/ai-log/<name>.md.

## agy8132b (Builder): benchmark label bug + small items (src/ only)
1. Bug: `tokenwatt compare --model meta-llama/llama-3.1-70b-instruct --gpu "H100 SXM" --gpus 2` labels the
   MLPerf **Llama 2 70B FP8** row as "verified benchmark" for **Llama 3.1 70B INT8**. "verified" requires the
   same model family and version, same parameter count, same precision, same GPU and GPU count. Anything
   else that is still used is "proxy", and the output must say what differs (model, precision, GPU count).
2. The long source URL breaks the CLI layout: print "Source: MLPerf Inference v4.0 (NVIDIA, 2x H100 SXM)"
   plus the URL on its own line, or a short label from the CSV.
3. Expose the lookup as a function the UI can call (engine/benchmarks.py: lookup(...) -> BenchmarkMatch
   dataclass with tokens_per_second, label, differences: list[str], metric_scope, source_label, source_url,
   quote). Update BUILD-NOTES.md. Run pytest. Reply DONE + path.

## agy0924b (Tester / Auditor): tests for the new behaviour + audit round 2 (tests/ only)
Read docs/BUILD-NOTES.md for what changed (infeasible nodes now give None costs and `infeasible_reason`;
rounding epsilon in nodes_needed; money formatting; offer selection; benchmark lookup with labels).
Add tests for each (including: Llama 3.1 70B INT8 on 2x H100 SXM must be "proxy", not "verified", once
agy8132b's fix lands; poll for engine/benchmarks.py). Add a Streamlit smoke test using
streamlit.testing.v1.AppTest (no browser) that runs the app with offline data and checks the API cost for
SPEC Example 2 inputs. Then audit src/ again (including src/tokenwatt/app/) and update docs/TEST-REPORT.md.

## agy8132 (Requirements lead, now AI feature): sizing assistant (src/tokenwatt/ai/ only, plus tests/test_ai_*.py)
Implement SPEC section 7: a workload extractor that turns plain English into
{model_id, tokens_in_per_day, tokens_out_per_day, utilization?, precision?}. All math stays in engine/.
1. Rule-based extractor (no LLM, always available): parses numbers with units (20M, 500k, "2 million"),
   per-day/per-hour/per-month conversions, "N chats/requests per day x T tokens each", prompt vs completion
   wording, and model names (map common names like "llama 3.1 70b" to OpenRouter ids from the DB).
2. LLM extractor behind a small provider interface: Gemini (env GEMINI_API_KEY, google-genai, model name
   configurable via env TOKENWATT_LLM_MODEL) and any OpenAI-compatible endpoint (env TOKENWATT_LLM_BASE_URL
   + TOKENWATT_LLM_API_KEY, e.g. Ollama or Groq). Strict JSON output, validated; on any failure fall back to
   the rule-based extractor. No key is present on this machine: everything must work without one.
3. Log every call (prompt, provider/model, raw response, parsed JSON, fallback flag, latency) to the ai_log
   table via storage (add a storage helper only if missing; tell agy8132b in BUILD-NOTES.md if you touched it).
4. Memo: a short plain-English explanation generated from a ComparisonResult with a template (no LLM needed);
   if an LLM is configured it may rephrase the template, but numbers come only from the result.
5. Evaluation: docs/eval/workloads.json has 20 labelled cases. Write tokenwatt/ai/evaluate.py and a CLI
   subcommand `tokenwatt eval-ai [--provider rules|gemini|openai]` that prints per-case pass/fail (tolerance
   per SPEC 7.4) and accuracy, and saves docs/eval/results-<provider>-<date>.md. Run it for `rules` now.
   Review the 20 cases first: fix any whose expected answer is wrong, and say so in the results file.
6. tests/test_ai_extract.py: rule-based cases and the fallback path (mock the LLM to return garbage).
Also add `tokenwatt assist "<text>"` to the CLI (coordinate: write the subcommand in a separate module
cli_ai.py and register it with one line in cli.py; note that in BUILD-NOTES.md).

## codex123 (Reviewer): independent code review round 1 (read-only)
Review src/ and tests/ against docs/SPEC.md: correctness of every formula and unit, edge cases, error
handling in fetchers (timeouts, retries, bad JSON), SQL injection or unsafe SQL, the infeasible-node path,
the benchmark lookup labels, the Streamlit app's handling of missing data, and whether a business-analytics
student could explain each file. Run the test suite and the CLI. Do not edit code. Write docs/REVIEW-1.md:
findings ranked by severity with file:line, a concrete failing input, and the suggested fix. Reply with a
short summary.
