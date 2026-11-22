# TokenWatt AI Sizing Assistant Evaluation: `local-llm`
**Date:** 2026-11-11  
**Provider:** `local-llm`  
**Dataset:** `docs/eval/blind4-cases.json` (12 benchmark cases)  
**Accuracy:** **4/12 passed (33.3%)**  
**Median Latency:** 2.581 s/call  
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
| `blind4-01` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.51 |
| `blind4-02` | **FAIL** | Yes | 98.0% | 98.0% | 0.00 | Yes | Yes | No | 2.36 |
| `blind4-03` | **FAIL** | Yes | 28.6% | 28.6% | 0.00 | Yes | Yes | No | 2.74 |
| `blind4-04` | **FAIL** | Yes | 99.9% | 100.0% | 0.00 | Yes | Yes | No | 2.80 |
| `blind4-05` | **FAIL** | Yes | 2900.0% | 2900.0% | 0.00 | Yes | Yes | No | 2.66 |
| `blind4-06` | **FAIL** | Yes | 100.0% | 100.0% | 0.00 | Yes | Yes | No | 2.56 |
| `blind4-07` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.55 |
| `blind4-08` | **FAIL** | Yes | 71.4% | 71.4% | 0.00 | Yes | Yes | Yes | 2.81 |
| `blind4-09` | **FAIL** | Yes | 98.3% | 100.0% | 0.00 | Yes | Yes | No | 2.42 |
| `blind4-10` | **FAIL** | Yes | 500.0% | 500.0% | 0.00 | Yes | Yes | No | 2.60 |
| `blind4-11` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.56 |
| `blind4-12` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.82 |

## Summary & Conclusion
The `local-llm` extractor achieved **33.3% accuracy** across all 12 benchmark workloads with median latency of **2.581 s/call**, below the 90% accuracy threshold required by SPEC Section 7.4 (target: >=90%).
