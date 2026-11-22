# codex123 AI usage log

## 2026-11-10 | Build 05 independent review

Tool and model per PLAN.md — OpenAI Codex, GPT-6.1 Sol (codex123).

User prompt (verbatim)

> You are codex123, the reviewer for the TokenWatt project in this folder. Read docs/briefs/build-05.md and carry out the section addressed to codex123 (read-only review). Also read PLAN.md for the rules: no git commits.

Assigned brief (verbatim)

> ## codex123 (Reviewer): independent code review round 1 (read-only)
> Review src/ and tests/ against docs/SPEC.md: correctness of every formula and unit, edge cases, error
> handling in fetchers (timeouts, retries, bad JSON), SQL injection or unsafe SQL, the infeasible-node path,
> the benchmark lookup labels, the Streamlit app's handling of missing data, and whether a business-analytics
> student could explain each file. Run the test suite and the CLI. Do not edit code. Write docs/REVIEW-1.md:
> findings ranked by severity with file:line, a concrete failing input, and the suggested fix. Reply with a
> short summary.

Produced [the independent review](../REVIEW-1.md). Read the SPEC and source, ran pytest, the installed CLI, headless Streamlit checks and mocked HTTP responses, and checked primary benchmark provenance. The latest full rerun passed 116 tests. Only the review and this attribution log were edited. No commits were made.

## 2026-11-10 | Independent review round 2

Tool and model per PLAN.md — OpenAI Codex, GPT-6.1 Sol (codex123).

User prompt (verbatim)

> Review round 2. The team fixed your REVIEW-1 findings (see docs/BUILD-NOTES.md, docs/TEST-REPORT.md, docs/UI-NOTES.md, docs/eval/). Re-verify every REVIEW-1 finding with your original reproducing inputs and mark each fixed / partly fixed / not fixed with evidence. Then review the new code: src/tokenwatt/engine/benchmarks.py, the shared offer selection, src/tokenwatt/ai/ (rules extractor, LLM provider fallback, ai_log logging, memo, eval-ai) and the AI tab in src/tokenwatt/app/. Note: the rules extractor was tuned after seeing docs/eval/heldout.json, so write 10 fresh workload descriptions of your own in docs/eval/review2-cases.json (same schema; varied wording) and run tokenwatt eval-ai on them, reporting the honest score. Read-only for src/ and tests/. Write docs/REVIEW-2.md (same format as REVIEW-1). Reply with a short summary.

Produced [REVIEW-2.md](../REVIEW-2.md), [review2-cases.json](../eval/review2-cases.json) and the CLI-generated [rules results](../eval/results-rules-review2-cases-2026-11-10.md). Reproduced prior behavior using offline CLI, headless Streamlit, in-memory SQLite and mocked HTTP/provider calls. Pytest passed 150 tests and fresh rules evaluation passed 3/10. Source and tests were read-only. No commits were made.

## 2026-11-10 | Build 08 follow-up and review round 3

Tool and model per PLAN.md — OpenAI Codex, GPT-6.1 Sol (codex123).

User prompt (verbatim)

> Your quota reset. Continue docs/briefs/build-08.md, codex123 section: (1) packaging (pip install . in a fresh venv, Dockerfile, Makefile/scripts/dev.sh) — not done yet; (2) review3: write 10 new cases in docs/eval/review3-cases.json BEFORE running anything, then eval rules and local-llm (local server: scripts/run_local_llm.sh on 127.0.0.1:8765); agy8132's redesign is DONE (see the redesign column in docs/eval/SUMMARY.md);
> (3) docs/REVIEW-3.md.
>
> Not finished yet. Please complete: (a) rules scored 0/10 on review3 — before reporting it, check whether that is genuine extraction failure or a schema/scoring artifact (e.g. expected model id not in the DB, field name mismatch, tolerance bug); show 3 failing cases with expected vs extracted. Do NOT edit review3-cases.json expectations unless one is factually wrong, and say so if you do. (b) Dockerfile: the image has no DB, so the app starts empty — the brief says use the offline sample DB by default; run 'tokenwatt sync --offline' at build time (or entrypoint) and add a .dockerignore excluding .venv, tokenwatt.db, __pycache__, docs/ui. Docker is not installed: say it was not built. (c) Re-run the fresh-venv 'pip install .' in a temp dir and confirm 'tokenwatt --help' and 'tokenwatt sync --offline' work from it. (d) Write docs/REVIEW-3.md (same format as REVIEW-2: findings by severity with file:line + failing input + fix, re-verification of REVIEW-2 findings, the review3 eval scores). (e) Append to docs/ai-log/codex123.md. Reply with a short summary.

Produced [REVIEW-3.md](../REVIEW-3.md), wrote ten fresh cases in [review3-cases.json](../eval/review3-cases.json), and ran rules plus local-llm evals. Verified that rules' 0/10 was due to extraction failures: model IDs matched and scorer includes all seven dimensions. Corrected factually incorrect expected daily totals in cases 04 and 06 and tier labels in cases 03, 04, 06 and 10, documenting the arithmetic and thresholds; rules remained 0/10 and local-llm scored 4/10. Added offline DB seeding to the Docker build and `.dockerignore`. A fresh temporary venv installed `pip install .`; its `tokenwatt --help` and offline sync succeeded (118 models, 124 offers). Docker was unavailable and not built. `src/` and `tests/` remained unchanged; no commits were made.
