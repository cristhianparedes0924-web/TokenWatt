# TokenWatt: presentation script (10 minutes + Q&A)

BUS216F final presentation, 2026-12-09. Deck: `presentation-deck/dist/index.html` (press **F** for fullscreen, **P** for the presenter view).
**(→)** means press the right arrow once: it reveals the next part of the slide.
Pace: about 130 words a minute. Times are cumulative.

| Part | Presenter | Slides | Time |
|---|---|---|---|
| Problem, motivation, approach & design, the three rules | **Cristhian Paredes** | 1–7 | 0:00–5:00 |
| AI assistant, quality, **live demo**, challenges, future improvements, close | **Juliana Salcedo** | 8–13 | 5:00–10:00 |

---

This text matches the click-by-click Word script (`TokenWatt-Presenter-Script.docx`): **(→) CLICK n** = press → once.


---

# Part 1: Cristhian Paredes (0:00–5:00, clicks 1–19)


### Slide 1 · TokenWatt (0:00–0:30)

Good morning. I'm Cristhian Paredes, and this is Juliana Salcedo. Our project is TokenWatt. Here's the question it answers: if your company runs an AI model like Llama, should you keep paying an API for every token, or rent your own GPUs and run the model yourself? Today, most teams guess. TokenWatt replaces the guess with numbers: the cost, the hardware you need, and the carbon footprint.

**(→) CLICK 1**: NEXT SLIDE → Slide 2: the three groups appear (CTO & FinOps · Engineering Leads · ESG & Sustainability).


### Slide 2 · The real problem (0:30–1:30)

So who actually has this problem? Three people in any company that deploys an open model. The CTO or the FinOps team, who pay the inference bill every month. The engineering lead, who has to pick hardware that can hold the model. And the sustainability team, who now have to report the electricity and the Scope 2 emissions.

**(→) CLICK 2**: Two numbers appear: “2.1× cost swing” and “85.4% electricity swing”.

And guessing is expensive. With Llama 3.1 70B at 25 million tokens a day, picking the wrong option more than doubles the bill: $38.47 a day instead of $18. That's the 2.1 times. At 200 million tokens a day, the hardware choice alone changes electricity use by 85%.

**(→) CLICK 3**: Blue question bar at the bottom.

So our problem fits in one question: at our daily volume, do we pay per token or rent GPUs, and what does each choice really cost in money, memory and carbon?

**(→) CLICK 4**: NEXT SLIDE → Slide 3: API cloud vs. GPU server.


### Slide 3 · The dilemma (1:30–2:10)

Here's why it's hard. There are two ways to run an open model.

**(→) CLICK 5**: Orange bars grow smoothly under the API.

An API is pay-as-you-go: no fixed cost, and the bill grows in a straight line with your traffic.

**(→) CLICK 6**: Blue bars jump in steps under the GPUs, plus “It depends on memory, GPU load and energy”.

Renting GPUs is billed by the hour, for whole servers, so the cost moves in steps: every time you outgrow a server, you pay for a whole new one. Which one is cheaper depends on three physical rules: memory, GPU load and energy. TokenWatt checks all three.

**(→) CLICK 7**: NEXT SLIDE → Slide 4: five data sources flowing into SQLite.


### Slide 4 · Approach & design (2:10–3:10)

Our approach has three layers. First, real data. We pull 118 models and their prices from the OpenRouter API, and 124 GPU rental offers from Vast.ai. We add 21 GPU spec sheets, 12 published speed benchmarks and 7 EPA power grids. Everything is stored in a SQLite database, so it also runs offline.

**(→) CLICK 8**: The Python engine cube appears, with the VERIFIED · PROXY · USER ASSUMPTION tags.

Second, a pure-Python engine does the sizing, cost and carbon math. Every speed number is tagged as verified, as a proxy, or as a user assumption, so you always know how much to trust it.

**(→) CLICK 9**: Streamlit dashboard and command line appear, plus “Model → Engine → Views · MVC”.

Third, two interfaces on top of that same engine: an argparse command line and a Streamlit dashboard. That's the model-view-controller design from class: one engine, two views, the same answers.

**(→) CLICK 10**: NEXT SLIDE → Slide 5: the purple 84 GB block above three GPUs.


### Slide 5 · Rule 1: memory (3:10–3:45)

Rule 1: the model has to fit. Llama 70B at 8-bit precision is 70 billion parameters at one byte each, plus 20% headroom for the cache. That's 84 GB of GPU memory.

**(→) CLICK 11**: The block drops onto the 48 GB GPU, turns red: “−36 GB”, “Cheap GPU, impossible job”.

So this cheap 48 GB GPU isn't a bargain, it's impossible: it's 36 GB short. TokenWatt rejects it instead of showing fake savings.

**(→) CLICK 12**: The block moves into the 160 GB node and turns green: “+76 GB”, “Fits, with room to spare”.

A server with four A100s has 160 GB, so the model fits, with 76 GB to spare.

**(→) CLICK 13**: NEXT SLIDE → Slide 6: the cost chart at 25M tokens a day.


### Slide 6 · Rule 2: load & cost (3:45–4:30)

Rule 2: GPU load. Reading a prompt takes a GPU about a tenth of the work of writing an answer, so we weight prompt tokens at 0.1. The orange line is the API; the blue steps are rented servers. At 25 million tokens a day, the API costs $18 and one four-A100 server costs $38.47. The API wins.

**(→) CLICK 14**: Green dot where the lines cross: 53.4M, “Break-even”.

The two lines cross at 53.4 million tokens a day.

**(→) CLICK 15**: 100M: a 2nd node; API $72.00 vs. Rent $76.94.

But at 100 million we need a second server, and the API wins again. That's the step function.

**(→) CLICK 16**: 200M: API $144.00 vs. Rent $115.41; green zones on the axis.

At 200 million, three servers cost $115 a day against $144 for the API: about $860 a month saved. The green parts of the axis are where renting is cheaper.

**(→) CLICK 17**: NEXT SLIDE → Slide 7: twelve A100 GPUs and a CO2 cloud.


*Tip: Don't touch the slider under the chart during the talk (keep it for Q&A: “what about X tokens a day?”).*


### Slide 7 · Rule 3: energy (4:30–5:00)

Rule 3: energy. At that same 200 million tokens a day, three A100 servers, twelve GPUs, use 93.6 kilowatt-hours a day.

**(→) CLICK 18**: Two H100 NVL cards, “−85.4% energy & CO2”, “$121.65 vs. API $144”.

One server with two H100 cards does the same work on 13.65: 85% less electricity and carbon, and it's still cheaper than the API, $121.65 against $144. The cheapest choice and the greenest choice can be the same one. Juliana will now show you the AI assistant and the product, live.

**(→) CLICK 19**: NEXT SLIDE → Slide 8 (Cristhian clicks, then hands over to Juliana).


---

# Part 2: Juliana Salcedo (5:00–10:00, clicks 20–34)


### Slide 8 · AI assistant (5:00–5:40)

Thanks, Cristhian. Managers don't think in tokens and GPUs. They write sentences like this one, so we built an AI sizing assistant that reads them. But language models are bad at arithmetic, so we set a strict rule.

**(→) CLICK 20**: A typed JSON card appears: “typed JSON only”.

The AI only reads the sentence and turns it into structured JSON: the model and the two daily volumes. Nothing else.

**(→) CLICK 21**: The Python block appears with “$18.00 / day”.

Then Python does every calculation. Here: $18 a day on the API.

**(→) CLICK 22**: Three numbers: 79 test cases · 86.1% rules engine · 83.5% local LLM.

We tested this on 79 hand-written cases. Our rules-based parser gets 86.1% right, and a small local model, Qwen 2.5 with 3 billion parameters, gets 83.5%.

**(→) CLICK 23**: NEXT SLIDE → Slide 9: 226/226.


### Slide 9 · Quality (5:40–6:00)

To trust the numbers, we test them. All 226 automated tests pass, across 16 test files: the memory math, the break-even, the carbon, the AI parsing and the dashboard. The code went through three independent reviews, and every AI tool we used is credited in our documentation.

**(→) CLICK 24**: NEXT SLIDE → Slide 10: “LIVE Demo”.


### Slide 10 · Live demo (6:00–8:30)

Now let's see it live.

*Do: Press Cmd+Tab to switch to the Terminal. Don't click on the slide with the mouse: a click there advances the deck.*

`.venv/bin/tokenwatt sync --offline`

First I load the data. This one command fills the SQLite database: 118 models and 124 GPU offers. It works offline, so we don't depend on the Wi-Fi.

`.venv/bin/tokenwatt compare --model meta-llama/llama-3.1-70b-instruct --tokens-in 20M --tokens-out 5M --gpu "A100 SXM4" --tps 580`

Now Cristhian's example: Llama 70B, 20 million prompt tokens and 5 million answer tokens a day, on four A100s. Here's the verdict: the API costs $18 a day, self-hosting $38.47, so at this volume the API is cheaper. Below, the sizing: we need 84 GB and the server has 160. And the footprint: 31.2 kilowatt-hours and about 11 kilograms of CO2 a day.

`.venv/bin/tokenwatt breakeven --model meta-llama/llama-3.1-70b-instruct --gpu "A100 SXM4" --gpus 4 --prompt-ratio 0.80 --tps 580`

Next, the break-even. Parity is at 53,432,099 tokens a day, and this table shows the step: self-hosting wins at 75 million, loses at 100 million when we need a second server, and wins again at 200 million.

*Do: Press Cmd+Tab back to Brave (you land on the deck tab), then Ctrl+Tab to the dashboard tab (http://localhost:8501).*

Same engine, now in the dashboard. In the sidebar I choose the model, the volume and the GPU. This chart is the whole story: the blue line is the API, the red steps are the rented servers, and the green diamond is the break-even. And if anyone wonders where a number comes from, “Show the math” lists every formula.

`20 requests per minute over a 12h shift, 900 prompt tokens and 180 completion tokens per request on Llama 3.1 70B INT8`

Last, the AI assistant. I type a sentence in plain English: 20 requests a minute over a 12-hour shift, 900 prompt tokens and 180 answer tokens each, on Llama 3.1 70B. It extracts about 13 million prompt tokens and 2.6 million answer tokens a day. And notice: we never said the utilization, so it tells us it assumed 50% instead of hiding it. One click sends these numbers to the calculator, and Python does the rest.

*Do: Press Ctrl+Shift+Tab to go back to the deck tab. If it left fullscreen, press F. Don't click on the slide.*

**(→) CLICK 25**: NEXT SLIDE → Slide 11: challenge card 01.


*Tip: If anything fails: say “Here's the same screen from our tests” and show docs/ui/dashboard-1440.png and docs/ui/assistant-1440.png.*


### Slide 11 · Challenges & what we learned (8:30–9:15)

Here's what was hard, and what we learned. One: our first version showed savings on GPUs that couldn't even hold the model. Lesson: check that it fits before you price it.

**(→) CLICK 26**: Card 02 · “Load mix & messy API data”.

Two: real API data is messy, with bad prices and expired offers, and at first we counted prompt and answer tokens as the same work. Lesson: clean the data, weight the load, and label where every number comes from.

**(→) CLICK 27**: Card 03 · “LLMs hallucinate math & prose”.

Three: on new test sentences written by a reviewer, our first parser got zero out of ten. Lesson: the AI only extracts, Python computes, and you test on data you didn't tune on.

**(→) CLICK 28**: Card 04 · “CLI and dashboard drift”.

Four: the command line and the dashboard started giving different answers. Lesson: one shared engine, protected by tests.

**(→) CLICK 29**: NEXT SLIDE → Slide 12: “Known limits”.


### Slide 12 · Limits & future improvements (9:15–9:40)

We also want to be clear about the limits. Prices are a November snapshot unless you refresh them, some speed numbers are benchmark proxies, and our AI test cases are hand-written.

**(→) CLICK 30**: “Future improvements” box.

Next, we would rank offers by total daily cost, keep only GPUs you can rent right now, measure real speeds on rented GPUs, and build a fresh test set for the assistant.

**(→) CLICK 31**: NEXT SLIDE → Slide 13: takeaway 1 (“Measure the break-even”).


### Slide 13 · Takeaways (9:40–10:00)

Three takeaways. One: don't guess, measure the break-even. For a 70B model, it's about 53 million tokens a day.

**(→) CLICK 32**: Takeaway 2 · “Optimize per watt”.

Two: choose hardware per watt; the CFO and the ESG team both win.

**(→) CLICK 33**: Takeaway 3 · “LLM reads, Python computes”.

Three: let the AI read, and let Python compute.

**(→) CLICK 34**: “Thank you · Questions?”: the last click of the talk.

Thank you. We're happy to take your questions.

*Do: STOP CLICKING. One more click opens the backup slide “The math”. Use it only if someone asks how a number is calculated; press ← to come back.*


---

# Q&A cheat sheet (either of us)

| If they ask… | Answer |
|---|---|
| Where do the prices come from? | OpenRouter's public model API and Vast.ai's public offer API, saved on Nov 10, 2026. `tokenwatt sync` refreshes them live; the demo uses the saved snapshot so it is reproducible. |
| Why weight prompt tokens at 0.1? | Reading a prompt runs in parallel and is much cheaper for the GPU than generating each answer token. 0.1 is our documented assumption (`docs/SPEC.md`) and you can change it. |
| A 48 GB RTX 4090? | It's a modified card listed on Vast.ai. A normal 4090 has 24 GB, so it's even further from the 84 GB needed. |
| Does the rental price include electricity? | Yes. Vast.ai prices include power, so we don't add electricity to the cost. Energy and CO2 are reported for sustainability only. |
| How do you get CO2? | kWh = GPUs × power per GPU × load factor × 24 h × data-center overhead (PUE 1.25); then kWh × the EPA eGRID grid factor = kg CO2e (Scope 2). Example: 4 × 0.4 kW × 0.65 × 24 × 1.25 = 31.2 kWh a day. |
| Why 50% utilization? | It's a conservative default; real servers are rarely full. It's a setting, and the assistant says when it assumed it. |
| Why not just ask ChatGPT for the answer? | LLMs make arithmetic mistakes. Ours only extracts the numbers into JSON; Python computes, and the tests check it. |
| How did you use AI to build it? | AI coding agents helped write and review the code; every tool, model and prompt is listed in `docs/AI-ATTRIBUTION.md`, with the full conversations in `docs/AI-TRANSCRIPT-APPENDIX.md`. |
| Show me the math. | After “Thank you”, press → once for the backup slide with every formula (← to come back), or open “Show the math” in the dashboard. |
| What if we want X tokens a day? | Press 6 to jump to Rule 2 and drag the slider, or run `tokenwatt breakeven`. |
