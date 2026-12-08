# TokenWatt — 2:30 Live Demo Run Sheet (`6:00 – 8:30`)

- **Presenter:** Juliana Salcedo (second half of the 10-minute BUS216F presentation)
- **Duration:** **2:30** (`6:00 – 8:30` in the 10-minute run-of-show, Slide 10 of the 3D deck)
- **Mode:** 100% offline-reproducible (`tokenwatt sync --offline` + `--provider rules`, zero network/API keys required)
- **All numbers below were re-verified live against `.venv/bin/tokenwatt` on 2026-12-07.**

---

## Pre-Flight Checklist (Before Stepping Up)

```bash
# From the repository root:
.venv/bin/tokenwatt sync --offline
make app
# Optional (only if running the local Qwen2.5-3B LLM server):
# ./scripts/run_local_llm.sh
```

Have two windows ready:
1. **Terminal** zoomed to large font at the repository root.
2. **Browser** open to `http://localhost:8501` (Streamlit dashboard), with `docs/ui/dashboard-1440.png` and `docs/ui/assistant-llm-1440.png` ready as instant visual backups.

---

## Timing Breakdown (`2:30` Total)

| Window | Step | Surface | What the Audience Sees |
|---|---|---|---|
| `0:00 – 0:20` | 1. Offline sync & catalog | Terminal | 21 GPUs, 12 benchmarks, 7 EPA grids, 118 OpenRouter models, 124 Vast.ai offers |
| `0:20 – 0:50` | 2. Low-volume compare (25M/day) | Terminal | API `$18.00/day` beats 4× A100 `$38.47/day`; 84 GB VRAM; 31.20 kWh & 10.86 kg CO₂e |
| `0:50 – 1:15` | 3. Break-even step function | Terminal | 1-node crossing at `53,432,099 tok/day`; 2-node reset at 100M; `$28.59/day` saved at 200M |
| `1:15 – 1:55` | 4. Interactive Streamlit Dashboard | Browser | Step-function Plotly chart, VRAM/carbon panel, **"Show the math"** expander |
| `1:55 – 2:30` | 5. AI Sizing Assistant | Browser / CLI | Plain-English shift prompt → typed JSON (`12.96M` / `2.592M`) → Python math & executive memo |

---

## Step 1 (`0:00 – 0:20`) · Offline Catalog Sync & Model Lookup

### Commands
```bash
.venv/bin/tokenwatt sync --offline
.venv/bin/tokenwatt models --search llama-3.1
```

### Expected Key Output (Verified)
```text
Loaded reference CSVs from data/reference: {'gpu_specs': 21, 'throughput_benchmarks': 12, 'grid_intensity': 7}
Running offline sync from sample data...
Ingested 118 models from openrouter-2026-11-10.json
Ingested 124 GPU offers from vastai-2026-11-10.json
Sync completed successfully.
```
- `meta-llama/llama-3.1-70b-instruct` — `70.0B` params, `$0.7200 / 1M` prompt, `$0.7200 / 1M` completion, `131,072` context.
- `meta-llama/llama-3.1-8b-instruct` — `8.0B` params, `$0.0200 / 1M` prompt, `$0.0400 / 1M` completion, `131,072` context.

### What to Point At
- Five real datasets load into SQLite (`tokenwatt.db`) offline in under a second—no flaky guest Wi-Fi dependency.

---

## Step 2 (`0:20 – 0:50`) · Low-Volume Comparison (`25M tokens/day`)

### Command
```bash
.venv/bin/tokenwatt compare \
  --model meta-llama/llama-3.1-70b-instruct \
  --tokens-in 20M --tokens-out 5M \
  --gpu "A100 SXM4" --tps 580
```

### Expected Key Output (Verified)
- **Workload:** `20,000,000` prompt / `5,000,000` completion (`25,000,000 total tok/day`) → **`7,000,000` output-equivalent tokens/day** (`w_in = 0.10`).
- **Candidate Node:** `4x A100 SXM4 (160 GB total VRAM, $1.60/hr on Vast.ai)`.
- **Daily Cost:** OpenRouter API **`$18.00 / day`** (`$540.00 / month`) vs. Self-Hosted **`$38.47 / day`** (`$1154.13 / month`) → **`-$20.47 / day -> API IS CHEAPER`**.
- **VRAM Sizing:** Required **`84.00 GB`** (`INT8 + 20%`) vs. Node **`160.00 GB`** (`+76.00 GB` headroom), `1 node(s)` (`4 GPUs`), throughput `580.0 tok/s (user assumption)`.
- **Sustainability (Informational):** **`31.20 kWh / day`** (`936.00 kWh / month`) and **`10.86 kg CO2e / day`** (`325.73 kg CO2e / month`).

*(Optional 10-second Q&A check — infeasible VRAM guard: running `--gpu "RTX 4090" --gpus 1 --tps 100` prints `not feasible: needs 84.00 GB, node has 48.00 GB`, `Insufficient VRAM: -36.00 GB`, `nodes=0`, `API IS CHEAPER`.)*

---

## Step 3 (`0:50 – 1:15`) · Break-Even Step Function

### Command
```bash
.venv/bin/tokenwatt breakeven \
  --model meta-llama/llama-3.1-70b-instruct \
  --gpu "A100 SXM4" --gpus 4 --prompt-ratio 0.80 --tps 580
```

### Expected Key Output (Verified)
- **1-Node Financial Break-Even:** **`53,432,099 tokens/day`** (`Physical Feasibility on 1 Node: True`, load `14,960,988 <= 25.06M` eq-tok cap).
- **Step-Function Highlights:**
  - `25,000,000 tok/day`: API `$18.00` vs. 1 node `$38.47` → **API (cheaper)**
  - `53,432,099 tok/day`: API `$38.47` vs. 1 node `$38.47` → **Parity**
  - `75,000,000 tok/day`: API `$54.00` vs. 1 node `$38.47` → **Self-Host (`$15.53` savings)**
  - `100,000,000 tok/day`: API `$72.00` vs. 2 nodes `$76.94` → **API (cheaper)** *(step reset)*
  - `200,000,000 tok/day`: API `$144.00` vs. 3 nodes `$115.41` → **Self-Host (`$28.59/day` = `$857.60/mo` savings)**

---

## Step 4 (`1:15 – 1:55`) · Streamlit Dashboard (`http://localhost:8501`)

1. Point to the **sidebar** populated from SQLite (`meta-llama/llama-3.1-70b-instruct`, `20M` prompt, `5M` completion, `4× A100 SXM4`).
2. Highlight the **Break-even** Plotly chart: blue linear API line crossing the red step-function rental line at **`53.43M tokens/day`** (green diamond).
3. Scroll briefly past **Sizing and footprint** (`84.0 GB`, `31.20 kWh/day`, `10.86 kg CO2e/day`) and click **"Show the math"** to show every formula and `docs/SPEC.md` reference.

---

## Step 5 (`1:55 – 2:30`) · AI Sizing Assistant (`Sizing assistant (AI)` Tab or CLI)

### In Streamlit (`Sizing assistant (AI)` tab)
1. Select provider **`Rules`** (instant 4 ms, zero setup) or **`Local LLM`** (if `run_local_llm.sh` is running).
2. Paste:
   `20 requests per minute over a 12h shift, 900 prompt tokens and 180 completion tokens per request on Llama 3.1 70B INT8`
3. Click **Extract workload** → point out:
   - Extracted daily volumes: **`12,960,000` prompt / `2,592,000` completion** (`15,552,000` total tok/day).
   - Utilization note: **`assumed 50%, not stated`** (never silent!).
   - Click **"Use these inputs"** to push directly into the deterministic sidebar.

### CLI Equivalent (Verified Output — Instant Fallback)
```bash
.venv/bin/tokenwatt assist \
  "20 requests per minute over a 12h shift, 900 prompt tokens and 180 completion tokens per request on Llama 3.1 70B INT8" \
  --provider rules --tps 580 --gpu "A100 SXM4" --gpus 4
```
- Extracts `12,960,000` prompt / `2,592,000` completion (`3,888,000` eq-tok/day), `Notes: assumed 50%, not stated`.
- Computes API **`$11.20 / day`** (`$335.92 / month`) vs. Self-Hosted **`$38.47 / day`** (`$1154.13 / month`), saving **`$27.27 / day`** (`$818.21 / month`) on API, and prints `Conclusion: MANAGED API RECOMMENDED (Below Break-Even Volume)` with break-even `53,432,099 tokens/day` and `31.20 kWh/day` (`10.86 kg CO2e/day`).

---

## Fallback Plan (If Anything Fails Live)

| Failure Mode | Immediate Recovery |
|---|---|
| Classroom Wi-Fi / API rate limit | Already mitigated: run `.venv/bin/tokenwatt sync --offline` (reads bundled Nov 10 snapshots in `data/samples/`). |
| Local LLM server (`Qwen2.5-3B`) not running or slow | Use `--provider rules` in CLI or **Rules** radio in Streamlit (deterministic 4 ms extraction, identical JSON contract). |
| Browser port `8501` blocked or Streamlit slow | Show the verified CLI outputs above plus the captured 1440px UI screenshots `docs/ui/dashboard-1440.png` and `docs/ui/assistant-llm-1440.png`. |
