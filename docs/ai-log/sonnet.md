
## 2026-11-10: Build Step 4 (Streamlit dashboard)
- **Tool and Model**: Claude Code, Claude Sonnet
- **Prompt**: "Read and carry out /home/cristhian/Documents/bus216f-team-project/docs/briefs/build-04-ui.md"
- **Summary**: Created `src/tokenwatt/app/` (`streamlit_app.py`, `data.py`, `explain.py`, `fmt.py`): sidebar inputs, verdict strip, plotly break-even chart, sizing/footprint panel, "Show the math" table, freshness + Sync now, infeasible handling, AI-assistant placeholder tab. Installed the `app` extra. Verified headless with Playwright (no exception; API $18.00/day with tps override 580), screenshots in `docs/ui/`, fixed truncated metrics at 1024px. Wrote `docs/UI-NOTES.md`. No engine/storage/cli/tests edits.

## 2026-11-10: Build Step 6 (fix REVIEW-1, UI part)
- **Tool and Model**: Claude Code, Claude Sonnet
- **Prompt**: "Next task: read /home/cristhian/Documents/bus216f-team-project/docs/briefs/build-06.md and carry out the section addressed to sonnet."
- **Summary**: Rewrote `src/tokenwatt/app/streamlit_app.py` and edited `app/data.py`, `app/explain.py`: guards for empty models/offers/grid/benchmarks with always-available recovery buttons, forced assumption input when no benchmark, zero-load chart handling, no green marker and a VRAM reason for infeasible nodes, step chart starting at $0, parity rule, reliability >= 0.95 offer pick. Wired the "Sizing assistant (AI)" tab to `tokenwatt.ai` (extract -> editable form -> "Use these inputs" -> memo, shows which extractor ran). Checked with streamlit AppTest edge cases (empty DB, no grid, no benchmark, no offers, zero load, infeasible, AI flow) and Playwright (screenshots in `docs/ui/`). Updated `docs/UI-NOTES.md`. Shared offer selection from the builder was not yet available; noted as a gap.

## 2026-11-10: Build Step 7 (REVIEW-2 finding 6, UI part)
- **Tool and Model**: Claude Code, Claude Sonnet
- **Prompt**: "Next task: read /home/cristhian/Documents/bus216f-team-project/docs/briefs/build-07.md and carry out the section addressed to sonnet."
- **Summary**: Reworked the AI tab in `src/tokenwatt/app/streamlit_app.py`: safe handling of None/NaN/out-of-range extractor values (warning, editable form), extractor choice (auto/rules/local LLM), provider-ran and fallback banner, latency, "start scripts/run_local_llm.sh" hint when the local server is unreachable, accuracy expander reading docs/eval/SUMMARY.md, memo only after a successful comparison. Checked with AppTest (1% utilization, no-info text, local LLM down) and Playwright; new screenshots in `docs/ui/`; updated `docs/UI-NOTES.md`.
