# BUS216F AI Tool Attribution & Transcript Compliance Package

In accordance with **BUS216F (`Lec01` Academic Integrity & AI Policy)**, this document provides complete attribution for every AI assistant, model, agent role, prompt brief, evaluation artifact, and runtime model used across the ideation, implementation, verification, and presentation of **TokenWatt**.

The compiled full-text prompt, agent-log, review, and redacted session transcript appendix is generated automatically in [docs/AI-TRANSCRIPT-APPENDIX.md](AI-TRANSCRIPT-APPENDIX.md) via [scripts/export_ai_transcript.py](../scripts/export_ai_transcript.py).

---

## 1. AI Development Agents & Model Attribution

### Multi-Agent Build & Orchestration Team (Ideation through Build 9)

| Agent / Handle | Platform / Tool | Model (Verified in `PLAN.md` & Logs) | Primary Scope & Owned Artifacts | Attribution Log / Evidence |
|---|---|---|---|---|
| `w4:p1` | Claude Code | Claude Opus | Architecture orchestration, task decomposition, integration, quality gates, and handoff briefs | [PLAN.md](../PLAN.md), [docs/briefs/](briefs/) |
| `agy8132` | Antigravity CLI | `gemini-3.8-flash-high` | Ideation v1/v2; [SPEC.md](SPEC.md); NLP schema, rules extractor (`rules.py`), local LLM integration (`extract.py`, `normalize.py`, `run_local_llm.sh`), evaluation harness (`eval.py`) | [docs/ai-log/agy8132.md](ai-log/agy8132.md) |
| `agy8132b` | Antigravity CLI | `gemini-3.8-flash-high` | Ideation v1/v2; Core Python engine (`engine/sizing.py`, `benchmarks.py`, `cost.py`, `carbon.py`), API fetchers (`openrouter.py`, `vastai.py`), CLI (`cli.py`, `cli_ai.py`), SQLite `storage.py`, REVIEW-1/2 engine fixes | [docs/ai-log/agy8132b.md](ai-log/agy8132b.md) |
| `agy0924` | Antigravity CLI | `gemini-3.8-flash-high` | Ideation v1/v2; Primary data sourcing (`DATA.md`, OpenRouter/Vast.ai snapshots, verified `MLPerf`/`NVIDIA`/`arXiv`/`EPA eGRID2022` tables), `WALKTHROUGH.md`, `DEMO.md` | [docs/ai-log/agy0924.md](ai-log/agy0924.md) |
| `agy0924b` | Antigravity CLI | `gemini-3.8-flash-high` | Ideation v1/v2; Core pytest suite (`tests/`), REVIEW-1/2 regression tests, held-out benchmark (`heldout.json`) & blind suite (`blind4-cases.json`) | [docs/ai-log/agy0924b.md](ai-log/agy0924b.md) |
| `sonnet` | Claude Code | Claude Sonnet (`claude-sonnet-5-5` in session log) | Interactive Streamlit + Plotly UI (`src/tokenwatt/app/`), Playwright UI screenshot capture (`docs/ui/`), `UI-NOTES.md`, REVIEW-1/2 UI fixes | [docs/ai-log/sonnet.md](ai-log/sonnet.md), Claude session `056ca43d-372e-449e-9389-780184828f3d.jsonl` |
| `codex123` | OpenAI Codex CLI | GPT-6.1 Sol (`gpt-6.1-sol`) | Three independent adversarial code, math, and evaluation audits covering CLI/engine parity, SQLite telemetry, and AI extraction edge cases | [docs/ai-log/codex123.md](ai-log/codex123.md), [REVIEW-1.md](REVIEW-1.md), [REVIEW-2.md](REVIEW-2.md), [REVIEW-3.md](REVIEW-3.md) |

### Build 10 Final Hardening Subagents (Wave 1 & Wave 2 Antigravity Coordination)

Under parent orchestrator supervision during Build 10 finalization:
- **`ai-nlp-engineer` (Antigravity subagent):** Implemented Build 10 NLP normalization/prompt improvements (`test_ai_build10.py`), addressing REVIEW-3 extraction corner cases without leaking held-out or blind test sets into tuning.
- **`backend-ui-engineer` (Antigravity subagent):** Unified `app/data.py` `pick_offer()` with `storage.find_feasible_offers()`, added `Local LLM` UI provider mapping & `TOKENWATT_LLM_BASE_URL` port support, added `utilization_assumed` & partial-extraction UI warnings, expanded `tests/test_streamlit_app.py` to `10` tests, and captured updated `Dashboard` and `Sizing assistant (AI)` Playwright screenshots (`docs/ui/dashboard-1440.png`, `docs/ui/assistant-1440.png`).
- **`blind-eval-qa` (Antigravity subagent):** Authored fresh unseen `blind5-cases.json`, executed the 6-suite (`79`-case) Phase C evaluation on `2026-11-14` (`docs/eval/results-*-2026-11-14.md`), verified live local LLM rendering via Playwright (`docs/ui/assistant-llm-1440.png`), and verified all `226` pytest cases pass.
- **`docs-presentation-lead` (Antigravity subagent):** Synchronized final documentation (`SUMMARY.md`, `TEST-REPORT.md`, `UI-NOTES.md`, `DEMO.md`, `WALKTHROUGH.md`, `README.md`), created the 5-minute deck (`presentation.html`, `presentation.pdf`, `PRESENTATION.md`), and authored this attribution package & `scripts/export_ai_transcript.py`.

---

## 2. Runtime GenAI Model Inside TokenWatt Product

TokenWatt itself uses a constrained GenAI extraction layer at runtime (`src/tokenwatt/ai/`):
- **Primary Local LLM (Optional Runtime Server):** `Qwen2.5-3B-Instruct` (`Q4_K_M` GGUF served via `llama_cpp.server` on `http://127.0.0.1:8765/v1` via [scripts/run_local_llm.sh](../scripts/run_local_llm.sh)).
- **Deterministic Non-LLM Fallback:** Regex/heuristic rules parser (`src/tokenwatt/ai/rules.py`) achieving `0.004s` median latency and automatic fallback whenever the LLM server is unreachable or returns malformed JSON (`2.5%` / `2/79` fallback rate measured across Phase C benchmarks).
- **Anti-Hallucination Boundary:** The LLM outputs structured extraction fields (`WORKLOAD_JSON_SCHEMA` -> `ExtractedWorkload`) only; 100% of VRAM, cost, break-even, and carbon math is executed deterministically by Python in `src/tokenwatt/engine/`. All calls are audited in SQLite `ai_log`.

---

## 3. Complete Index of Prompts, Briefs, Ideation & Reviews

Every orchestrator prompt brief and verification artifact is preserved verbatim in the repository and compiled into `docs/AI-TRANSCRIPT-APPENDIX.md`:

- **Ideation Briefs (6 files):**
  - `docs/briefs/ideation-round1.md`, `ideation-round2.md`, `ideation-round3.md`
  - `docs/briefs/ideation-v2-round1.md`, `ideation-v2-round2.md`, `ideation-v2-round3.md`
  - Outputs archived across **26 files** in `docs/ideation/` (13 files) and `docs/ideation-v2/` (13 files).
- **Build Briefs (12 files):**
  - `docs/briefs/build-01-data.md`, `build-01-spec.md`, `build-02-fixes.md`, `build-03-engine.md`, `build-04-fixes.md`, `build-04-ui.md`, `build-05.md`, `build-06.md`, `build-07.md`, `build-08.md`, `build-09.md`, `FINAL-SUBMISSION-BRIEF.md`
- **Agent Logs (6 files):**
  - `docs/ai-log/agy8132.md`, `agy8132b.md`, `agy0924.md`, `agy0924b.md`, `sonnet.md`, `codex123.md`
- **Independent Adversarial Reviews (3 files):**
  - `docs/REVIEW-1.md`, `docs/REVIEW-2.md`, `docs/REVIEW-3.md`
- **Raw Session JSONL Transcript Included in Appendix:**
  - `056ca43d-372e-449e-9389-780184828f3d.jsonl` (`claude-sonnet-5-5`, 49 user turns / 75 assistant turns covering UI Build 4 through Build 6 UI fixes, filtered & redacted automatically by `scripts/export_ai_transcript.py`).

---

## 4. Regenerating the Compiled AI Transcript Appendix

Before final submission, regenerate (or include custom exported `.jsonl` session transcripts via `--jsonl`):

```bash
cd TokenWatt

# Compile all briefs, agent logs, reviews, and discovered Claude session logs into docs/AI-TRANSCRIPT-APPENDIX.md
.venv/bin/python scripts/export_ai_transcript.py

# Optional: attach additional conversation JSONL transcripts exported on your workstation
.venv/bin/python scripts/export_ai_transcript.py \
  --jsonl /path/to/additional-session.jsonl
```

The exporter automatically redacts secret patterns (`AIza...`, `sk-...`, `Bearer ...`, `hf_...`, `ghp_...`) and skips absent external paths safely so it works offline on any team member's machine.

---

## 5. Student Ownership & Line-by-Line Explainability Pledge

Per BUS216F requirements (`Lec01` slides 16–17):
- No code, formula, benchmark score, or chart is left opaque or "black-boxed."
- Team members have documented plain-English explanations, mathematical formulas, SQL schemas, and likely oral exam Q&A defenses for every Python module in [docs/WALKTHROUGH.md](WALKTHROUGH.md).
- All team member names (**Cristhian Paredes** and **Juliana Salcedo**) and 10-minute presentation materials are finalized across both decks and repository documentation.

---

## 6. Final submission pass (2026-12-07/08)

To align all BUS216F deliverables with the professor's updated 2026-12-05 10-minute presentation instructions and prepare the final repository and uploadable submission bundle:

| Role / Handle | Platform / Tool | Model | Scope & Changes | Verbatim Brief / Evidence |
|---|---|---|---|---|
| Orchestrator | Claude Code | Claude Opus 5.5 | Reviewed course/Moodle requirements, authored the final submission task specification, coordinated verification, and reviews/commits final deliverables | [docs/briefs/FINAL-SUBMISSION-BRIEF.md](briefs/FINAL-SUBMISSION-BRIEF.md) |
| Orchestrator (script) | Claude Code | Claude Opus 5.5 | Wrote the spoken 10-minute presentation script and Q&A cheat sheet (`docs/SCRIPT.md`) and copied it into the deck's presenter notes (`presentation-deck/src/content.ts` `say` fields → `SPEAKER-NOTES.md`); re-verified the agent's work | [docs/ai-log/claude-opus-orchestrator.md](ai-log/claude-opus-orchestrator.md), [docs/ai-log/agy0924-final-run-output.md](ai-log/agy0924-final-run-output.md) |
| Worker (`agy0924`) | Antigravity CLI | Gemini 4 Neon High | Restructured the 3D presentation deck (`presentation-deck/`) to 13 main slides + 1 Q&A math appendix for the 10-minute two-speaker format (added `Problem.tsx` and `Challenges.tsx` 3D stations/overlays, promoted `Limits & future improvements` to slide 12, updated `content.ts`, `layout.ts`, `World.tsx`, `Overlay.tsx`, `nav.ts`, `Presenter.tsx`, `styles.css`, `scripts/export-notes.mjs`, `README.md`, rebuilt `dist/index.html`, `SPEAKER-NOTES.md`, QA screenshots, and `TokenWatt-slides.pdf`); updated the backup HTML deck (`docs/presentation.html`, `docs/presentation.pdf`, `docs/PRESENTATION.md`); updated `README.md`, `docs/DEMO.md` (2:30 run sheet with verified CLI outputs), `docs/TEST-REPORT.md`, and `docs/BUILD-NOTES.md`; added pinned `requirements.txt`; removed the obsolete pre-submission checklist in `inputs/`; updated AI attribution, `docs/ai-log/agy0924.md`, and `docs/AI-TRANSCRIPT-APPENDIX.md`; ran full pytest/verify/demo/Streamlit/grep checks; built and independently tested the submission zip in `TokenWatt-submission/`; wrote `reports/FINAL-SUBMISSION-STATUS.md` | [docs/briefs/FINAL-SUBMISSION-BRIEF.md](briefs/FINAL-SUBMISSION-BRIEF.md), [docs/ai-log/agy0924.md](ai-log/agy0924.md), [reports/FINAL-SUBMISSION-STATUS.md](../reports/FINAL-SUBMISSION-STATUS.md) |
