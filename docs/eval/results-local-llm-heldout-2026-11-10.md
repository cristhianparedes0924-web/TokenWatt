# TokenWatt AI Sizing Assistant Evaluation: `local-llm`
**Date:** 2026-11-10  
**Provider:** `local-llm`  
**Dataset:** `docs/eval/heldout.json` (15 benchmark cases)  
**Accuracy:** **7/15 passed (46.7%)**  
**Median Latency:** 2.386 s/call  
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
| `heldout-01` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.52 |
| `heldout-02` | **FAIL** | Yes | 2900.0% | 2900.0% | 0.00 | Yes | Yes | No | 2.33 |
| `heldout-03` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.39 |
| `heldout-04` | **FAIL** | Yes | 75.0% | 75.0% | 0.00 | Yes | Yes | Yes | 2.31 |
| `heldout-05` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.16 |
| `heldout-06` | **FAIL** | Yes | 140.0% | 140.0% | 0.00 | Yes | Yes | Yes | 2.20 |
| `heldout-07` | **FAIL** | Yes | 2900.0% | 2900.0% | 0.00 | Yes | Yes | No | 2.55 |
| `heldout-08` | **FAIL** | Yes | 900.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.62 |
| `heldout-09` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.32 |
| `heldout-10` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.76 |
| `heldout-11` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.01 |
| `heldout-12` | **FAIL** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | No | 2.60 |
| `heldout-13` | **FAIL** | No | 600.0% | 600.0% | 0.00 | Yes | Yes | No | 2.39 |
| `heldout-14` | **FAIL** | No | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.10 |
| `heldout-15` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.45 |

## Summary & Conclusion
The `local-llm` extractor achieved **46.7% accuracy** across all 15 benchmark workloads with median latency of **2.386 s/call**, below the 90% accuracy threshold required by SPEC Section 7.4 (target: >=90%).
