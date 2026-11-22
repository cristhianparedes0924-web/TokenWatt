# Build step 1 (agy0924, Data sourcing): TokenWatt data sources, samples and reference tables

The team chose **TokenWatt** (see docs/ideation-v2/round3-agy8132b.md). agy8132 is writing docs/SPEC.md in
parallel. Your job is the data: prove every source works, save samples, and build the reference tables the
cost model needs. Work only in /home/cristhian/Documents/bus216f-team-project/. Scripts go in
scratch/agy0924/; deliverables in data/ and docs/.

## 1. Live APIs (keyless): document and sample
- OpenRouter models: https://openrouter.ai/api/v1/models
- Vast.ai offers: https://console.vast.ai/api/v0/bundles/?q={} (needs curl -g or proper URL encoding of the
  braces). Find how to filter (e.g. rentable, verified, by gpu_name, num_gpus) and the documented terms.
For each: save a raw sample to data/samples/<source>-<date>.json (trim to a few hundred KB), and document in
docs/DATA.md: URL, method, params, rate limits and terms of use (link), every field the app will use with
type, units and an example value, and gotchas. Confirm: OpenRouter `pricing.prompt`/`pricing.completion`
units (USD per token as strings?), which models are open-weight, and how to map an OpenRouter model id
(e.g. meta-llama/llama-3.1-70b-instruct) to its parameter count. For Vast.ai: `dph_total`, `gpu_name`,
`num_gpus`, `gpu_ram` units (MB or GB?), `gpu_total_ram`, reliability, and whether the price includes power.

## 2. Reference tables (data/reference/*.csv), every row with a source URL
- gpu_specs.csv: gpu_name (as Vast.ai spells it), vram_gb, tdp_watts, source_url. Cover every GPU that
  appears in your Vast.ai sample at least 3 times, plus H100, A100 80GB, L40S, RTX 4090, RTX 3090.
- throughput_benchmarks.csv: model_family, params_b, precision, gpu_name, num_gpus, tokens_per_second
  (aggregate output throughput under batching), batch/concurrency note, source_url, source_date. This is the
  most important and weakest input: use published benchmarks (vLLM, NVIDIA, Hugging Face TGI, reputable
  blogs or papers). Cover at least: Llama 3.x 8B and 70B, Mistral/Mixtral or Qwen 7B-class, on at least
  RTX 4090, A100 80GB and H100. If a number is an estimate, mark it estimated=true and explain how.
- grid_intensity.csv: region, kg_co2_per_kwh, year, source_url (US average plus 3-5 regions; EPA eGRID or EIA).
- Defaults note: PUE value with a source.

## 3. Report
Write docs/DATA.md (sources, fields, terms, gotchas, the reference tables' provenance, and the open risks:
e.g. throughput numbers vary a lot with batch size, so the app must show them as an editable assumption).
Do not invent numbers: if you cannot find a source, leave the row out and list it under "gaps".
No API keys. Append to docs/ai-log/agy0924.md. Reply only DONE and the path (or NEED: ...).
