# TokenWatt: speaker notes

Generated from `src/content.ts` by `npm run notes`. Press **→** wherever you see ▸.

Spoken script ≈ 415 s at 150 words/min, plus the 2:30 live demo ≈ 9:25 of 10:00.

## Before you start

1. Open `dist/index.html` in Chrome or Edge, press **F** for fullscreen on the projector and **P** for the presenter view on your laptop.
2. For the demo: `cd` into the project, run `.venv/bin/tokenwatt sync --offline`, start Streamlit (`make app`) and keep a terminal ready.
3. Backup if anything fails: `docs/DEMO.md` and the screenshots in `docs/ui/`.

## 1. TokenWatt

*Cristhian Paredes · 0:00–0:30 · ~27 s*

Good morning. I'm Cristhian Paredes, and this is Juliana Salcedo. Our project is TokenWatt. Here's the question it answers: if your company runs an AI model like Llama, should you keep paying an API for every token, or rent your own GPUs and run the model yourself? Today, most teams guess. TokenWatt replaces the guess with numbers: the cost, the hardware you need, and the carbon footprint.

## 2. The real problem

*Cristhian Paredes · 0:30–1:30 · 3 reveals · ~55 s*

So who actually has this problem? Three people in any company that deploys an open model. The CTO or the FinOps team, who pay the inference bill every month. The engineering lead, who has to pick hardware that can hold the model. And the sustainability team, who now have to report the electricity and the Scope 2 emissions. ▸ And guessing is expensive. With Llama 3.1 70B at 25 million tokens a day, picking the wrong option more than doubles the bill: $38.47 a day instead of $18. That's the 2.1 times. At 200 million tokens a day, the hardware choice alone changes electricity use by 85%. ▸ So our problem fits in one question: at our daily volume, do we pay per token or rent GPUs, and what does each choice really cost in money, memory and carbon?

> **Tip:** Supported by docs/SPEC.md §1, docs/DATA.md, and docs/ideation-v2/round3-agy8132b.md. All numbers come directly from the TokenWatt engine.

## 3. The dilemma

*Cristhian Paredes · 1:30–2:10 · 3 reveals · ~31 s*

Here's why it's hard. There are two ways to run an open model. ▸ An API is pay-as-you-go: no fixed cost, and the bill grows in a straight line with your traffic. ▸ Renting GPUs is billed by the hour, for whole servers, so the cost moves in steps: every time you outgrow a server, you pay for a whole new one. Which one is cheaper depends on three physical rules: memory, GPU load and energy. TokenWatt checks all three.

## 4. Approach & design

*Cristhian Paredes · 2:10–3:10 · 3 reveals · ~47 s*

Our approach has three layers. First, real data. We pull 118 models and their prices from the OpenRouter API, and 124 GPU rental offers from Vast.ai. We add 21 GPU spec sheets, 12 published speed benchmarks and 7 EPA power grids. Everything is stored in a SQLite database, so it also runs offline. ▸ Second, a pure-Python engine does the sizing, cost and carbon math. Every speed number is tagged as verified, as a proxy, or as a user assumption, so you always know how much to trust it. ▸ Third, two interfaces on top of that same engine: an argparse command line and a Streamlit dashboard. That's the model-view-controller design from class: one engine, two views, the same answers.

> **Tip:** Prices are a snapshot from Nov 10, 2026; `tokenwatt sync` refreshes them live, and `tokenwatt sync --offline` makes demos 100% reproducible.

## 5. Rule 1: memory

*Cristhian Paredes · 3:10–3:45 · 3 reveals · ~29 s*

Rule 1: the model has to fit. Llama 70B at 8-bit precision is 70 billion parameters at one byte each, plus 20% headroom for the cache. That's 84 GB of GPU memory. ▸ So this cheap 48 GB GPU isn't a bargain, it's impossible: it's 36 GB short. TokenWatt rejects it instead of showing fake savings. ▸ A server with four A100s has 160 GB, so the model fits, with 76 GB to spare.

> **Tip:** If asked: the 48 GB RTX 4090 is a modified card listed on Vast.ai; a stock 4090 has 24 GB, so it is even further short.

## 6. Rule 2: load & cost

*Cristhian Paredes · 3:45–4:30 · 4 reveals · ~46 s*

Rule 2: GPU load. Reading a prompt takes a GPU about a tenth of the work of writing an answer, so we weight prompt tokens at 0.1. The orange line is the API; the blue steps are rented servers. At 25 million tokens a day, the API costs $18 and one four-A100 server costs $38.47. The API wins. ▸ The two lines cross at 53.4 million tokens a day. ▸ But at 100 million we need a second server, and the API wins again. That's the step function. ▸ At 200 million, three servers cost $115 a day against $144 for the API: about $860 a month saved. The green parts of the axis are where renting is cheaper.

> **Tip:** The slider is live: drag it during Q&A to answer 'what about X tokens a day?'.

## 7. Rule 3: energy

*Cristhian Paredes · 4:30–5:00 · 2 reveals · ~29 s*

Rule 3: energy. At that same 200 million tokens a day, three A100 servers, twelve GPUs, use 93.6 kilowatt-hours a day. ▸ One server with two H100 cards does the same work on 13.65: 85% less electricity and carbon, and it's still cheaper than the API, $121.65 against $144. The cheapest choice and the greenest choice can be the same one. Juliana will now show you the AI assistant and the product, live.

> **Tip:** H100 throughput comes from an MLPerf v4.0 benchmark (labelled as a proxy). Grid factors are EPA eGRID2022; PUE 1.25.

## 8. AI assistant

*Juliana Salcedo · 5:00–5:40 · 4 reveals · ~39 s*

Thanks, Cristhian. Managers don't think in tokens and GPUs. They write sentences like this one, so we built an AI sizing assistant that reads them. But language models are bad at arithmetic, so we set a strict rule. ▸ The AI only reads the sentence and turns it into structured JSON: the model and the two daily volumes. Nothing else. ▸ Then Python does every calculation. Here: $18 a day on the API. ▸ We tested this on 79 hand-written cases. Our rules-based parser gets 86.1% right, and a small local model, Qwen 2.5 with 3 billion parameters, gets 83.5%.

> **Tip:** Only workloads.json (20 cases) was used for tuning; 59 cases across 5 suites stayed held out/blind. Local LLM score includes 2.5% (2/79) logged fallback to rules.

## 9. Quality

*Juliana Salcedo · 5:40–6:00 · ~19 s*

To trust the numbers, we test them. All 226 automated tests pass, across 16 test files: the memory math, the break-even, the carbon, the AI parsing and the dashboard. The code went through three independent reviews, and every AI tool we used is credited in our documentation.

## 10. Live demo

*Juliana Salcedo · 6:00–8:30*

Now let's see it live. Terminal: sync --offline (118 models, 124 offers), compare at 25M tokens a day ($18 vs $38.47, 84 GB, 31.2 kWh), breakeven (53,432,099). Dashboard: chart and 'Show the math'. AI assistant tab (12.96M / 2.59M, utilization assumed 50%). Full narration in docs/SCRIPT.md.

> **Tip:** 2:30 run sheet in docs/DEMO.md. 1) `tokenwatt sync --offline` (118 models, 124 offers). 2) `tokenwatt compare --model meta-llama/llama-3.1-70b-instruct --tokens-in 20M --tokens-out 5M --gpu "A100 SXM4" --tps 580` ($18 vs $38.47, 84 GB, 31.20 kWh). 3) `tokenwatt breakeven ... --gpus 4 --prompt-ratio 0.80 --tps 580` (53,432,099). 4) Streamlit at localhost:8501: step chart, 'Show the math', AI assistant tab. Fallback: offline sync + rules provider + docs/ui screenshots.

## 11. Challenges & what we learned

*Juliana Salcedo · 8:30–9:15 · 4 reveals · ~48 s*

Here's what was hard, and what we learned. One: our first version showed savings on GPUs that couldn't even hold the model. Lesson: check that it fits before you price it. ▸ Two: real API data is messy, with bad prices and expired offers, and at first we counted prompt and answer tokens as the same work. Lesson: clean the data, weight the load, and label where every number comes from. ▸ Three: on new test sentences written by a reviewer, our first parser got zero out of ten. Lesson: the AI only extracts, Python computes, and you test on data you didn't tune on. ▸ Four: the command line and the dashboard started giving different answers. Lesson: one shared engine, protected by tests.

> **Tip:** Traceable sources: (1) docs/REVIEW-1.md #3, docs/BUILD-NOTES.md; (2) docs/SPEC.md, docs/REVIEW-1.md #1/#4/#5, docs/REVIEW-2.md #8; (3) docs/REVIEW-2.md #3/#4, docs/REVIEW-3.md #1, docs/eval/SUMMARY.md; (4) docs/REVIEW-1.md #1/#9, docs/REVIEW-2.md #5/#8, docs/TEST-REPORT.md.

## 12. Limits & future improvements

*Juliana Salcedo · 9:15–9:40 · 2 reveals · ~25 s*

We also want to be clear about the limits. Prices are a November snapshot unless you refresh them, some speed numbers are benchmark proxies, and our AI test cases are hand-written. ▸ Next, we would rank offers by total daily cost, keep only GPUs you can rent right now, measure real speeds on rented GPUs, and build a fresh test set for the assistant.

> **Tip:** Covers the 'future improvements' grading criterion directly.

## 13. Takeaways

*Juliana Salcedo · 9:40–10:00 · 4 reveals · ~20 s*

Three takeaways. One: don't guess, measure the break-even. For a 70B model, it's about 53 million tokens a day. ▸ Two: choose hardware per watt; the CFO and the ESG team both win. ▸ Three: let the AI read, and let Python compute. ▸ Thank you. We're happy to take your questions.

## Q&A backup · Backup: the math

*Anyone · Q&A*

Backup for Q&A on how any figure is computed. Every formula here is documented in docs/SPEC.md and exposed inside the dashboard's 'Show the math' expander.

