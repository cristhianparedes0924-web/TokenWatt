# TokenWatt AI Sizing Assistant Evaluation: `local-llm`
**Date:** 2026-11-11  
**Provider:** `local-llm`  
**Dataset:** `docs/eval/review3-cases.json` (10 benchmark cases)  
**Accuracy:** **5/10 passed (50.0%)**  
**Median Latency:** 2.507 s/call  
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
| `review3-01` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.88 |
| `review3-02` | **FAIL** | Yes | 600.0% | 600.0% | 0.00 | Yes | Yes | Yes | 2.35 |
| `review3-03` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.20 |
| `review3-04` | **FAIL** | Yes | 2666666566.7% | 2666666566.7% | 0.00 | No | Yes | No | 2.50 |
| `review3-05` | **FAIL** | Yes | 0.0% | 0.0% | 0.00 | Yes | No | Yes | 2.48 |
| `review3-06` | **FAIL** | Yes | 500.0% | 500.0% | 0.00 | Yes | Yes | No | 2.74 |
| `review3-07` | **PASS** | Yes | 0.0% | 0.0% | 0.02 | Yes | Yes | Yes | 2.23 |
| `review3-08` | **FAIL** | No | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.77 |
| `review3-09` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.83 |
| `review3-10` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.52 |

## Summary & Conclusion
The `local-llm` extractor achieved **50.0% accuracy** across all 10 benchmark workloads with median latency of **2.507 s/call**, below the 90% accuracy threshold required by SPEC Section 7.4 (target: >=90%).
