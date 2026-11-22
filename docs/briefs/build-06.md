# Build step 6: fix codex123's review (docs/REVIEW-1.md) in parallel, by file ownership

Read docs/REVIEW-1.md fully (15 findings + the "Follow-up on parallel changes" section). Each finding has a
reproducing input: turn each into a regression test (tester) and a fix (owner). Stay inside your files.
Run `.venv/bin/pytest -q` before replying. Append to docs/ai-log/<name>.md. No git commits.

## agy8132b (Builder) owns: src/tokenwatt/engine/, storage.py, fetchers/, cli.py
Fix findings 1, 2, 3 (CLI part), 4, 5, 7, 8, 9, 10, 12, 13 (engine part), 15, and the follow-up on
engine/benchmarks.py. Key rules:
- ONE benchmark lookup (engine/benchmarks.py) used by CLI and app; delete the older storage lookup paths.
  "verified" only when model family+version, params, precision (BF16 != FP16), GPU, GPU count and metric scope
  all match and are known. Fix the NVIDIA Llama 3.3 rows' hardware (H200, not H100 SXM): coordinate by
  noting it in BUILD-NOTES.md; agy0924's CSV is data, you may correct that one column with a comment.
  No linear GPU-count scaling unless the row is per-GPU aggregate and the output says "scaled".
- ONE offer-selection function (storage or engine) used by CLI and app: exact GPU name, explicit count,
  VRAM via engine formula, reliability >= 0.95; only offers from the latest successful snapshot.
- Fetchers: reject missing/malformed/negative/nonfinite prices per row (log skipped rows), validate the
  envelope, honour Retry-After, return failure status from sync, log failed fetches.
- Validate CLI numbers (argparse errors). Free API: no crash, "no finite break-even".
- nodes_needed: epsilon only for floating error (relative 1e-12), so 1,000,000,001 / 1e9 -> 2.

## sonnet (UI) owns: src/tokenwatt/app/
Fix findings 3 (dashboard part), 6, 11, 13 (chart part): use the builder's shared lookup and offer
selection as soon as they exist (poll engine/benchmarks.py and BUILD-NOTES.md); guard empty catalogs,
missing grid/benchmark rows (assumption input always available), zero-load charts, infeasible nodes (no
green marker; show the VRAM reason). Then wire the "Sizing assistant (AI)" tab to src/tokenwatt/ai/
(agy8132's extractor: text in -> extracted fields shown as an editable form -> "Use these inputs" fills the
sidebar -> memo). Show which extractor ran (rules or LLM) and that no API key is needed. Re-run your
Playwright screenshots (docs/ui/) and update docs/UI-NOTES.md.

## agy8132 (AI) owns: src/tokenwatt/ai/, cli_ai.py, tests/test_ai_*.py
Fix the follow-up findings on ai/rules.py (separate periods per quantity; percentages /100; reject
out-of-range utilization). Your 20/20 on cases you wrote yourself is not strong evidence: when agy0924b's
held-out set exists (docs/eval/heldout.json), run `tokenwatt eval-ai --dataset docs/eval/heldout.json`
without tuning to it first, record that score honestly in docs/eval/results-rules-heldout-<date>.md, then
improve the rules and report before/after. Do not read heldout.json before the first run.

## agy0924b (Tester) owns: tests/ (except tests/test_ai_*.py) and docs/eval/heldout.json
1. Finding 14: rewrite the weak CLI and Streamlit tests (temp DB per test, assert exact status, labels and
   the labelled metric value). Add a regression test for every finding 1-13 using the reviewer's inputs.
   Mark tests that need a fix not yet landed with xfail(strict=True, reason="REVIEW-1 #N") and remove the
   xfail when it passes.
2. Write docs/eval/heldout.json: 15 NEW workload descriptions in the same schema as workloads.json, written
   without looking at src/tokenwatt/ai/ or workloads.json phrasing: varied wording (per hour, per month,
   "about half a million", users x sessions x tokens, mixed periods, percentages, model nicknames, one case
   with no model named and one with an impossible utilization, both with the expected behaviour stated).
3. Update docs/TEST-REPORT.md with what still fails and why.
