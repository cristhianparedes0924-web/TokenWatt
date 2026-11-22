# TokenWatt: speaker notes

Generated from `src/content.ts` by `npm run notes`. Press **→** wherever you see ▸.

Spoken script ≈ 189 s at 150 words/min, plus the 90 s live demo ≈ 4:39 of 5:00.

> **Still to fill in:** Team names (TEAM in src/content.ts); Milestone 1 feedback (M1_FEEDBACK in src/content.ts); Who presents each part (SPEAKERS in src/content.ts).

## Before you start

1. Open `dist/index.html` in Chrome or Edge, press **F** for fullscreen on the projector and **P** for the presenter view on your laptop.
2. For the demo: `cd` into the project, run `.venv/bin/tokenwatt sync --offline`, start Streamlit (`make app`) and keep a terminal ready.
3. Backup if anything fails: `docs/DEMO.md` and the screenshots in `docs/ui/`.

## 1. TokenWatt

*Speaker 1 · 0:00–0:15 · ~14 s*

Hi, we're [your names]. Every company deploying AI faces one question: keep paying an API per token, or rent GPUs and run the model yourself? Most teams guess. TokenWatt measures it, including electricity and carbon.

## 2. The dilemma

*Speaker 1 · 0:15–0:35 · 3 reveals · ~20 s*

There are two ways to run an open model like Llama. ▸ An API is pay-as-you-go: the cost grows in a straight line. ▸ Renting GPUs is paid by the hour, in whole servers: the cost jumps in steps. Which one is cheaper depends on three things: memory, GPU load and energy.

## 3. How it works

*Speaker 1 · 0:35–1:00 · 3 reveals · ~26 s*

Here's how we built it. Real data: 118 OpenRouter models, 124 Vast.ai GPU offers, 21 GPU specs, 12 published benchmarks and 7 EPA power grids, all stored in SQLite, live or offline. ▸ A pure-Python engine does the sizing, cost and carbon math, and tags every number as verified, proxy or user assumption. ▸ Two views share that engine: a command line and a Streamlit dashboard. That's MVC.

> **Tip:** Prices are a snapshot from Nov 10, 2026; `tokenwatt sync` refreshes them live.

## 4. Rule 1: memory

*Speaker 2 · 1:00–1:20 · 3 reveals · ~23 s*

Rule 1: the model has to fit. Llama 3.1 70B at INT8 is 70 billion parameters at one byte each, plus 20% for the cache: 84 GB. ▸ A cheap 48 GB GPU isn't cheap, it's impossible: 36 GB short. TokenWatt rejects it instead of showing fake savings. ▸ A 4× A100 node has 160 GB, so it fits.

> **Tip:** If asked: the 48 GB RTX 4090 is a modified card listed on Vast.ai; a stock 4090 has 24 GB, so it's even further off.

## 5. Rule 2: load & cost

*Speaker 2 · 1:20–1:55 · 4 reveals · ~35 s*

Rule 2: GPU load. Reading a prompt is about ten times lighter for a GPU than writing the answer, so prompt tokens count at 0.10. For Llama 70B at $0.72 per million tokens: at 25 million tokens a day the API costs $18, one 4× A100 node $38.47. ▸ They cross at 53.4 million tokens a day. ▸ At 100 million we need a second node and the API wins again: that's the step function. ▸ At 200 million, three nodes cost $115 a day against $144 for the API.

> **Tip:** The slider is live: drag it to answer 'what about X tokens a day?'.

## 6. Rule 3: energy

*Speaker 2 · 1:55–2:20 · 2 reveals · ~20 s*

Rule 3: energy. At 200 million tokens a day, three A100 nodes, twelve GPUs, burn 93.6 kWh a day. ▸ One node with two H100 NVL cards does the same work on 13.65 kWh: 85% less energy and Scope 2 CO2, and it's still cheaper than the API, $121.65 against $144.

> **Tip:** H100 throughput comes from an MLPerf benchmark (a proxy, tagged as such). Grid factors are EPA eGRID; data-centre PUE 1.25.

## 7. AI assistant

*Speaker 3 · 2:20–2:45 · 4 reveals · ~21 s*

Managers describe workloads in plain English, but LLMs are bad at arithmetic. So our rule is strict: ▸ the LLM only turns the sentence into typed JSON, ▸ and Python computes every number. ▸ On 79 hand-written test cases, our rules engine gets 86.1% right and a small local model, Qwen 2.5 3B, gets 83.5%.

> **Tip:** The LLM score includes a 2.5% fallback to the rules engine. Don't call the test sets 'blind': some were seen during development.

## 8. Quality

*Speaker 3 · 2:45–3:00 · ~10 s*

All 226 automated tests pass, across 16 test files, plus three independent code reviews. Every AI tool we used is attributed in our AI-attribution document.

## 9. Live demo

*Speaker 1 & Speaker 2 · 3:00–4:30*

Let's see it live.

> **Tip:** Terminal: `tokenwatt compare --model meta-llama/llama-3.1-70b-instruct --tokens-in 20M --tokens-out 5M --gpu "A100 SXM4" --tps 580` ($18 vs $38.47, 84 GB, 31.2 kWh). Then `tokenwatt breakeven ... --gpus 4 --prompt-ratio 0.80 --tps 580` (53,432,099). Streamlit at localhost:8501: break-even chart, 'Show the math', AI assistant tab. Backup: docs/DEMO.md and the docs/ui screenshots.

## 10. Takeaways

*Speaker 3 · 4:30–5:00 · 4 reveals · ~20 s*

Three takeaways. One: don't guess the ROI. For a 70B model, below about 53 million tokens a day the API wins; above it, renting saves money. ▸ Two: choose hardware per watt, and the CFO and the ESG team both win. ▸ Three: let the LLM read and Python compute. ▸ Thank you. Questions?

## Q&A backup · Backup: the math

*Anyone · Q&A*

Backup for questions about how a number is computed. Every formula here is in docs/SPEC.md and shown in the dashboard's 'Show the math'.

## Q&A backup · Backup: limits & next steps

*Anyone · Q&A*

Backup for 'what are the limitations?' or 'what would you do next?'.

