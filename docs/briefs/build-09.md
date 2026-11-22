# Build step 9: fix REVIEW-3 extraction findings, then a new blind test

Read docs/REVIEW-3.md. On codex123's 10 fresh cases: rules 0/10, local LLM 4/10. The rules extractor
does not generalise. Run `.venv/bin/pytest -q` before replying. Append to docs/ai-log/<name>.md. No git commits.
Do NOT tune on docs/eval/review3-cases.json (it is now a held-out test set; do not open it until your fix is done).

## agy8132 (AI) owns src/tokenwatt/ai/, cli_ai.py, tests/test_ai_*.py
1. Rules extractor: rewrite volume parsing as role-tagged quantities that feed the SAME intermediate schema
   as the LLM (request count + its period; prompt/completion tokens per request; aggregate totals + period;
   active hours/day; active days/week). Handle: "per second/each second", "a month/monthly/each month",
   "N-token answer/reply/response", "generated/output/completion" synonyms, weekly volumes with N working days.
   If a needed quantity is missing or ambiguous: return a validation note asking for it, never silently 0.
   Remove the "< 100,000 means per-request" threshold (REVIEW-2 #5).
2. Latency: parse magnitude+unit (ms -> /1000, s, seconds), both word orders (REVIEW-3 #2).
3. BF16 stays BF16 (REVIEW-3 #3).
4. A missing utilization must be shown as a labelled default ("assumed 50%, not stated"), not silent (REVIEW-2 #6).
5. Evaluator: pass a DB connection so eval calls reach ai_log (REVIEW-2 #7).
6. Unit tests for each pattern above using your OWN sentences. Then rerun eval-ai for rules and local-llm on all
   four datasets (workloads, heldout, review2, review3) and add a "Build 9" column to docs/eval/SUMMARY.md,
   stating clearly which sets you tuned on. Reply DONE + path.

## agy0924b (Tester) owns tests/ (except test_ai_*) and docs/eval/blind4-cases.json
Write docs/eval/blind4-cases.json NOW, before agy8132 finishes, without reading src/tokenwatt/ai/ or any other
eval file's phrasing: 12 new cases, same schema as review3-cases.json (look only at its keys, via
`python -c "import json;print(json.load(open('docs/eval/review3-cases.json'))[0].keys())"`), with hand-checked
expected totals (show the arithmetic in a "notes" field). Mix: per second / minute / hour / week / month,
shifts, working days, milliseconds, BF16/INT4/FP8, a missing model, a missing completion size (expected
behaviour: validation note). Reply DONE + path. Do not run the evaluator.
