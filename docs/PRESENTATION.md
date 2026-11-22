# TokenWatt — 5-Minute Live Presentation & Demo Script (`BUS216F`)

- **Slide Deck:** [docs/presentation.html](presentation.html) (7 slides, 16:9 keyboard-navigable via `→` / `←` / `Space`) and printable PDF [docs/presentation.pdf](presentation.pdf)
- **Target Duration:** Strictly **5:00** total (including **90 seconds** of live CLI + Streamlit app demo)
- **Student Q&A Reference:** [docs/WALKTHROUGH.md](WALKTHROUGH.md)
- **Demo Fallback Reference:** [docs/DEMO.md](DEMO.md) and verified screenshots in `docs/ui/`

---

## Pre-Flight Setup (2 Minutes Before Presenting)

Run these commands once before stepping up so the live demo terminal and browser tabs are hot-loaded:

```bash
cd /home/cristhian/Documents/bus216f-team-project

# 1. Seed deterministic offline catalog (21 GPUs, 12 benchmarks, 7 grids, 118 models, 124 offers)
.venv/bin/tokenwatt sync --offline

# 2. Optional: start local llama_cpp.server (Qwen2.5-3B-Instruct on 127.0.0.1:8765, or TOKENWATT_LLM_PORT=8766) for live LLM demo
# TOKENWATT_LLM_PORT=8766 ./scripts/run_local_llm.sh

# 3. Launch Streamlit dashboard in the background
.venv/bin/python -m streamlit run src/tokenwatt/app/streamlit_app.py --server.port 8501
```

Open three browser tabs side-by-side:
1. `docs/presentation.html` (full-screen slide deck starting on `#slide-1`)
2. `http://localhost:8501` (live TokenWatt Streamlit dashboard)
3. Terminal window zoomed cleanly for two short CLI commands (plus `docs/ui/dashboard-1440.png` & `docs/ui/assistant-llm-1440.png` open as instant zero-risk visual backups)

---

## Time-Boxed Speaker Run-of-Show (`0:00 – 5:00`)

| Segment | Time | Slide | Lead Speaker | Core Message |
|---|---|---|---|---|
| Hook & Dilemma | `0:00 – 0:50` | Slides 1–2 | `[Speaker 1]` | Why naive token-math fails (`84.00 GB` VRAM cliffs, `w_in = 0.10`, PUE/eGRID) |
| Architecture & Economics | `0:50 – 2:00` | Slides 3–4 | `[Speaker 2]` | Real OpenRouter/Vast.ai SQLite + `53.43M/day` break-even & `85.4%` energy swing |
| Anti-Hallucination AI & Rigor | `2:00 – 3:00` | Slides 5–6 | `[Speaker 3]` | "LLM extracts JSON; Python does math" (`79` cases, `226` tests, M1 feedback) |
| Live CLI + Streamlit Demo | `3:00 – 4:30` | Slide 7 + Live App | `[Speaker 1 / 2]` | Live CLI `compare` + `breakeven`, Streamlit crossover chart, AI Assistant |
| Executive Takeaways & Close | `4:30 – 5:00` | Slide 7 | `[Speaker 3]` | Three business & sustainability rules of thumb; invite Q&A |

---

## Slide-by-Slide Speaker Script

### `0:00 – 0:20` · Slide 1 — Title & Problem Hook (`[Speaker 1]`)
> "Good morning everyone — we are `[Team Member Names]`, and our BUS216F final project is **TokenWatt**, an AI Token FinOps, GPU Break-Even Sizing, and Scope 2 Carbon Planner.
>
> Every enterprise deploying an LLM today runs into the exact same blind spot: you pay cloud APIs smoothly per million tokens, or you rent GPUs by the hour in whole nodes—and most teams guess when to switch, while ignoring electricity and carbon footprint completely."

### `0:20 – 0:50` · Slide 2 — The FinOps & Sustainability Dilemma (`[Speaker 1]`)
> "Three physical rules break back-of-the-envelope spreadsheets:
> 1. **Hard VRAM Cliffs:** Self-hosted weights plus KV-cache overhead (`1.20x`) must fit on a node. Llama 3.1 70B at INT8 needs **84.00 GB**—so a real **48.00 GB** RTX 4090 spot rental isn't 'cheap', it is **infeasible** with `-36.00 GB` deficit.
> 2. **Asymmetric Prefill vs. Decode (`w_in = 0.10`):** Reading prompt tokens is roughly 10× faster than generating outputs, so `20M` input plus `5M` output tokens creates only `7,000,000` decode-equivalent tokens of GPU load.
> 3. **Scope 2 Energy & Carbon:** Idle rented GPUs still draw wattage cooled at `PUE = 1.25` across regional grids tracked by **EPA eGRID2022**."

### `0:50 – 1:25` · Slide 3 — MVC Architecture & Honest Data (`[Speaker 2]`)
> "TokenWatt implements clean MVC separation in Python:
> - **Ingestion (`storage.py`)** syncs **118** OpenRouter API models and **124** Vast.ai spot GPU offers alongside **21** GPU specs, **12** MLPerf/NVIDIA/arXiv benchmarks, and **7** eGRID regions into SQLite—working either live (`tokenwatt sync`) or reproducibly (`tokenwatt sync --offline`).
> - **Deterministic Engine (`engine/`)** splits sizing, financial break-even, and carbon math into pure Python functions with zero guessing—whenever a benchmark row uses a scaled proxy or user input, the CLI and UI explicitly tag it `[PROXY]`, `🟡 proxy`, or `🔴 user assumption`.
> - **Dual Interfaces:** Both a scriptable CLI and a 2-tab Streamlit + Plotly dashboard (`Dashboard` and `Sizing assistant (AI)`)."

### `1:25 – 2:00` · Slide 4 — Llama 3.1 70B Case Study (`[Speaker 2]`)
> "Look at what the real data reveals for **Llama 3.1 70B** (`$0.72/1M` input and output, 80% prompt ratio, 50% utilization):
> - At **25M tokens/day**, a real **4× A100 SXM4** spot node (`160 GB`, `$1.60/hr`) costs **`$38.47/day`** while the API costs just **`$18.00/day`**—staying on the API saves **`$20.47/day`**.
> - TokenWatt solves the analytical 1-node break-even at **`53,432,099 tokens/day`**.
> - Above that cliff, at **200M tokens/day**, three A100 nodes cost **`$115.41/day`** vs. **`$144.00/day`** API—saving **`$857.60/month`**.
> - Even better for ESG: switching to **1 node of 2× H100 NVL at FP16** keeps self-hosting cheaper (`$121.65/day`) while cutting electricity and Scope 2 CO₂e by **85.4%**, from `93.60` down to **`13.65 kWh/day`** (`4.75 kg CO2e`)."

### `2:00 – 2:35` · Slide 5 — Anti-Hallucination GenAI & 79-Case Evaluation (`[Speaker 3]`)
> "Non-technical product managers often want to describe workloads in plain English—like *'20 requests/min over a 12-hour shift on Llama 3.1 70B'*. But standard LLMs routinely hallucinate dollar math.
>
> Our rule is strict: **the LLM extracts typed JSON (`ExtractedWorkload`) only; Python computes 100% of the numbers.** We support a zero-dependency **Rules** engine (`0.004s`) and a local **Qwen2.5-3B-Instruct** model (`3.20–3.44s`), both audited in SQLite `ai_log`.
>
> Across **79 cases in 6 benchmarks**—tuning only on the 20-case dev set and keeping **59 cases held-out/blind**—Rules scores **86.1% (`68/79`)** and Local LLM scores **83.5% (`66/79`)**, beating rules on messy prose (`80.0%` on `review2`, `91.7%` on `blind5`) with just a **2.5% (`2/79`)** schema fallback rate."

### `2:35 – 3:00` · Slide 6 — Engineering Quality & Milestone 1 Follow-Up (`[Speaker 3]`)
> "To keep every number trustworthy:
> - Our automated `pytest` suite passes **`226 / 226` tests** across 16 files covering physics, cost break-even, carbon, AI parsing, and Streamlit UI contracts.
> - Three independent adversarial code reviews (`REVIEW-1` through `REVIEW-3`) hardened edge cases like infeasible VRAM, partial extraction warnings, and CLI/UI offer parity.
> - `[Insert 1–2 sentences reading the Milestone 1 Feedback bullets once filled on Slide 6]`.
> - And all prompts, agent logs, and session transcripts are packaged in `docs/AI-ATTRIBUTION.md`."

---

## `3:00 – 4:30` · Live App Demo Walkthrough (Slide 7)

Switch from slides to Terminal + Streamlit browser (`90 seconds` tight):

1. **Terminal (`30s`):** Run real 25M vs. break-even commands against offline SQLite:
   ```bash
   .venv/bin/tokenwatt compare \
     --model meta-llama/llama-3.1-70b-instruct \
     --tokens-in 20M --tokens-out 5M \
     --gpu "A100 SXM4" --tps 580
   ```
   Point out on screen: `API: $18.00/day` vs. `Self-Host: $38.47/day` (`API IS CHEAPER`), `84.00 GB` req VRAM (`160.00 GB` node), `31.20 kWh/day`, `10.86 kg CO2e/day`. Then show break-even:
   ```bash
   .venv/bin/tokenwatt breakeven \
     --model meta-llama/llama-3.1-70b-instruct \
     --gpu "A100 SXM4" --gpus 4 --prompt-ratio 0.80 --tps 580
   ```
   Point out: **`53,432,099 tokens/day`**.

2. **Streamlit Dashboard (`35s`):** Switch to `http://localhost:8501`:
   - On the **Dashboard** tab, highlight the **Break-even** Plotly step chart where the red step line (`$38.47/day`) crosses the blue diagonal API line (`53.43M tokens/day`, marked by the green break-even diamond), scroll through **Sizing and footprint**, then expand **"Show the math"** to trace every formula back to `docs/SPEC.md`.
   - Point out the sidebar selectors populated from SQLite (`118` OpenRouter models and Vast.ai GPUs from `124` synced offers, filterable in CLI via `.venv/bin/tokenwatt models --search llama-3.1`).

3. **AI Assistant (`25s`):** Open the **Sizing assistant (AI)** tab (or run `.venv/bin/tokenwatt assist "We process 20M prompt tokens and 5M completion tokens daily on Llama 3.1 70B at 50% utilization." --provider rules` in terminal if the local LLM server isn't started):
   - Paste `"20 requests per minute over a 12h shift, 900 prompt tokens and 180 completion tokens per request on Llama 3.1 70B INT8"`.
   - Click **Extract workload** -> highlight **Audit Computation** (`12,960,000` prompt / `2,592,000` completion) + **Extracted Quantities** + **"Use these inputs"** syncing directly to the deterministic sidebar.

*(Backup plan if Wi-Fi/port fails: immediately show verified CLI outputs in [docs/DEMO.md](DEMO.md) and the two 1440px Playwright screenshots `docs/ui/dashboard-1440.png` and `docs/ui/assistant-llm-1440.png`.)*

---

## `4:30 – 5:00` · Slide 7 — Executive Takeaways & Close (`[Speaker 3]`)

> "To wrap up with three practical takeaways from TokenWatt:
> 1. **Don't guess self-hosting ROI:** Below ~53.4M tokens/day on 70B, APIs win easily; above it, spot GPUs save hundreds to thousands monthly.
> 2. **Optimize hardware for both CFO and ESG:** Upgrading from 12× A100s to 2× H100 NVL at 200M/day keeps self-hosting cheaper than API while slashing power and Scope 2 carbon by **85.4%**.
> 3. **Separate GenAI from arithmetic:** Restrict LLMs to typed JSON parsing and leave pricing, sizing, and emissions in deterministic tested Python.
>
> Thank you—we welcome your questions!"

---

## Quick Q&A Prep (1-Line Verified Defenses — Full Details in [docs/WALKTHROUGH.md](WALKTHROUGH.md))

- **"Why weight input tokens at `w_in = 0.10`?"** Prefill processes prompt tokens in parallel (compute-bound, ~10× faster), whereas decode generates tokens one-by-one (memory-bandwidth-bound). Verified formula `L_eq = 0.10 * T_in + T_out` in `src/tokenwatt/engine/sizing.py` (`docs/DATA.md`).
- **"Where do prices and GPUs come from?"** Real API snapshots/fetches from OpenRouter (`118` models) and Vast.ai (`124` GPU offers), plus peer-reviewed/vendor hardware specs (`MLPerf v4.0`, NVIDIA, arXiv:2410.04466, EPA eGRID2022).
- **"How do you prevent the AI assistant from making up numbers?"** `WORKLOAD_JSON_SCHEMA` / `ExtractedWorkload` contains zero financial or carbon outputs; `validate_extracted_payload()` and `normalize_workload()` reject out-of-range fields and fall back deterministically (`2.5%` rate on 79 cases) before passing parameters to `compare()`.
- **"Why does `break_even` say `53.43M/day` even though 1 node capacity at 50% util shows `25.06M eq-tok/day`?"** With an 80% prompt / 20% output split, each raw token produces only `0.10*0.80 + 0.20 = 0.28` equivalent decode tokens (`53.43M * 0.28 = 14.96M <= 25.06M`), so 1 node genuinely serves the break-even traffic!
