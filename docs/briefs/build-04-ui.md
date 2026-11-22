# Build step 4 (sonnet, UI): TokenWatt Streamlit dashboard

You are the UI owner. Claude Opus is the orchestrator. Project: /home/cristhian/Documents/bus216f-team-project/
(read PLAN.md, docs/SPEC.md sections 1, 3, 6, 7, 9.2, docs/BUILD-NOTES.md, and src/tokenwatt/). The engine,
storage and CLI exist and pass 101 tests. agy8132b is fixing CLI/engine details in parallel (infeasible-node
handling adds `infeasible_reason` and None costs to ComparisonResult; a benchmark `lookup` with
verified/proxy/assumption labels is coming). Do not edit engine/, storage.py, fetchers/, cli.py or tests/;
only create src/tokenwatt/app/ (streamlit_app.py plus small helpers) and add streamlit/plotly to the `app`
extra if missing. Install with `.venv/bin/pip install -e ".[app]"`.

## Dashboard
- Sidebar: model picker (from the DB), daily prompt and completion tokens (number inputs with M/k help),
  GPU type and count (from offers in the DB), precision, utilization slider, w_in, PUE, grid region
  (grid_intensity.csv), and throughput: shows the benchmark lookup result with its label (verified / proxy /
  user assumption) and source link; the user can override it, which flips the label to "user assumption".
- Main, top: a verdict strip (API vs self-host per day and per month, which is cheaper, by how much).
- Break-even chart (plotly): API cost/day (line) and self-host cost/day (step function) over a volume range
  for the current input mix; mark the current workload and the 1-node break-even point.
- Sizing and footprint panel: required vs node VRAM, nodes, capacity, kWh/day, kg CO2e/day (labelled
  informational; Vast.ai prices include power).
- "Show the math" expander: every intermediate number of ComparisonResult with its formula and SPEC section,
  so a student can explain each value in the demo.
- Data freshness: when prices were synced, offline sample vs live, and a "Sync now" button that calls the
  existing sync functions (handle network failure with a clear message, keep cached data).
- Infeasible node: show the reason instead of costs.
- Leave a placeholder tab "Sizing assistant (AI)" with the text input and a note that the AI extractor is
  coming; the non-AI form (the sidebar) must work without any API key.
Design: light theme, clean, readable at 1440px and 1024px; no heavy custom CSS. Numbers formatted like the
CLI (money 2 decimals; $/1M 4 decimals; tokens with thousands separators).

## Verify
Run it headless (`.venv/bin/streamlit run src/tokenwatt/app/streamlit_app.py --server.headless true
--server.port 8611`), then use Playwright (python, headless chromium) to load it, check there is no
exception on the page, set SPEC Example 2 inputs (70B, 20M/5M, 4x... whatever offer exists, tps override
580) and confirm the API cost shows $18.00/day. Save screenshots to docs/ui/ (1440 and 1024 wide), look at
them, and fix what looks wrong. Stop the server when done.
Write docs/UI-NOTES.md (how to run, what is on screen, screenshots, known gaps). Append your prompt and a
summary to docs/ai-log/sonnet.md (tool: Claude Code, model: Claude Sonnet). Reply with a short summary.
