# TokenWatt: presentation script (10 minutes + Q&A)

BUS216F final presentation, 2026-12-09. Deck: `presentation-deck/dist/index.html` (press **F** for fullscreen, **P** for the presenter view).
**(→)** means press the right arrow once: it reveals the next part of the slide.
Pace: about 130 words a minute. Times are cumulative.

| Part | Presenter | Slides | Time |
|---|---|---|---|
| Problem, motivation, approach & design, the three rules | **Cristhian Paredes** | 1–7 | 0:00–5:00 |
| AI assistant, quality, **live demo**, challenges, future improvements, close | **Juliana Salcedo** | 8–13 | 5:00–10:00 |

---

# Part 1: Cristhian Paredes (0:00–5:00)

### Slide 1 · TokenWatt (0:00–0:30)
Good morning. I'm Cristhian Paredes, and this is Juliana Salcedo. Our project is TokenWatt.
Here's the question it answers: if your company runs an AI model like Llama, should you keep paying an API for every token, or rent your own GPUs and run the model yourself?
Today, most teams guess. TokenWatt replaces the guess with numbers: the cost, the hardware you need, and the carbon footprint.

### Slide 2 · The real problem (0:30–1:30)
So who actually has this problem? Three people in any company that deploys an open model. The CTO or the FinOps team, who pay the inference bill every month. The engineering lead, who has to pick hardware that can hold the model. And the sustainability team, who now have to report the electricity and the Scope 2 emissions.
**(→)** And guessing is expensive. With Llama 3.1 70B at 25 million tokens a day, picking the wrong option more than doubles the bill: $38.47 a day instead of $18. At 200 million tokens a day, the hardware choice alone changes electricity use by 85%.
**(→)** So our problem fits in one question: at our daily volume, do we pay per token or rent GPUs, and what does each choice really cost in money, memory and carbon?

### Slide 3 · The dilemma (1:30–2:10)
Here's why it's hard. There are two ways to run an open model.
**(→)** An API is pay-as-you-go: no fixed cost, and the bill grows in a straight line with your traffic.
**(→)** Renting GPUs is billed by the hour, for whole servers, so the cost moves in steps: every time you outgrow a server, you pay for a whole new one.
Which one is cheaper depends on three physical rules: memory, GPU load and energy. TokenWatt checks all three.

### Slide 4 · Approach & design (2:10–3:10)
Our approach has three layers.
First, real data. We pull 118 models and their prices from the OpenRouter API, and 124 GPU rental offers from Vast.ai. We add 21 GPU spec sheets, 12 published speed benchmarks and 7 EPA power grids. Everything is stored in a SQLite database, so it also runs offline.
**(→)** Second, a pure-Python engine does the sizing, cost and carbon math. Every speed number is tagged as verified, as a proxy, or as a user assumption, so you always know how much to trust it.
**(→)** Third, two interfaces on top of that same engine: an argparse command line and a Streamlit dashboard. That's the model-view-controller design from class: one engine, two views, the same answers.

### Slide 5 · Rule 1: memory (3:10–3:45)
Rule 1: the model has to fit. Llama 70B at 8-bit precision is 70 billion parameters at one byte each, plus 20% headroom for the cache. That's 84 GB of GPU memory.
**(→)** So this cheap 48 GB GPU isn't a bargain, it's impossible: it's 36 GB short. TokenWatt rejects it instead of showing fake savings.
**(→)** A server with four A100s has 160 GB, so the model fits.

### Slide 6 · Rule 2: load & cost (3:45–4:30)
Rule 2: GPU load. Reading a prompt takes a GPU about a tenth of the work of writing an answer, so we weight prompt tokens at 0.1.
At 25 million tokens a day, the API costs $18 and one four-A100 server costs $38.47. The API wins.
**(→)** The two lines cross at 53.4 million tokens a day.
**(→)** But at 100 million we need a second server, and the API wins again. That's the step function.
**(→)** At 200 million, three servers cost $115 a day against $144 for the API: about $860 a month saved.

### Slide 7 · Rule 3: energy (4:30–5:00)
Rule 3: energy. At that same 200 million tokens a day, three A100 servers, twelve GPUs, use 93.6 kilowatt-hours a day.
**(→)** One server with two H100 cards does the same work on 13.65: 85% less electricity and carbon, and it's still cheaper than the API, $121.65 against $144. The cheapest choice and the greenest choice can be the same one.
Juliana will now show you the AI assistant and the product, live.

---

# Part 2: Juliana Salcedo (5:00–10:00)

### Slide 8 · AI assistant (5:00–5:40)
Thanks, Cristhian. Managers don't think in tokens. They say things like "20 requests a minute over a 12-hour shift." So we built an AI sizing assistant. But language models are bad at arithmetic, so we set a strict rule.
**(→)** The AI only reads the sentence and turns it into structured JSON.
**(→)** Python does every calculation.
**(→)** We tested it on 79 hand-written cases. Our rules-based parser gets 86.1% right, and a small local model, Qwen 2.5 with 3 billion parameters, gets 83.5%.

### Slide 9 · Quality (5:40–6:00)
To trust the numbers, we test them. All 226 automated tests pass, across 16 test files: the memory math, the break-even, the carbon, the AI parsing and the dashboard. The code went through three independent reviews, and every AI tool we used is credited in our documentation.

### Slide 10 · Live demo (6:00–8:30)
Now let's see it live. *(Switch to the terminal. Commands are in `docs/DEMO.md`.)*

1. **Load the data** (`tokenwatt sync --offline`): First I load the data. This one command fills the SQLite database: 118 models and 124 GPU offers. It works offline, so we don't depend on the Wi-Fi.
2. **Compare** (`tokenwatt compare … --tokens-in 20M --tokens-out 5M --gpu "A100 SXM4" --tps 580`): Now Cristhian's example: Llama 70B, 20 million prompt tokens and 5 million answer tokens a day, on four A100s. Here's the verdict: the API costs $18 a day, self-hosting $38.47, so at this volume the API is cheaper. Below, the sizing: we need 84 GB and the server has 160. And the footprint: 31.2 kilowatt-hours and about 11 kilograms of CO2 a day.
3. **Break-even** (`tokenwatt breakeven … --gpus 4 --prompt-ratio 0.80 --tps 580`): Next, the break-even. Parity is at 53,432,099 tokens a day, and this table shows the step: self-hosting wins at 75 million, loses at 100 million when we need a second server, and wins again at 200 million.
4. **Dashboard** (browser, `localhost:8501`): Same engine, now in the dashboard. In the sidebar I choose the model, the volume and the GPU. This chart is the whole story: the blue line is the API, the red steps are the rented servers, and the green diamond is the break-even. And if anyone wonders where a number comes from, "Show the math" lists every formula.
5. **AI assistant** (tab "Sizing assistant (AI)", provider **Rules**): Last, the AI assistant. I type a sentence in plain English: *20 requests per minute over a 12h shift, 900 prompt tokens and 180 completion tokens per request on Llama 3.1 70B INT8.* It extracts about 13 million prompt tokens and 2.6 million answer tokens a day. And notice: we never said the utilization, so it tells us it assumed 50% instead of hiding it. One click sends these numbers to the calculator, and Python does the rest.

*(Back to the slides: press the right arrow.)*
**If anything fails:** say "Here's the same screen from our tests" and show `docs/ui/dashboard-1440.png` and `docs/ui/assistant-1440.png`.

### Slide 11 · Challenges & what we learned (8:30–9:15)
Here's what was hard, and what we learned.
One: our first version showed savings on GPUs that couldn't even hold the model. Lesson: check that it fits before you price it.
**(→)** Two: real API data is messy, with bad prices and expired offers, and at first we counted prompt and answer tokens as the same work. Lesson: clean the data, weight the load, and label where every number comes from.
**(→)** Three: on new test sentences written by a reviewer, our first parser got zero out of ten. Lesson: the AI only extracts, Python computes, and you test on data you didn't tune on.
**(→)** Four: the command line and the dashboard started giving different answers. Lesson: one shared engine, protected by tests.

### Slide 12 · Limits & future improvements (9:15–9:40)
We also want to be clear about the limits. Prices are a November snapshot unless you refresh them, some speed numbers are benchmark proxies, and our AI test cases are hand-written.
**(→)** Next, we would rank offers by total daily cost, keep only GPUs you can rent right now, measure real speeds on rented GPUs, and build a fresh test set for the assistant.

### Slide 13 · Takeaways (9:40–10:00)
Three takeaways. One: don't guess, measure the break-even. For a 70B model, it's about 53 million tokens a day.
**(→)** Two: choose hardware per watt; the CFO and the ESG team both win.
**(→)** Three: let the AI read, and let Python compute.
**(→)** Thank you. We're happy to take your questions.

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
| Show me the math. | Press **End** (or **M**) to jump to the backup slide with every formula, or open "Show the math" in the dashboard. |
| What if we want X tokens a day? | Go to slide 6 (Rule 2) and drag the slider, or run `tokenwatt breakeven`. |
