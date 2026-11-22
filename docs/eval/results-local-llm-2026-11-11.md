# TokenWatt AI Sizing Assistant Evaluation: `local-llm`
**Date:** 2026-11-11  
**Provider:** `local-llm`  
**Dataset:** `docs/eval/workloads.json` (20 benchmark cases)  
**Accuracy:** **18/20 passed (90.0%)**  
**Median Latency:** 2.717 s/call  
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
| `workload-01` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.66 |
| `workload-02` | **FAIL** | Yes | 0.0% | 0.0% | 0.00 | No | Yes | Yes | 2.52 |
| `workload-03` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.88 |
| `workload-04` | **FAIL** | Yes | 0.0% | 0.0% | 0.00 | No | Yes | Yes | 2.34 |
| `workload-05` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.61 |
| `workload-06` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.69 |
| `workload-07` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.97 |
| `workload-08` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.68 |
| `workload-09` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.98 |
| `workload-10` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.71 |
| `workload-11` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.84 |
| `workload-12` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.73 |
| `workload-13` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.73 |
| `workload-14` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.04 |
| `workload-15` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.86 |
| `workload-16` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.69 |
| `workload-17` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.79 |
| `workload-18` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.88 |
| `workload-19` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.69 |
| `workload-20` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.68 |

## Summary & Conclusion
The `local-llm` extractor achieved **90.0% accuracy** across all 20 benchmark workloads with median latency of **2.717 s/call**, exceeding the 90% accuracy threshold required by SPEC Section 7.4.
