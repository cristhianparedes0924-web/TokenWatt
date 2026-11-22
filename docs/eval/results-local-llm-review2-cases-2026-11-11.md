# TokenWatt AI Sizing Assistant Evaluation: `local-llm`
**Date:** 2026-11-11  
**Provider:** `local-llm`  
**Dataset:** `docs/eval/review2-cases.json` (10 benchmark cases)  
**Accuracy:** **6/10 passed (60.0%)**  
**Median Latency:** 2.480 s/call  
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
| `review2-01` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.40 |
| `review2-02` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.34 |
| `review2-03` | **FAIL** | Yes | 2900.0% | 2900.0% | 0.00 | Yes | Yes | No | 2.61 |
| `review2-04` | **FAIL** | Yes | 100.0% | 100.0% | 0.00 | Yes | Yes | Yes | 2.53 |
| `review2-05` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.56 |
| `review2-06` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.41 |
| `review2-07` | **FAIL** | Yes | 300.0% | 300.0% | 0.00 | Yes | Yes | No | 2.15 |
| `review2-08` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.73 |
| `review2-09` | **FAIL** | No | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.53 |
| `review2-10` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.43 |

## Summary & Conclusion
The `local-llm` extractor achieved **60.0% accuracy** across all 10 benchmark workloads with median latency of **2.480 s/call**, below the 90% accuracy threshold required by SPEC Section 7.4 (target: >=90%).
