# Build step 1 (agy8132, Requirements): write the TokenWatt specification

The team chose **TokenWatt**. Read PLAN.md and docs/ideation-v2/round3-agy8132b.md (the one-pager), and the
orchestrator's caveat: that one-pager's demo math is wrong (25M tokens/day x $0.72 per 1M = $18/day, not
$540/day). The spec must make that class of error impossible: every formula has units, and every formula
has a hand-worked example a test can copy.

There are no professor instructions for the project yet. Requirements come from the course (Lec01: plan,
build, test, deploy, iterate; CLI, OOP/MVC, APIs, pandas, SQLite, pytest, Streamlit, GenAI, packaging),
the 5-minute demo, and the course AI policy (attribute all AI use; students must explain every line).

## Product in one sentence
For a given open-weight model and daily token workload, compare (a) paying per token through an API
(OpenRouter prices) with (b) renting GPUs and self-hosting (Vast.ai offers), and show the cost per day, the
break-even volume, and the energy and CO2 footprint, with every assumption visible and editable.

## Cost model the spec must define precisely (use these; fix them if you find an error, and say so)
Inputs: tokens_in/day, tokens_out/day, model, API prices ($/token in and out, as OpenRouter returns them;
OpenRouter's `pricing.prompt` and `pricing.completion` are USD per single token, as strings).
- API cost/day = tokens_in x price_in + tokens_out x price_out
- Self-host: a "node" = one Vast.ai offer (num_gpus x GPU type, $/hr total `dph_total`), which must fit the
  model in VRAM (weights + KV-cache headroom; define the rule, e.g. params x bytes_per_param x 1.2 overhead,
  with bytes per param by precision: fp16 = 2, int8 = 1, int4 = 0.5).
- Node throughput (tokens/s) comes from a benchmark table (sourced by the data agent, cited, editable);
  node capacity/day = throughput x 86,400 x utilization (utilization is a user slider, default 50%).
- Nodes needed = ceil(total tokens/day / node capacity/day). Self-host cost/day = nodes x dph_total x 24.
- Self-host $/1M tokens = self-host cost/day / (tokens/day / 1e6).
- Break-even volume: the tokens/day where API cost/day equals self-host cost/day. Because self-hosting is a
  step function, define it as the smallest volume at which self-hosting with 1 node becomes cheaper, plus the
  curve over a volume range.
- Energy: kWh/day = nodes x num_gpus x GPU TDP (kW) x load factor x 24 x PUE (default PUE 1.2, load factor
  tied to utilization; define it). CO2 kg/day = kWh x grid intensity (kg/kWh, editable default with a source).
  Note: Vast.ai prices already include power; energy cost is informational and is NOT added to the rental
  cost. Say so in the spec.
- The API side's energy is unknown. If shown at all, it is an estimate labelled as such.

Include at least 3 hand-worked examples (small, medium, large volume) with all intermediate numbers, using
fixed example inputs (not live data), so tests can assert them exactly.

## The spec (write docs/SPEC.md) must contain
1. Users and the 3-5 questions the app answers
2. Glossary with units
3. The cost model (above, refined) with formulas, units, assumptions and the worked examples
4. Data model: SQLite tables and columns (api_models, gpu_offers, gpu_specs, throughput_benchmarks,
   fetch_log, ai_log), keys, and which fields come from which API
5. Package layout (src/tokenwatt/...: models, fetchers, storage, engine, cli, app) and the MVC split
6. CLI commands with examples: `tokenwatt sync`, `tokenwatt models --search llama`,
   `tokenwatt compare --model <id> --tokens-in 20M --tokens-out 5M --utilization 0.5`,
   `tokenwatt breakeven ...`, and their exact output format
7. AI feature: a "sizing assistant" that turns a plain-English workload description into the structured
   compare inputs (extraction only; all math stays in Python), plus a short memo explaining the result.
   Free LLM option, non-LLM fallback (a form), prompt and response logging to ai_log, and an evaluation
   set of 20 workload descriptions with expected structured inputs (write the 20 in docs/eval/workloads.json)
8. Testing plan (what pytest covers, the worked examples as tests, mocked HTTP for fetchers)
9. Week-by-week plan (4 weeks) with a definition of done per week, and the demo script (5 minutes)
10. Risks and open questions for the user

Max about 2,500 words plus tables. Work only in /home/cristhian/Documents/bus216f-team-project/. Append to
docs/ai-log/agy8132.md. Reply only DONE and the path (or NEED: ...).
