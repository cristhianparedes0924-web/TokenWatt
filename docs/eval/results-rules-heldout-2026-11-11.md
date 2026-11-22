# TokenWatt AI Sizing Assistant Evaluation: `rules`
**Date:** 2026-11-11  
**Provider:** `rules`  
**Dataset:** `docs/eval/heldout.json` (15 benchmark cases)  
**Accuracy:** **14/15 passed (93.3%)**  
**Median Latency:** 0.004 s/call  
**Target SLA (SPEC Section 7.4):** $\ge 90\%$ pass rate  

## Scored Evaluation Dimensions (Build Step 7)
- **Model ID:** Exact normalized string match (or both None)
- **Input Volume:** Within $\pm 5\%$ of ground truth
- **Output Volume:** Within $\pm 5\%$ of ground truth
- **Cluster Utilization:** Within $\pm 0.05$ (or both None)
- **Target Latency:** Within $\pm 20\%$ (or $\pm 0.25$s) when specified
- **Precision:** Normalized match (fp16/int8/int4/fp8) when specified
- **Workload Tier:** Exact match (small/medium/large) when specified

## Detailed Per-Case Evaluation

| Case ID | Status | Model | In Err (%) | Out Err (%) | Util Err | Latency | Prec | Tier | Latency (s) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `heldout-01` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.01 |
| `heldout-02` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.01 |
| `heldout-03` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `heldout-04` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `heldout-05` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `heldout-06` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `heldout-07` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `heldout-08` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `heldout-09` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `heldout-10` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `heldout-11` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `heldout-12` | **FAIL** | Yes | 0.0% | 100.0% | 0.00 | Yes | Yes | Yes | 0.01 |
| `heldout-13` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `heldout-14` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `heldout-15` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |

## Summary & Conclusion
The `rules` extractor achieved **93.3% accuracy** across all 15 benchmark workloads with median latency of **0.004 s/call**, exceeding the 90% accuracy threshold required by SPEC Section 7.4.
