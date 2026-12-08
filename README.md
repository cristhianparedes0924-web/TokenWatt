# TokenWatt

Capacity planning, FinOps, and sustainability analysis for open-weight Large Language Models (LLMs).
Evaluates the trade-offs between commercial per-token APIs (OpenRouter) and dedicated cloud GPU rentals (Vast.ai).

- **Team:** Cristhian Paredes · Juliana Salcedo
- **Course:** BUS216F, Brandeis IBS, Fall 2026 (Python & Applications to Business Analytics II)

---

## 1. Installation

Requires Python 3.12+.

```bash
# Clone and enter the repository
git clone https://github.com/cristhianparedes0924-web/TokenWatt.git && cd TokenWatt

# Create and activate virtual environment
python3.12 -m venv .venv
source .venv/bin/activate

# Install package in editable mode with Streamlit UI and dev/test dependencies
pip install -e ".[app,dev]"
```

You can also install the pinned runtime dependencies from `requirements.txt` directly:
```bash
pip install -r requirements.txt
pip install -e .
```

Or use the `Makefile` shortcut:
```bash
make setup
```

Verify installation:
```bash
.venv/bin/tokenwatt --help
```

---

## 2. Offline Quickstart & Streamlit Dashboard

TokenWatt runs completely offline using cached JSON snapshots and curated reference benchmark CSVs:

```bash
# Ingest reference tables (21 GPU specs, 12 throughput benchmarks, 7 grid regions)
# and offline API snapshots (118 OpenRouter models, 124 Vast.ai GPU offers) into SQLite:
.venv/bin/tokenwatt sync --offline
```

Launch the interactive Streamlit + Plotly web dashboard (auto-seeds from `data/samples/` if `tokenwatt.db` is empty):
```bash
make app
# or directly:
.venv/bin/streamlit run src/tokenwatt/app/streamlit_app.py
```

---

## 3. Command-Line Usage & Verified Outputs

### Command 1: Model Catalog Search (`models`)

Search the OpenRouter commercial API model catalog by model slug or name:

```bash
.venv/bin/tokenwatt models --search llama
```

**Real Output (Verified):**
```text
                       TokenWatt Model Catalog (5 models)                       
┏━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━┳━━━━━━━━━┓
┃ Model Slug (ID)       ┃ Params (B) ┃ Prompt $/1M ┃ Completion $/1M ┃ Context ┃
┡━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━╇━━━━━━━━━┩
│ meta-llama/llama-3.1- │      70.0B │     $0.7200 │         $0.7200 │ 131,072 │
│ 70b-instruct          │            │             │                 │         │
│ meta-llama/llama-3.3- │      70.0B │     $0.7100 │         $0.7100 │ 131,072 │
│ 70b-instruct          │            │             │                 │         │
│ meta-llama/llama-3.1- │       8.0B │     $0.0200 │         $0.0400 │ 131,072 │
│ 8b-instruct           │            │             │                 │         │
│ meta-llama/llama-3.2- │       3.0B │     $0.0500 │         $0.3300 │ 131,072 │
│ 3b-instruct           │            │             │                 │         │
│ meta-llama/llama-3.2- │       1.0B │     $0.0270 │         $0.2010 │  60,000 │
│ 1b-instruct           │            │             │                 │         │
└───────────────────────┴────────────┴─────────────┴─────────────────┴─────────┘
```

---

### Command 2: API vs. Self-Hosting Comparison (`compare`)

Run comparative financial, sizing, and sustainability evaluation between commercial API and dedicated cloud GPU rentals. Includes candidate node selection rule, benchmark provenance, and top alternative offers:

```bash
.venv/bin/tokenwatt compare --model meta-llama/llama-3.1-70b-instruct --tokens-in 20M --tokens-out 5M --gpu "A100 SXM4" --tps 580 --show-offers 3
```

**Real Output (Verified):**
```text
================================================================================
TOKENWATT INFERENCE ARCHITECTURE EVALUATION
================================================================================
Target Model:      meta-llama/llama-3.1-70b-instruct (70.0B params)
Workload:          20,000,000 prompt / 5,000,000 completion (25,000,000 total tok/day)
Computational Load:7,000,000 output-equivalent tokens/day (w_in = 0.10)
Serving Config:    INT8 Precision | 50.0% Target Utilization | PUE 1.25
Candidate Node:    4x A100 SXM4 (160 GB total VRAM, $1.60/hr on Vast.ai)
Selection Rule:    cheapest feasible offer with reliability >= 0.95 for GPU A100 SXM4; 1 alternatives
================================================================================

1. FINANCIAL COST BREAKDOWN
--------------------------------------------------------------------------------
Metric                         OpenRouter API            Self-Hosted (Vast.ai)
--------------------------------------------------------------------------------
Daily Cost                     $18.00 / day             $38.47 / day
Monthly Cost (30-day)          $540.00 / month           $1154.13 / month
Unit Cost ($/1M tokens)        $0.7200 / 1M              $1.5388 / 1M
Net Savings with Self-Host:    -$20.47 / day (-$614.13 / month) -> API IS CHEAPER

2. HARDWARE SIZING & CAPACITY
--------------------------------------------------------------------------------
Required VRAM (INT8 + 20%):    84.00 GB
Candidate Node VRAM:           160.00 GB (Sufficient Headroom: +76.00 GB)
Throughput:                    580.0 output tokens/sec (throughput is a user assumption)
Throughput Scope:              user assumption
Throughput Source:             user input via --tps
Node Capacity @ 50% Util:      25,056,000 eq-tokens/day
Discrete Nodes Required:       1 node(s) (4 GPUs total)

3. SUSTAINABILITY & EMISSIONS (Informational)
--------------------------------------------------------------------------------
Daily Electricity Draw:        31.20 kWh / day (936.00 kWh / month)
Daily Carbon Emissions:        10.86 kg CO2e / day (325.73 kg CO2e / month)
*Note: Vast.ai rental rates include power; electricity is not added to rental cost.
================================================================================
                       Top 1 Alternative Feasible Offers                        
┏━━━━━━━━━━┳━━━━━━━━━━━┳━━━━━━┳━━━━━━━━━━━┳━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━┓
┃          ┃           ┃      ┃     Total ┃      Rate ┃            ┃           ┃
┃ Offer ID ┃ GPU       ┃ GPUs ┃      VRAM ┃    ($/hr) ┃ Reliabili… ┃ Location  ┃
┡━━━━━━━━━━╇━━━━━━━━━━━╇━━━━━━╇━━━━━━━━━━━╇━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━┩
│ 60014981 │ A100 SXM4 │    4 │  160.0 GB │ $2.1385/… │     0.9918 │ Californ… │
│          │           │      │           │           │            │ US        │
└──────────┴───────────┴──────┴───────────┴───────────┴────────────┴───────────┘
```

#### Automatic Benchmark Matching & Hardware Selection
When `--gpu` and `--tps` are omitted, TokenWatt automatically searches across benchmarked GPUs for the cheapest feasible offer:

```bash
.venv/bin/tokenwatt compare --model meta-llama/llama-3.1-8b-instruct --tokens-in 4M --tokens-out 1M
```

Selected GPU: `1x RTX 3090 (24 GB total VRAM, $0.09/hr on Vast.ai)`, with throughput `45.2 output tokens/sec [PROXY]` automatically retrieved from reference benchmark (`arXiv:2410.04466 Survey (1x RTX 3090)`, labelled as single-stream `batch size=1` conservative lower bound).

#### Infeasible Hardware Guard
If a selected node has insufficient VRAM (e.g., 70B INT8 requiring `84.00 GB` evaluated against a `48.00 GB` 1x RTX 4090 offer in the offline Vast.ai catalog):
```bash
.venv/bin/tokenwatt compare --model meta-llama/llama-3.1-70b-instruct --tokens-in 20M --tokens-out 5M --gpu "RTX 4090" --gpus 1 --tps 100
```
TokenWatt explicitly reports:
`not feasible: needs 84.00 GB, node has 48.00 GB` (`Insufficient VRAM: -36.00 GB`, `nodes=0`, `savings=N/A`, `cheaper=API`).

---

### Command 3: Break-Even Volume Analysis (`breakeven`)

Calculate financial break-even volume, 1-node physical saturation check, and multi-volume step function comparison:

```bash
.venv/bin/tokenwatt breakeven --model meta-llama/llama-3.1-70b-instruct --gpu "A100 SXM4" --gpus 4 --prompt-ratio 0.80 --tps 580
```

**Real Output (Verified):**
```text
================================================================================
BREAK-EVEN VOLUME ANALYSIS: meta-llama/llama-3.1-70b-instruct
================================================================================
Workload Mix:           80% prompt / 20% completion (alpha_mix = 0.2800 eq-tok/tok)
Effective API Price:    $0.0000007200 / token ($0.7200 / 1M)
1-Node 24h Rental:      $38.47 / day (4x A100 SXM4 @ $1.60/hr)
Throughput Provenance:  580.0 output tokens/sec (user assumption)
1-Node Capacity:        25,056,000 eq-tokens/day @ 50% utilization (580.0 tok/s)

1-Node Financial Break-Even:    53,432,099 tokens/day
Physical Feasibility on 1 Node:  True (Load at break-even = 14,960,988 eq-tok <= 25.06M cap)

STEP-FUNCTION VOLUME COMPARISON:
Volume (tokens/day)   API Cost/day   T_eq/day        Nodes Needed   Self-Host Cost/day   Optimal Choice
--------------------------------------------------------------------------------------------------------
10,000,000            $7.20          2,800,000       1              $38.47              API (cheaper)
25,000,000            $18.00         7,000,000       1              $38.47              API (cheaper)
50,000,000            $36.00         14,000,000      1              $38.47              API (cheaper)
53,432,099            $38.47         14,960,988      1              $38.47              Parity
75,000,000            $54.00         21,000,000      1              $38.47              Self-Host ($15.53 savings)
100,000,000           $72.00         28,000,000      2              $76.94              API (cheaper)
150,000,000           $108.00        42,000,000      2              $76.94              Self-Host ($31.06 savings)
200,000,000           $144.00        56,000,000      3              $115.41             Self-Host ($28.59 savings)
250,000,000           $180.00        70,000,000      3              $115.41             Self-Host ($64.59 savings)
================================================================================
```

---

## 4. Testing, Packaging & Verification (`Makefile` & `Dockerfile`)

Run the full **226-test** `pytest` suite (`tests/` across 16 modules):
```bash
.venv/bin/python -m pytest -q
# Verified: 226 passed
```

### `Makefile` Targets
- `make setup`: Creates `.venv` (Python 3.12) and installs editable package with `.[app,dev]`.
- `make test`: Runs `.venv/bin/python -m pytest -q`.
- `make demo-offline`: Runs offline sync, `models --search llama`, and SPEC Example 2 `compare`.
- `make app`: Starts Streamlit dashboard (`src/tokenwatt/app/streamlit_app.py`).
- `make eval-rules`: Runs `tokenwatt eval-ai --provider rules --dataset docs/eval/workloads.json`.
- `make verify`: Runs full test suite + CLI smoke sync & eval against an isolated `/tmp/tokenwatt-verify*` database, then cleans up.

### Container Packaging (`Dockerfile`)
The included `Dockerfile` builds on `python:3.12-slim`, installs `.[app]`, sets `TOKENWATT_DB=/app/tokenwatt.db` and `TOKENWATT_LLM_BASE_URL=http://host.docker.internal:8765/v1`, copies `docs/eval/SUMMARY.md`, pre-seeds the offline SQLite database via `tokenwatt sync --offline --db "${TOKENWATT_DB}"`, and launches Streamlit on port `8501`. *(Note: Docker CLI was absent in the development environment, so image build was linted but not executed locally.)*

---

## 5. AI Sizing Assistant & 79-Case Evaluation

TokenWatt includes an AI Workload Sizing Assistant that translates plain-English business requirements into structured quantities while keeping **all arithmetic, sizing, and cost math strictly in Python** (`SPEC Section 7.1`).

### Option A: Local LLM (100% Free, Private, Offline)
Run an OpenAI-compatible local server using `llama-cpp-python` and `Qwen2.5-3B-Instruct` GGUF:
```bash
# 1. Start the local LLM server on 127.0.0.1:8765 (configurable via TOKENWATT_LLM_PORT)
./scripts/run_local_llm.sh

# 2. Run the sizing assistant using the local model
.venv/bin/tokenwatt assist "20M prompt and 5M completion tokens daily on Llama-3.1-70B-Instruct" --provider local-llm
```

### Option B: Deterministic Grammar Extractor (Zero Setup)
No API keys or GPU required. Executes in ~4 ms using role-tagged regex parsing:
```bash
.venv/bin/tokenwatt assist "We process 25,000 queries daily with 1,000 input tokens and 200 output tokens on Llama-3.1-70B INT8" --provider rules
```

### Option C: External LLM (Gemini or OpenAI-compatible)
```bash
export GEMINI_API_KEY="your-gemini-key"
.venv/bin/tokenwatt assist "Support chatbot handling 10,000 conversations a day on Llama-3.1-8B" --provider gemini
```

### Benchmarking Across All 6 Datasets (79 Cases Total)
Combined Build 10 accuracy across all 79 cases (`docs/eval/SUMMARY.md`): **`86.1% (68/79)`** for `rules` (`0.004–0.005 s/call`) and **`83.5% (66/79)`** for `local-llm` (`3.20–3.44 s/call`, **`2.5%`** fallback rate):
```bash
make eval-rules
.venv/bin/tokenwatt eval-ai --provider local-llm --dataset docs/eval/blind5-cases.json
```

---

## 6. Presenting (10-Minute Talk + Live Demo)

- **Primary 3D Deck:** Open [presentation-deck/dist/index.html](presentation-deck/dist/index.html) in Chrome, Brave, or Edge (self-contained offline bundle; static export at [presentation-deck/TokenWatt-slides.pdf](presentation-deck/TokenWatt-slides.pdf)).
  - Press **`F`** for fullscreen on the projector and **`P`** for the synchronized presenter view (script, tips, 10:00 timer, slide list) on your laptop.
  - Keys: `→` / `Space` next, `←` back, `1`–`9` & `0` slides 1–10, `-` slide 11, `=` slide 12, `T` slide 13, `End` / `M` Q&A math backup, `B` black screen.
- **Backup Deck:** [docs/presentation.pdf](docs/presentation.pdf) (generated from [docs/presentation.html](docs/presentation.html)).
- **Live Demo Prep (`6:00–8:30`, see [docs/DEMO.md](docs/DEMO.md)):**
  ```bash
  make setup
  .venv/bin/tokenwatt sync --offline
  make app
  ```

---

## 7. Course Deliverables & Documentation Index

- **Primary 3D Deck & Notes:** [presentation-deck/dist/index.html](presentation-deck/dist/index.html) ([PDF](presentation-deck/TokenWatt-slides.pdf)) & [presentation-deck/SPEAKER-NOTES.md](presentation-deck/SPEAKER-NOTES.md)
- **Presentation Script (who says what, 10 min + Q&A cheat sheet):** [docs/SCRIPT.md](docs/SCRIPT.md), click-by-click Word version [docs/TokenWatt-Presenter-Script.docx](docs/TokenWatt-Presenter-Script.docx), short 7-minute version [docs/TokenWatt-Presenter-Script-7min.docx](docs/TokenWatt-Presenter-Script-7min.docx)
- **Backup HTML/PDF Deck & Run-of-Show:** [docs/presentation.html](docs/presentation.html) ([PDF](docs/presentation.pdf)) & 10-minute run-of-show [docs/PRESENTATION.md](docs/PRESENTATION.md)
- **Live Demo Run Sheet (2:30):** [docs/DEMO.md](docs/DEMO.md)
- **Student Walkthrough:** [docs/WALKTHROUGH.md](docs/WALKTHROUGH.md)
- **Test & Audit Report (226 Tests):** [docs/TEST-REPORT.md](docs/TEST-REPORT.md)
- **AI Evaluation Summary (79 Cases / 6 Benchmarks):** [docs/eval/SUMMARY.md](docs/eval/SUMMARY.md)
- **UI Notes & Screenshots:** [docs/UI-NOTES.md](docs/UI-NOTES.md) (`docs/ui/*.png`)
- **BUS216F AI Attribution & Transcript Export:** [docs/AI-ATTRIBUTION.md](docs/AI-ATTRIBUTION.md) & `scripts/export_ai_transcript.py` -> [docs/AI-TRANSCRIPT-APPENDIX.md](docs/AI-TRANSCRIPT-APPENDIX.md)
