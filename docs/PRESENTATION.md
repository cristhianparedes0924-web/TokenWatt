# TokenWatt — 10-Minute Presentation Run-of-Show (`BUS216F`)

- **Team:** Cristhian Paredes · Juliana Salcedo
- **Course:** BUS216F Python & Applications to Business Analytics II, Brandeis International Business School (Fall 2026)
- **Primary Deck (3D):** [presentation-deck/dist/index.html](../presentation-deck/dist/index.html) ([PDF](../presentation-deck/TokenWatt-slides.pdf), [Notes](../presentation-deck/SPEAKER-NOTES.md))
- **Backup Deck (HTML/PDF):** [docs/presentation.html](presentation.html) ([PDF](presentation.pdf))
- **Target Duration:** **10:00** total + Q&A (Cristhian Paredes `0:00–5:00`, Juliana Salcedo `5:00–10:00` including **2:30** live demo)
- **Live Demo Run Sheet:** [docs/DEMO.md](DEMO.md)
- **Student Q&A Reference:** [docs/WALKTHROUGH.md](WALKTHROUGH.md)

*(Note: This file holds the 10-minute run-of-show and demo setup. Provisional spoken cues live in `presentation-deck/src/content.ts` and `presentation-deck/SPEAKER-NOTES.md`.)*

---

## 1. Ten-Minute Run-of-Show (`0:00 – 10:00` + Q&A)

| # | 3D Deck Slide ID | Title | Speaker | Time | Grading Point | Backup Deck Slide |
|---:|---|---|---|---|---|---|
| 1 | `title` | TokenWatt | Cristhian Paredes | `0:00–0:30` | Title & team intro | Slide 1 |
| 2 | `problem` | The real problem | Cristhian Paredes | `0:30–1:30` | Problem definition, motivation, real problem | Slide 2 |
| 3 | `dilemma` | The dilemma | Cristhian Paredes | `1:30–2:10` | Problem definition | Slide 3 |
| 4 | `data` | Approach & design (how it works) | Cristhian Paredes | `2:10–3:10` | Approach & design | Slide 4 |
| 5 | `vram` | Rule 1: memory | Cristhian Paredes | `3:10–3:45` | Approach & design (sizing physics) | Slide 5 |
| 6 | `breakeven` | Rule 2: load & cost | Cristhian Paredes | `3:45–4:30` | Approach & design (FinOps break-even) | Slide 5 |
| 7 | `esg` | Rule 3: energy | Cristhian Paredes | `4:30–5:00` | Approach & design (Scope 2 carbon) | Slide 5 |
| 8 | `ai` | AI assistant | Juliana Salcedo | `5:00–5:40` | Approach & design (GenAI + eval) | Slide 6 |
| 9 | `quality` | Quality | Juliana Salcedo | `5:40–6:00` | Verification & attribution | Slide 7 |
| 10 | `demo` | Live demo | Juliana Salcedo | `6:00–8:30` | Live demo (CLI + Streamlit + AI) | Slide 8 |
| 11 | `challenges` | Challenges & what we learned | Juliana Salcedo | `8:30–9:15` | Challenges & learnings | Slide 9 |
| 12 | `next` | Limits & future improvements | Juliana Salcedo | `9:15–9:40` | Future improvements | Slide 10 |
| 13 | `takeaways` | Takeaways + Thank you / Questions | Juliana Salcedo | `9:40–10:00` | Summary & close | Slide 11 |
| — | `math` | Backup: the math (appendix) | Anyone | `Q&A` | Formula audit (`docs/SPEC.md`) | — |

---

## 2. Pre-Flight Setup (2 Minutes Before Presenting)

Run these commands once from the repository root so the terminal and browser tabs are ready:

```bash
# 1. Seed deterministic offline catalog (21 GPUs, 12 benchmarks, 7 grids, 118 models, 124 offers)
.venv/bin/tokenwatt sync --offline

# 2. Optional: start local Qwen2.5-3B server for live LLM extraction
# ./scripts/run_local_llm.sh

# 3. Launch Streamlit dashboard
make app
```

Keep ready:
1. `presentation-deck/dist/index.html` in Chrome, Brave, or Edge (`F` fullscreen on projector, `P` presenter view on laptop).
2. `http://localhost:8501` (live TokenWatt Streamlit dashboard).
3. Zoomed terminal window for the CLI commands below (plus `docs/presentation.pdf` and `docs/ui/*.png` as instant visual backups).

---

## 3. Live Demo Steps (`6:00 – 8:30`, Juliana Salcedo)

See [docs/DEMO.md](DEMO.md) for full verified terminal outputs and narration cues.

1. **Offline Catalog Sync (`0:20`):**
   ```bash
   .venv/bin/tokenwatt sync --offline
   ```
   Highlight: `21` GPU specs, `12` benchmarks, `7` EPA eGRID regions, `118` OpenRouter models, `124` Vast.ai offers synced to SQLite.
2. **Low-Volume Comparison (`0:30`):**
   ```bash
   .venv/bin/tokenwatt compare \
     --model meta-llama/llama-3.1-70b-instruct \
     --tokens-in 20M --tokens-out 5M \
     --gpu "A100 SXM4" --tps 580
   ```
   Highlight: `API $18.00/day` vs. `Self-Host $38.47/day` (`API IS CHEAPER`), `84.00 GB` required VRAM (`160.00 GB` node), `31.20 kWh/day`, `10.86 kg CO2e/day`.
3. **Break-Even Step Function (`0:25`):**
   ```bash
   .venv/bin/tokenwatt breakeven \
     --model meta-llama/llama-3.1-70b-instruct \
     --gpu "A100 SXM4" --gpus 4 --prompt-ratio 0.80 --tps 580
   ```
   Highlight: `53,432,099 tokens/day` 1-node break-even, node jump at 100M/day, and `$28.59/day` (`$857.60/month`) savings at 200M/day.
4. **Streamlit Dashboard (`0:45`):** Open `http://localhost:8501` → show the Plotly step-function break-even chart, `Sizing and footprint`, and expand **"Show the math"**.
5. **AI Sizing Assistant (`0:30`):** Open **Sizing assistant (AI)** tab (or run `.venv/bin/tokenwatt assist "We process 20M prompt tokens and 5M completion tokens daily on Llama 3.1 70B at 50% utilization." --provider rules`), paste `"20 requests per minute over a 12h shift, 900 prompt tokens and 180 completion tokens per request on Llama 3.1 70B INT8"`, click **Extract workload**, and click **Use these inputs**.

**Fallback if Wi-Fi or local LLM is unavailable:** `tokenwatt sync --offline` + `--provider rules` (4 ms, zero network) + `docs/ui/dashboard-1440.png` and `docs/ui/assistant-llm-1440.png`.
