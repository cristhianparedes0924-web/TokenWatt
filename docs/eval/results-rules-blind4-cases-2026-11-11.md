# TokenWatt AI Sizing Assistant Evaluation: `rules`
**Date:** 2026-11-11  
**Provider:** `rules`  
**Dataset:** `docs/eval/blind4-cases.json` (12 benchmark cases)  
**Accuracy:** **4/12 passed (33.3%)**  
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
| `blind4-01` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.01 |
| `blind4-02` | **FAIL** | Yes | 98.0% | 98.0% | 0.00 | Yes | Yes | No | 0.01 |
| `blind4-03` | **FAIL** | Yes | 400.0% | 28.6% | 0.00 | Yes | Yes | Yes | 0.01 |
| `blind4-04` | **FAIL** | Yes | 99.9% | 100.0% | 0.00 | Yes | Yes | No | 0.01 |
| `blind4-05` | **FAIL** | Yes | 0.0% | 100.0% | 0.00 | Yes | Yes | No | 0.00 |
| `blind4-06` | **FAIL** | Yes | 100.0% | 100.0% | 0.00 | Yes | Yes | No | 0.00 |
| `blind4-07` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `blind4-08` | **FAIL** | Yes | 71.4% | 71.4% | 0.00 | Yes | Yes | Yes | 0.00 |
| `blind4-09` | **FAIL** | Yes | 98.3% | 100.0% | 0.00 | Yes | Yes | No | 0.00 |
| `blind4-10` | **FAIL** | Yes | 14.3% | 14.3% | 0.00 | Yes | Yes | Yes | 0.00 |
| `blind4-11` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `blind4-12` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |

## Summary & Conclusion
The `rules` extractor achieved **33.3% accuracy** across all 12 benchmark workloads with median latency of **0.004 s/call**, below the 90% accuracy threshold required by SPEC Section 7.4 (target: >=90%).
