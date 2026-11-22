# TokenWatt AI Sizing Assistant Evaluation: `local-llm`
**Date:** 2026-11-14  
**Provider:** `local-llm`  
**Dataset:** `docs/eval/review3-cases.json` (10 benchmark cases)  
**Accuracy:** **6/10 passed (60.0%)**  
**Median Latency:** 3.252 s/call  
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
| `review3-01` | **FAIL** | Yes | 0.0% | 0.0% | 0.08 | Yes | Yes | Yes | 3.31 |
| `review3-02` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.12 |
| `review3-03` | **FAIL** | Yes | 300.0% | 300.0% | 0.00 | Yes | Yes | No | 3.27 |
| `review3-04` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.17 |
| `review3-05` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.43 |
| `review3-06` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.24 |
| `review3-07` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.20 |
| `review3-08` | **FAIL** | Yes | 0.0% | 0.0% | 0.20 | Yes | Yes | Yes | 3.15 |
| `review3-09` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.39 |
| `review3-10` | **FAIL** | Yes | 100.0% | 88.0% | 0.00 | Yes | Yes | No | 3.27 |

## Summary & Conclusion
The `local-llm` extractor achieved **60.0% accuracy** across all 10 benchmark workloads with median latency of **3.252 s/call**, below the 90% accuracy threshold required by SPEC Section 7.4 (target: >=90%).
