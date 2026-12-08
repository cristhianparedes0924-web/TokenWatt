// Everything a presenter may need to edit lives in this file:
// team names, Milestone 1 feedback, the numbers on the slides and the speaker notes.
// After editing, run `npm run build` (rebuilds dist/index.html) and `npm run notes` (rebuilds SPEAKER-NOTES.md).

// Team names, shown under the title.
export const TEAM: string[] = ["Cristhian Paredes", "Juliana Salcedo"];

// Who presents each part. Shown in the presenter view and SPEAKER-NOTES.md.
export const SPEAKERS = {
  cristhian: "Cristhian Paredes",
  juliana: "Juliana Salcedo",
} as const;

// Optional instructor Milestone 1 comments. Leave empty to hide that reveal step.
export const M1_FEEDBACK: { said: string; did: string }[] = [];

export const COURSE = "BUS216F · Python & Applications to Business Analytics II · Brandeis IBS";

// Numbers come from the README "verified outputs", docs/PRESENTATION.md and docs/eval/SUMMARY.md,
// re-checked against the CLI on 2026-11-21.
export const N = {
  models: 118,
  offers: 124,
  gpuSpecs: 21,
  benchmarks: 12,
  grids: 7,
  snapshotDate: "Nov 10, 2026",
  // Rule 1: memory
  paramsB: 70,
  needVramGB: 84,
  rtx4090GB: 48,
  h100nvlGB: 94,
  a100NodeGB: 160,
  // Rule 2, break-even case: Llama 3.1 70B, $0.72 / 1M tokens, 80% prompt, 4x A100 SXM4 node, 580 tok/s, 50% utilisation
  apiPricePerM: 0.72,
  nodeDaily: 38.4711, // $ per node-day (shown as $38.47)
  nodeLabel: "4× A100",
  wIn: 0.1,
  promptShare: 0.8,
  nodeCapacityEq: 25_056_000, // eq-tokens/day per node at 50% utilisation
  breakEven: 53_432_099,
  // Rule 3, energy at 200M tokens/day
  a100KwhDay: 93.6,
  h100KwhDay: 13.65,
  h100Co2Day: 4.75,
  h100Daily: 121.65,
  apiDailyAt200M: 144.0,
  energyCutPct: 85.4,
  pue: 1.25,
  // AI assistant evaluation
  evalCases: 79,
  rulesAcc: 86.1,
  rulesHits: "68/79",
  llmAcc: 83.5,
  llmHits: "66/79",
  fallbackPct: 2.5,
  // Quality
  tests: 226,
  testFiles: 16,
  reviews: 3,
} as const;

// Equivalent GPU load per raw token for the case's prompt mix: w_in * p + (1 - p)
export const ALPHA = N.wIn * N.promptShare + (1 - N.promptShare); // 0.28

export function costsAt(tokensPerDay: number) {
  const api = (tokensPerDay * N.apiPricePerM) / 1e6;
  const nodes = Math.max(1, Math.ceil((tokensPerDay * ALPHA) / N.nodeCapacityEq - 1e-9));
  const self = nodes * N.nodeDaily;
  const diff = api - self; // > 0 means self-hosting is cheaper
  const winner: "api" | "self" | "tie" = Math.abs(diff) < 0.01 ? "tie" : diff > 0 ? "self" : "api";
  return { api, self, nodes, diff, winner };
}

// Volume the break-even slide shows at each step.
export const BREAKEVEN_STOPS = [25e6, N.breakEven, 100e6, 200e6];
export const BREAKEVEN_MAX = 250e6;

export type SlideDef = {
  id: string;
  title: string; // short name for the presenter view
  steps: number; // number of reveal states (1 = no reveals)
  time: string; // planned time window
  speaker: string;
  say: string; // what to say; (→) marks where to press next
  tip?: string; // presenter-only hint, never shown to the audience
  appendix?: boolean; // Q&A backup, after "Takeaways"
};

const names = TEAM.join(" and ");

export const SLIDES: SlideDef[] = [
  {
    id: "title",
    title: "TokenWatt",
    steps: 1,
    time: "0:00–0:30",
    speaker: SPEAKERS.cristhian,
    say: "Good morning. I'm Cristhian Paredes, and this is Juliana Salcedo. Our project is TokenWatt. Here's the question it answers: if your company runs an AI model like Llama, should you keep paying an API for every token, or rent your own GPUs and run the model yourself? Today, most teams guess. TokenWatt replaces the guess with numbers: the cost, the hardware you need, and the carbon footprint.",
  },
  {
    id: "problem",
    title: "The real problem",
    steps: 3,
    time: "0:30–1:30",
    speaker: SPEAKERS.cristhian,
    say: "So who actually has this problem? Three people in any company that deploys an open model. The CTO or the FinOps team, who pay the inference bill every month. The engineering lead, who has to pick hardware that can hold the model. And the sustainability team, who now have to report the electricity and the Scope 2 emissions. (→) And guessing is expensive. With Llama 3.1 70B at 25 million tokens a day, picking the wrong option more than doubles the bill: $38.47 a day instead of $18. That's the 2.1 times. At 200 million tokens a day, the hardware choice alone changes electricity use by 85%. (→) So our problem fits in one question: at our daily volume, do we pay per token or rent GPUs, and what does each choice really cost in money, memory and carbon?",
    tip: "Supported by docs/SPEC.md §1, docs/DATA.md, and docs/ideation-v2/round3-agy8132b.md. All numbers come directly from the TokenWatt engine.",
  },
  {
    id: "dilemma",
    title: "The dilemma",
    steps: 3,
    time: "1:30–2:10",
    speaker: SPEAKERS.cristhian,
    say: "Here's why it's hard. There are two ways to run an open model. (→) An API is pay-as-you-go: no fixed cost, and the bill grows in a straight line with your traffic. (→) Renting GPUs is billed by the hour, for whole servers, so the cost moves in steps: every time you outgrow a server, you pay for a whole new one. Which one is cheaper depends on three physical rules: memory, GPU load and energy. TokenWatt checks all three.",
  },
  {
    id: "data",
    title: "Approach & design",
    steps: 3,
    time: "2:10–3:10",
    speaker: SPEAKERS.cristhian,
    say: "Our approach has three layers. First, real data. We pull 118 models and their prices from the OpenRouter API, and 124 GPU rental offers from Vast.ai. We add 21 GPU spec sheets, 12 published speed benchmarks and 7 EPA power grids. Everything is stored in a SQLite database, so it also runs offline. (→) Second, a pure-Python engine does the sizing, cost and carbon math. Every speed number is tagged as verified, as a proxy, or as a user assumption, so you always know how much to trust it. (→) Third, two interfaces on top of that same engine: an argparse command line and a Streamlit dashboard. That's the model-view-controller design from class: one engine, two views, the same answers.",
    tip: `Prices are a snapshot from ${N.snapshotDate}; \`tokenwatt sync\` refreshes them live, and \`tokenwatt sync --offline\` makes demos 100% reproducible.`,
  },
  {
    id: "vram",
    title: "Rule 1: memory",
    steps: 3,
    time: "3:10–3:45",
    speaker: SPEAKERS.cristhian,
    say: "Rule 1: the model has to fit. Llama 70B at 8-bit precision is 70 billion parameters at one byte each, plus 20% headroom for the cache. That's 84 GB of GPU memory. (→) So this cheap 48 GB GPU isn't a bargain, it's impossible: it's 36 GB short. TokenWatt rejects it instead of showing fake savings. (→) A server with four A100s has 160 GB, so the model fits, with 76 GB to spare.",
    tip: "If asked: the 48 GB RTX 4090 is a modified card listed on Vast.ai; a stock 4090 has 24 GB, so it is even further short.",
  },
  {
    id: "breakeven",
    title: "Rule 2: load & cost",
    steps: 4,
    time: "3:45–4:30",
    speaker: SPEAKERS.cristhian,
    say: "Rule 2: GPU load. Reading a prompt takes a GPU about a tenth of the work of writing an answer, so we weight prompt tokens at 0.1. The orange line is the API; the blue steps are rented servers. At 25 million tokens a day, the API costs $18 and one four-A100 server costs $38.47. The API wins. (→) The two lines cross at 53.4 million tokens a day. (→) But at 100 million we need a second server, and the API wins again. That's the step function. (→) At 200 million, three servers cost $115 a day against $144 for the API: about $860 a month saved. The green parts of the axis are where renting is cheaper.",
    tip: "The slider is live: drag it during Q&A to answer 'what about X tokens a day?'.",
  },
  {
    id: "esg",
    title: "Rule 3: energy",
    steps: 2,
    time: "4:30–5:00",
    speaker: SPEAKERS.cristhian,
    say: "Rule 3: energy. At that same 200 million tokens a day, three A100 servers, twelve GPUs, use 93.6 kilowatt-hours a day. (→) One server with two H100 cards does the same work on 13.65: 85% less electricity and carbon, and it's still cheaper than the API, $121.65 against $144. The cheapest choice and the greenest choice can be the same one. Juliana will now show you the AI assistant and the product, live.",
    tip: "H100 throughput comes from an MLPerf v4.0 benchmark (labelled as a proxy). Grid factors are EPA eGRID2022; PUE 1.25.",
  },
  {
    id: "ai",
    title: "AI assistant",
    steps: 4,
    time: "5:00–5:40",
    speaker: SPEAKERS.juliana,
    say: "Thanks, Cristhian. Managers don't think in tokens and GPUs. They write sentences like this one, so we built an AI sizing assistant that reads them. But language models are bad at arithmetic, so we set a strict rule. (→) The AI only reads the sentence and turns it into structured JSON: the model and the two daily volumes. Nothing else. (→) Then Python does every calculation. Here: $18 a day on the API. (→) We tested this on 79 hand-written cases. Our rules-based parser gets 86.1% right, and a small local model, Qwen 2.5 with 3 billion parameters, gets 83.5%.",
    tip: "Only workloads.json (20 cases) was used for tuning; 59 cases across 5 suites stayed held out/blind. Local LLM score includes 2.5% (2/79) logged fallback to rules.",
  },
  {
    id: "quality",
    title: "Quality",
    steps: M1_FEEDBACK.length ? 2 : 1,
    time: "5:40–6:00",
    speaker: SPEAKERS.juliana,
    say: "To trust the numbers, we test them. All 226 automated tests pass, across 16 test files: the memory math, the break-even, the carbon, the AI parsing and the dashboard. The code went through three independent reviews, and every AI tool we used is credited in our documentation.",
  },
  {
    id: "demo",
    title: "Live demo",
    steps: 1,
    time: "6:00–8:30",
    speaker: SPEAKERS.juliana,
    say: "Now let's see it live. Terminal: sync --offline (118 models, 124 offers), compare at 25M tokens a day ($18 vs $38.47, 84 GB, 31.2 kWh), breakeven (53,432,099). Dashboard: chart and 'Show the math'. AI assistant tab (12.96M / 2.59M, utilization assumed 50%). Full narration in docs/SCRIPT.md.",
    tip: "2:30 run sheet in docs/DEMO.md. 1) `tokenwatt sync --offline` (118 models, 124 offers). 2) `tokenwatt compare --model meta-llama/llama-3.1-70b-instruct --tokens-in 20M --tokens-out 5M --gpu \"A100 SXM4\" --tps 580` ($18 vs $38.47, 84 GB, 31.20 kWh). 3) `tokenwatt breakeven ... --gpus 4 --prompt-ratio 0.80 --tps 580` (53,432,099). 4) Streamlit at localhost:8501: step chart, 'Show the math', AI assistant tab. Fallback: offline sync + rules provider + docs/ui screenshots.",
  },
  {
    id: "challenges",
    title: "Challenges & what we learned",
    steps: 4,
    time: "8:30–9:15",
    speaker: SPEAKERS.juliana,
    say: "Here's what was hard, and what we learned. One: our first version showed savings on GPUs that couldn't even hold the model. Lesson: check that it fits before you price it. (→) Two: real API data is messy, with bad prices and expired offers, and at first we counted prompt and answer tokens as the same work. Lesson: clean the data, weight the load, and label where every number comes from. (→) Three: on new test sentences written by a reviewer, our first parser got zero out of ten. Lesson: the AI only extracts, Python computes, and you test on data you didn't tune on. (→) Four: the command line and the dashboard started giving different answers. Lesson: one shared engine, protected by tests.",
    tip: "Traceable sources: (1) docs/REVIEW-1.md #3, docs/BUILD-NOTES.md; (2) docs/SPEC.md, docs/REVIEW-1.md #1/#4/#5, docs/REVIEW-2.md #8; (3) docs/REVIEW-2.md #3/#4, docs/REVIEW-3.md #1, docs/eval/SUMMARY.md; (4) docs/REVIEW-1.md #1/#9, docs/REVIEW-2.md #5/#8, docs/TEST-REPORT.md.",
  },
  {
    id: "next",
    title: "Limits & future improvements",
    steps: 2,
    time: "9:15–9:40",
    speaker: SPEAKERS.juliana,
    say: "We also want to be clear about the limits. Prices are a November snapshot unless you refresh them, some speed numbers are benchmark proxies, and our AI test cases are hand-written. (→) Next, we would rank offers by total daily cost, keep only GPUs you can rent right now, measure real speeds on rented GPUs, and build a fresh test set for the assistant.",
    tip: "Covers the 'future improvements' grading criterion directly.",
  },
  {
    id: "takeaways",
    title: "Takeaways",
    steps: 4,
    time: "9:40–10:00",
    speaker: SPEAKERS.juliana,
    say: "Three takeaways. One: don't guess, measure the break-even. For a 70B model, it's about 53 million tokens a day. (→) Two: choose hardware per watt; the CFO and the ESG team both win. (→) Three: let the AI read, and let Python compute. (→) Thank you. We're happy to take your questions.",
  },
  {
    id: "math",
    title: "Backup: the math",
    steps: 1,
    time: "Q&A",
    speaker: "Anyone",
    say: "Backup for Q&A on how any figure is computed. Every formula here is documented in docs/SPEC.md and exposed inside the dashboard's 'Show the math' expander.",
    appendix: true,
  },
];

export const MAIN_SLIDES = SLIDES.filter((s) => !s.appendix).length;
export const TOTAL_STEPS = SLIDES.filter((s) => !s.appendix).reduce((a, s) => a + s.steps, 0);

/** Things the presenter still has to fill in (shown only in the presenter view). */
export const MISSING: string[] = [
  ...(TEAM.length ? [] : ["Team names (TEAM in src/content.ts)"]),
];
