# TokenWatt AI Sizing Assistant Evaluation: `rules`
**Date:** 2026-11-10  
**Provider:** `rules`  
**Dataset:** `docs/eval/review2-cases.json` (10 benchmark cases)  
**Accuracy:** **3/10 passed (30.0%)**  
**Median Latency:** 0.000 s/call  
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
| `review2-01` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `review2-02` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `review2-03` | **FAIL** | Yes | 2900.0% | 2900.0% | 0.00 | Yes | Yes | No | 0.00 |
| `review2-04` | **FAIL** | Yes | 100.0% | 100.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `review2-05` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `review2-06` | **FAIL** | Yes | 100.0% | 100.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `review2-07` | **FAIL** | Yes | 99.7% | 99.7% | 0.00 | Yes | Yes | Yes | 0.00 |
| `review2-08` | **FAIL** | Yes | 100.0% | 100.0% | 0.22 | Yes | Yes | No | 0.00 |
| `review2-09` | **FAIL** | Yes | 0.0% | 0.0% | 0.32 | Yes | Yes | Yes | 0.00 |
| `review2-10` | **FAIL** | Yes | 399900.0% | 399900.0% | 0.00 | Yes | Yes | No | 0.00 |

## Summary & Conclusion
The `rules` extractor achieved **30.0% accuracy** across all 10 benchmark workloads with median latency of **0.000 s/call**, below the 90% accuracy threshold required by SPEC Section 7.4 (target: >=90%).
