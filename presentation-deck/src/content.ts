// Everything a presenter may need to edit lives in this file:
// team names, Milestone 1 feedback, the numbers on the slides and the speaker notes.
// After editing, run `npm run build` (rebuilds dist/index.html) and `npm run notes` (rebuilds SPEAKER-NOTES.md).

// Team names, shown under the title. Leave empty to hide the line.
// Example: ["Ana Pérez", "Ben Li", "Chris Paredes"]
export const TEAM: string[] = [];

// Who presents each part. Shown in the presenter view and SPEAKER-NOTES.md.
export const SPEAKERS = { s1: "Speaker 1", s2: "Speaker 2", s3: "Speaker 3" };

// The instructor's Milestone 1 comments and what you changed. Shown on the "Engineering quality" slide
// as an extra reveal step. Leave empty to hide that step. Keep each line short.
// Example: { said: "Show where prices come from", did: "Every number is tagged verified / proxy / assumption" }
export const M1_FEEDBACK: { said: string; did: string }[] = [];

export const COURSE = "BUS216F · Python & Applications to Business Analytics II";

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
  appendix?: boolean; // Q&A backup, after "Thank you"
};

const names = TEAM.length ? TEAM.join(", ") : "[your names]";

export const SLIDES: SlideDef[] = [
  {
    id: "title",
    title: "TokenWatt",
    steps: 1,
    time: "0:00–0:15",
    speaker: SPEAKERS.s1,
    say: `Hi, we're ${names}. Every company deploying AI faces one question: keep paying an API per token, or rent GPUs and run the model yourself? Most teams guess. TokenWatt measures it, including electricity and carbon.`,
  },
  {
    id: "dilemma",
    title: "The dilemma",
    steps: 3,
    time: "0:15–0:35",
    speaker: SPEAKERS.s1,
    say: "There are two ways to run an open model like Llama. (→) An API is pay-as-you-go: the cost grows in a straight line. (→) Renting GPUs is paid by the hour, in whole servers: the cost jumps in steps. Which one is cheaper depends on three things: memory, GPU load and energy.",
  },
  {
    id: "data",
    title: "How it works",
    steps: 3,
    time: "0:35–1:00",
    speaker: SPEAKERS.s1,
    say: "Here's how we built it. Real data: 118 OpenRouter models, 124 Vast.ai GPU offers, 21 GPU specs, 12 published benchmarks and 7 EPA power grids, all stored in SQLite, live or offline. (→) A pure-Python engine does the sizing, cost and carbon math, and tags every number as verified, proxy or user assumption. (→) Two views share that engine: a command line and a Streamlit dashboard. That's MVC.",
    tip: `Prices are a snapshot from ${N.snapshotDate}; \`tokenwatt sync\` refreshes them live.`,
  },
  {
    id: "vram",
    title: "Rule 1: memory",
    steps: 3,
    time: "1:00–1:20",
    speaker: SPEAKERS.s2,
    say: "Rule 1: the model has to fit. Llama 3.1 70B at INT8 is 70 billion parameters at one byte each, plus 20% for the cache: 84 GB. (→) A cheap 48 GB GPU isn't cheap, it's impossible: 36 GB short. TokenWatt rejects it instead of showing fake savings. (→) A 4× A100 node has 160 GB, so it fits.",
    tip: "If asked: the 48 GB RTX 4090 is a modified card listed on Vast.ai; a stock 4090 has 24 GB, so it's even further off.",
  },
  {
    id: "breakeven",
    title: "Rule 2: load & cost",
    steps: 4,
    time: "1:20–1:55",
    speaker: SPEAKERS.s2,
    say: "Rule 2: GPU load. Reading a prompt is about ten times lighter for a GPU than writing the answer, so prompt tokens count at 0.10. For Llama 70B at $0.72 per million tokens: at 25 million tokens a day the API costs $18, one 4× A100 node $38.47. (→) They cross at 53.4 million tokens a day. (→) At 100 million we need a second node and the API wins again: that's the step function. (→) At 200 million, three nodes cost $115 a day against $144 for the API.",
    tip: "The slider is live: drag it to answer 'what about X tokens a day?'.",
  },
  {
    id: "esg",
    title: "Rule 3: energy",
    steps: 2,
    time: "1:55–2:20",
    speaker: SPEAKERS.s2,
    say: "Rule 3: energy. At 200 million tokens a day, three A100 nodes, twelve GPUs, burn 93.6 kWh a day. (→) One node with two H100 NVL cards does the same work on 13.65 kWh: 85% less energy and Scope 2 CO2, and it's still cheaper than the API, $121.65 against $144.",
    tip: "H100 throughput comes from an MLPerf benchmark (a proxy, tagged as such). Grid factors are EPA eGRID; data-centre PUE 1.25.",
  },
  {
    id: "ai",
    title: "AI assistant",
    steps: 4,
    time: "2:20–2:45",
    speaker: SPEAKERS.s3,
    say: "Managers describe workloads in plain English, but LLMs are bad at arithmetic. So our rule is strict: (→) the LLM only turns the sentence into typed JSON, (→) and Python computes every number. (→) On 79 hand-written test cases, our rules engine gets 86.1% right and a small local model, Qwen 2.5 3B, gets 83.5%.",
    tip: "The LLM score includes a 2.5% fallback to the rules engine. Don't call the test sets 'blind': some were seen during development.",
  },
  {
    id: "quality",
    title: "Quality",
    steps: M1_FEEDBACK.length ? 2 : 1,
    time: "2:45–3:00",
    speaker: SPEAKERS.s3,
    say: M1_FEEDBACK.length
      ? "All 226 automated tests pass, across 16 test files, plus three independent code reviews. (→) After Milestone 1 we got this feedback, and here is what we changed. Every AI tool we used is attributed in our AI-attribution document."
      : "All 226 automated tests pass, across 16 test files, plus three independent code reviews. Every AI tool we used is attributed in our AI-attribution document.",
  },
  {
    id: "demo",
    title: "Live demo",
    steps: 1,
    time: "3:00–4:30",
    speaker: `${SPEAKERS.s1} & ${SPEAKERS.s2}`,
    say: "Let's see it live.",
    tip: "Terminal: `tokenwatt compare --model meta-llama/llama-3.1-70b-instruct --tokens-in 20M --tokens-out 5M --gpu \"A100 SXM4\" --tps 580` ($18 vs $38.47, 84 GB, 31.2 kWh). Then `tokenwatt breakeven ... --gpus 4 --prompt-ratio 0.80 --tps 580` (53,432,099). Streamlit at localhost:8501: break-even chart, 'Show the math', AI assistant tab. Backup: docs/DEMO.md and the docs/ui screenshots.",
  },
  {
    id: "takeaways",
    title: "Takeaways",
    steps: 4,
    time: "4:30–5:00",
    speaker: SPEAKERS.s3,
    say: "Three takeaways. One: don't guess the ROI. For a 70B model, below about 53 million tokens a day the API wins; above it, renting saves money. (→) Two: choose hardware per watt, and the CFO and the ESG team both win. (→) Three: let the LLM read and Python compute. (→) Thank you. Questions?",
  },
  {
    id: "math",
    title: "Backup: the math",
    steps: 1,
    time: "Q&A",
    speaker: "Anyone",
    say: "Backup for questions about how a number is computed. Every formula here is in docs/SPEC.md and shown in the dashboard's 'Show the math'.",
    appendix: true,
  },
  {
    id: "limits",
    title: "Backup: limits & next steps",
    steps: 1,
    time: "Q&A",
    speaker: "Anyone",
    say: "Backup for 'what are the limitations?' or 'what would you do next?'.",
    appendix: true,
  },
];

export const MAIN_SLIDES = SLIDES.filter((s) => !s.appendix).length;
export const TOTAL_STEPS = SLIDES.filter((s) => !s.appendix).reduce((a, s) => a + s.steps, 0);

/** Things the presenter still has to fill in (shown only in the presenter view). */
export const MISSING: string[] = [
  ...(TEAM.length ? [] : ["Team names (TEAM in src/content.ts)"]),
  ...(M1_FEEDBACK.length ? [] : ["Milestone 1 feedback (M1_FEEDBACK in src/content.ts)"]),
  ...(Object.values(SPEAKERS).some((s) => /^Speaker \d$/.test(s)) ? ["Who presents each part (SPEAKERS in src/content.ts)"] : []),
];
