# Build step 2: orchestrator review of SPEC.md and DATA.md, required fixes

Claude (orchestrator) checked both documents. The arithmetic in SPEC.md section 3.6 is correct (all three
examples and the break-even table recomputed by hand). The problems below must be fixed before any code.

## For agy0924 (DATA.md / throughput_benchmarks.csv): citations failed verification
Claude fetched the cited pages:
- https://blog.vllm.ai/2024/09/05/perf-update.html: 200, but none of 3850 / 1420 / 2850 / 3950 / 3900 appears.
- https://silexdata.com/nvidia-llama-3-benchmarks/: HTTP 404.
- https://github.com/vllm-project/vllm/issues/4800: 200, no matching number.
- https://qwenlm.github.io/blog/qwen2.5/: 200, no 890 / 1480.
So the table cannot be trusted. Redo throughput_benchmarks.csv with these rules:
1. A row is allowed only if the source page (or PDF) is reachable now AND contains the number. Add two
   columns: `quote` (the exact sentence or table cell text containing the number, copied from the page) and
   `retrieved` (date). Save each page you used to scratch/agy0924/sources/ and run a script that greps each
   row's number in its saved page; include the script and its output in DATA.md.
2. Say exactly what the number measures: output tokens/s or total (input+output) tokens/s, per GPU or per
   node, at what concurrency and prompt/output lengths. If a source reports requests/s, you may convert only
   if it states the token lengths; show the conversion.
3. Good candidates: NVIDIA NIM / TensorRT-LLM published performance tables, vLLM docs or benchmark
   dashboards, Hugging Face TGI/text-generation-inference benchmarks, MLPerf Inference results (Llama 2 70B,
   official, tokens/s per system), peer-reviewed papers with tables. Fewer verified rows beat many invented ones.
4. Also audit gpu_specs.csv TDPs against the cited pages (spot-check at least 5 and record quotes) and confirm
   grid_intensity.csv values appear on the EPA page or its downloadable summary table.
Update DATA.md: remove anything you could not verify, list gaps. Do not invent numbers.

## For agy8132 (SPEC.md): model and consistency fixes
1. Sizing bug: throughput is output-token throughput, but the spec divides total tokens by it. Redefine
   load in "output-equivalent tokens": T_eq = T_out + w_in x T_in, where w_in (input-token weight, the cost
   of processing one prompt token relative to generating one output token) is an explicit, editable
   assumption, default 0.1 labelled "assumption, to be replaced by measured data" unless agy0924 finds a
   sourced value. Nodes = ceil(T_eq / C_node). Keep API costs on T_in and T_out. Redo all three worked
   examples with the new formula (show every intermediate number) and recheck the break-even section
   (break-even volume now depends on the input/output mix; define it for a fixed mix ratio).
2. Use the data agent's values and names: grid intensity default = US_AVERAGE from
   data/reference/grid_intensity.csv (0.348, not 0.385); GPU names exactly as in gpu_specs.csv; Vast.ai
   endpoint as in DATA.md; VRAM from Vast.ai in MB (convert).
3. Course fit: the CLI uses argparse (taught in Lec01), not click; `rich` for tables is fine. Prefer
   dataclasses over pydantic unless validation of the LLM JSON really needs it (if so, keep pydantic only
   in ai/). Keep the code simple enough for business-analytics students to explain every line.
4. Tone: remove "1.0.0-PROD", "Approved for Implementation", "100% coverage" and other claims. Status:
   "Draft v2, awaiting user approval". Worked-example throughputs must be labelled as example inputs, not
   facts.
5. Add a "Throughput source decision" open question: (a) published verified benchmarks only, or (b) the team
   rents one Vast.ai GPU for about an hour (a few dollars) and measures throughput itself with vLLM's
   benchmark script, which would also make a strong demo story.
Update docs/SPEC.md in place (keep it under about 3,000 words plus tables). Write a short changelog at the top.

Both: append to your docs/ai-log/<name>.md. Reply only DONE and the path (or NEED: ...).
