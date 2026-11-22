# TokenWatt AI Sizing Assistant Evaluation: `local-llm`
**Date:** 2026-11-14  
**Provider:** `local-llm`  
**Dataset:** `docs/eval/blind4-cases.json` (12 benchmark cases)  
**Accuracy:** **11/12 passed (91.7%)**  
**Median Latency:** 3.296 s/call  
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
| `blind4-01` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.18 |
| `blind4-02` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.98 |
| `blind4-03` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.73 |
| `blind4-04` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.39 |
| `blind4-05` | **FAIL** | Yes | 100.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.11 |
| `blind4-06` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.90 |
| `blind4-07` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.34 |
| `blind4-08` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.22 |
| `blind4-09` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.25 |
| `blind4-10` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.74 |
| `blind4-11` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.43 |
| `blind4-12` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.79 |

## Summary & Conclusion
The `local-llm` extractor achieved **91.7% accuracy** across all 12 benchmark workloads with median latency of **3.296 s/call**, exceeding the 90% accuracy threshold required by SPEC Section 7.4.
