# TokenWatt AI Sizing Assistant Evaluation: `rules`
**Date:** 2026-11-11  
**Provider:** `rules`  
**Dataset:** `docs/eval/review3-cases.json` (10 benchmark cases)  
**Accuracy:** **5/10 passed (50.0%)**  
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
| `review3-01` | **FAIL** | Yes | 85.7% | 85.7% | 0.00 | Yes | Yes | No | 0.02 |
| `review3-02` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.01 |
| `review3-03` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `review3-04` | **FAIL** | Yes | 2666666566.7% | 2666666566.7% | 0.00 | No | Yes | No | 0.00 |
| `review3-05` | **FAIL** | Yes | 0.0% | 0.0% | 0.00 | No | Yes | Yes | 0.01 |
| `review3-06` | **FAIL** | Yes | 14.3% | 14.3% | 0.00 | Yes | Yes | Yes | 0.00 |
| `review3-07` | **PASS** | Yes | 0.0% | 0.0% | 0.02 | Yes | Yes | Yes | 0.00 |
| `review3-08` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `review3-09` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `review3-10` | **FAIL** | Yes | 100.0% | 100.0% | 0.00 | No | Yes | No | 0.00 |

## Summary & Conclusion
The `rules` extractor achieved **50.0% accuracy** across all 10 benchmark workloads with median latency of **0.004 s/call**, below the 90% accuracy threshold required by SPEC Section 7.4 (target: >=90%).
