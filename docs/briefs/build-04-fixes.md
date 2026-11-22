# Build step 4 (agy8132b): fixes from the tester's audit and the orchestrator's CLI run

All 101 tests pass. Fix these in src/ (and pyproject.toml); keep the shared contract unchanged unless stated.
1. Tester issue 2 (docs/TEST-REPORT.md): when the node is infeasible, compare() must not report self-host
   cost 0 and positive savings. Set nodes=0, self_cost_day/month/per_1m=None, savings_day=None, cheaper="api",
   and add `infeasible_reason: str|None` to ComparisonResult. CLI prints "not feasible: needs X GB, node has
   Y GB" instead of costs.
2. Move the pytest settings to pyproject.toml ([tool.pytest.ini_options] testpaths=["tests"],
   norecursedirs=["scratch", ".venv"]) and delete pytest.ini.
3. Rounding: T_eq displays 2,799,999 for 10M tokens (0.28 x 10M floating error). Round token counts for
   display (round(), not int()); compute nodes with a small epsilon (e.g. math.ceil(x - 1e-9)) so exact
   multiples do not gain a node. Add nothing to tests/ (tester owns it); note the change in BUILD-NOTES.md.
4. Money formatting: "$-20.4711" -> "-$20.47" (2 decimals for daily/monthly money; 4 decimals only for
   per-token and $/1M values).
5. `models` table truncates every column at normal terminal width. Show id, params, prompt $/1M,
   completion $/1M, context; drop the display name; let id fold rather than truncate.
6. Offer selection: print which rule chose the node ("cheapest feasible offer with reliability >= 0.95 for
   GPU X; N alternatives") and add `--show-offers 5` to list the 5 cheapest feasible alternatives.
   If --gpu is omitted, consider all GPUs and pick the cheapest feasible offer that has a throughput value.
7. Verified benchmark lookup: data/reference/throughput_benchmarks.csv now has quoted, verified rows
   (MLPerf Llama 2 70B on H100, NVIDIA blog, arXiv survey) with a `metric_scope` column (aggregate batched
   vs single-stream batch=1). Implement lookup(model params/family, gpu_name, num_gpus, precision):
   exact match first; otherwise a clearly labelled "proxy" match (same parameter class within +/-15%, same
   GPU, prefer aggregate batched rows; scale linearly by GPU count only if the row is per-GPU and say so).
   The CLI must print the source, the quote's metric scope, and "verified" / "proxy" / "user assumption".
   Single-stream (batch=1) rows must be labelled as conservative lower bounds.
8. Update docs/BUILD-NOTES.md and README.md (install, offline quickstart, the 4 commands with real output).
Run `.venv/bin/pytest -q` after your changes; all existing tests must still pass (if a test asserted the old
infeasible behaviour, list it in BUILD-NOTES.md for the tester rather than editing tests/).
Append to docs/ai-log/agy8132b.md. Reply only DONE and the path (or NEED: ...).
