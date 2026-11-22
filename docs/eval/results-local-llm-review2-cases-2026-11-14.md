# TokenWatt AI Sizing Assistant Evaluation: `local-llm`
**Date:** 2026-11-14  
**Provider:** `local-llm`  
**Dataset:** `docs/eval/review2-cases.json` (10 benchmark cases)  
**Accuracy:** **8/10 passed (80.0%)**  
**Median Latency:** 3.205 s/call  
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
| `review2-01` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.54 |
| `review2-02` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.20 |
| `review2-03` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.24 |
| `review2-04` | **FAIL** | Yes | 100.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.16 |
| `review2-05` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.22 |
| `review2-06` | **FAIL** | Yes | 66.7% | 0.0% | 0.00 | Yes | Yes | Yes | 3.15 |
| `review2-07` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.99 |
| `review2-08` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.65 |
| `review2-09` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.21 |
| `review2-10` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.16 |

## Summary & Conclusion
The `local-llm` extractor achieved **80.0% accuracy** across all 10 benchmark workloads with median latency of **3.205 s/call**, below the 90% accuracy threshold required by SPEC Section 7.4 (target: >=90%).
