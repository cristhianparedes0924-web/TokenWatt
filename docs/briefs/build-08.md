# Build step 8: "the LLM extracts, Python computes" + docs + packaging

Context: docs/eval/SUMMARY.md. The local Qwen2.5-3B server works (1.2 s per call) but fails on arithmetic
(40,000 x 150 -> 600,000; dropped the 6-hour shift). The model and venv now also resolve from the user's home
(symlinks ~/.local/share/tokenwatt-llm and ~/.cache/tokenwatt-models). No git commits. Append to your AI log.

## agy8132 (AI): redesign extraction
Apply the project's own rule (SPEC 7.1: the LLM never does arithmetic) to the workload itself:
1. New extraction schema: the LLM returns only quantities stated in the text, e.g.
   {model_mention, precision?, utilization_percent?, latency_s?, volume: one of
    {kind:"daily_totals", prompt_tokens, completion_tokens, period:"day|hour|month|week"} or
    {kind:"per_request", requests, requests_period:"second|minute|hour|day|week|month",
     active_hours_per_day?, active_days_per_week?, prompt_tokens_per_request, completion_tokens_per_request}}
   numbers copied as written ("40k" -> 40000 is allowed: unit suffixes only, no multiplication).
2. Python computes tokens/day from that (src/tokenwatt/ai/normalize.py, pure functions with unit tests and a
   docstring showing the formula). The rules extractor should produce the same intermediate schema so both
   paths share normalize.py.
3. The UI and CLI show the extracted quantities AND the computed daily totals ("25 req/min x 60 x 6 h x 260 =
   2,340,000 prompt tokens/day"), so the user can audit the step.
4. Re-evaluate on all 45 cases (you may tune the prompt only on workloads.json). Update docs/eval/SUMMARY.md
   with a new column. Do not open review2-cases.json while tuning. Run pytest. Reply DONE + path.

## agy0924 (Data, now Docs): plain-English code walkthrough + demo script
1. docs/WALKTHROUGH.md: for each file in src/tokenwatt/ (skip app/ and ai/ internals that are still
   changing; add them as a short section from their docstrings), explain in plain English for a business
   analytics student: what it does, the 3-5 key functions, which course topic it demonstrates (CLI argparse,
   OOP/dataclasses, MVC, requests + error handling, pandas, SQLite/SQL, pytest, Streamlit, GenAI), and 2
   likely exam/presentation questions with short answers ("why is the self-host cost a step function?").
2. docs/DEMO.md: a 5-minute demo script with exact commands and the REAL output numbers produced now by the
   CLI on the offline sample data (run them; paste key numbers; no illustrative numbers). Include a fallback
   plan if Wi-Fi fails (offline sync) and if the local LLM is not running (rules mode).

## codex123 (Deploy + review)
1. Packaging: make `pip install .` work cleanly from a fresh venv (verify in a temp dir), add a Dockerfile
   (python:3.12-slim, installs the app extra, runs streamlit on 8501, uses the offline sample DB by default; the
   local LLM stays outside the container, reachable via TOKENWATT_LLM_BASE_URL) and a Makefile or
   scripts/dev.sh with: setup, test, demo-offline, app. Check that tokenwatt.db and .venv are not shipped.
   Docker may not be installed: if so, write the Dockerfile, lint it by reading, and say it was not built.
2. When agy8132 replies DONE (poll docs/eval/SUMMARY.md for a "redesign" column), write 10 NEW workload cases
   in docs/eval/review3-cases.json yourself BEFORE running anything (varied wording, mixed periods, shifts,
   weekly volumes, nicknames), then run eval-ai for rules and local-llm on them and report honest scores.
3. Review round 3 of everything changed since REVIEW-2 (src/, tests/, scripts/), re-verify REVIEW-2 findings,
   and write docs/REVIEW-3.md in the same format. Reply with a short summary.
