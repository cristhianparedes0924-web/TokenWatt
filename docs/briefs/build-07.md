# Build step 7: fix REVIEW-2 and give the AI assistant a real, free, local LLM

Read docs/REVIEW-2.md. Honest status: the rules extractor scored 20/20 on its author's cases, 4/15 then 15/15
(after tuning) on agy0924b's held-out set, and 3/10 on codex123's fresh cases. Rules do not generalise.
The user will not rent hardware or pay; a free local model on this laptop is allowed
(NVIDIA RTX 4050 Laptop 6 GB VRAM, about 15 GB RAM, no sudo, no Ollama installed).
Run `.venv/bin/pytest -q` before replying. Append to docs/ai-log/<name>.md. No git commits.

## agy8132 (AI) owns src/tokenwatt/ai/, cli_ai.py, tests/test_ai_*.py, docs/eval/
1. Local LLM: install `llama-cpp-python[server]` into a SEPARATE venv at ~/.local/share/tokenwatt-llm/venv
   (prefer a prebuilt wheel: CPU wheel index https://abetlen.github.io/llama-cpp-python/whl/cpu, or CUDA
   cu12x if it installs cleanly; do not compile for more than 10 minutes). Download a small instruct GGUF with
   the hf CLI to ~/.cache/tokenwatt-models/ (Qwen2.5-3B-Instruct Q4_K_M, about 2 GB; Qwen2.5-1.5B if 3B is too
   slow). Never put model files in the project folder. Add scripts/run_local_llm.sh that starts the
   OpenAI-compatible server on 127.0.0.1:8765, and document it in README section "AI assistant (optional)".
   Use JSON-schema / grammar-constrained output if the server supports it.
2. Wire it as the openai-compatible provider (TOKENWATT_LLM_BASE_URL=http://127.0.0.1:8765/v1). Fix REVIEW-2
   findings 2, 3, 4, 5, 6 (CLI part), 7, 9: validate LLM output strictly (finite, non-negative, ranges) and
   fall back on any violation; never write a memo after a failed comparison; memo numbers come only from the
   engine: if an LLM rephrases, verify every number in its text appears in the result, otherwise use the
   template; log every attempted provider; score latency, precision and tier fields in the evaluator.
3. Evaluate honestly on ALL 45 cases (workloads.json 20, heldout.json 15, review2-cases.json 10) for both
   `rules` and `local-llm` WITHOUT tuning prompts on review2-cases first. Then you may tune the prompt on
   workloads.json only and rerun. Report in docs/eval/SUMMARY.md: a table of accuracy per dataset per
   provider, median latency per call, and 3 example failures with explanations. If the local model cannot be
   installed or is too slow (more than 30 s per case), say so and report rules only.

## agy8132b (Builder) owns engine/, storage.py, fetchers/, cli.py
Fix REVIEW-2 findings 1 (incomplete benchmark rows can never be "verified"; every verification dimension must
be present) and 8 (offer selection returns one clear dataclass, e.g. OfferSelection(offer, alternatives,
rule_text)); the "Not fixed / Partly fixed" items in the REVIEW-1 verification section (SPEC `sync --source`
example: add the flag; zero tokens -> unit cost None, not $0; VRAM conversion consistent with SPEC 3.2).

## sonnet (UI) owns src/tokenwatt/app/
Fix REVIEW-2 finding 6 (app part): validation notes from the extractor must render as a warning, never crash.
In the AI tab show: which provider ran (rules / local LLM / fallback after LLM error), its latency, the
evaluation accuracy from docs/eval/SUMMARY.md once it exists, and a clear "start the local model with
scripts/run_local_llm.sh" hint when the local server is not reachable. Re-take screenshots.

## agy0924b (Tester) owns tests/ (except test_ai_*)
Regression tests for REVIEW-2 findings 1, 6 and 8 with the reviewer's inputs; update docs/TEST-REPORT.md.
