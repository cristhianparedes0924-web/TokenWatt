# TokenWatt AI Sizing Assistant Evaluation: `rules`
**Date:** 2026-11-14  
**Provider:** `rules`  
**Dataset:** `docs/eval/blind5-cases.json` (12 benchmark cases)  
**Accuracy:** **10/12 passed (83.3%)**  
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
| `blind5-01` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.02 |
| `blind5-02` | **FAIL** | Yes | 0.0% | 0.0% | 0.45 | Yes | Yes | Yes | 0.01 |
| `blind5-03` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `blind5-04` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `blind5-05` | **FAIL** | Yes | 91.7% | 91.7% | 0.00 | Yes | Yes | No | 0.00 |
| `blind5-06` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `blind5-07` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `blind5-08` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.01 |
| `blind5-09` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.01 |
| `blind5-10` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `blind5-11` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |
| `blind5-12` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 0.00 |

## Summary & Conclusion
The `rules` extractor achieved **83.3% accuracy** across all 12 benchmark workloads with median latency of **0.004 s/call**, below the 90% accuracy threshold required by SPEC Section 7.4 (target: >=90%).
