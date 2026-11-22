# TokenWatt AI Sizing Assistant Evaluation: `local-llm`
**Date:** 2026-11-11  
**Provider:** `local-llm`  
**Dataset:** `docs/eval/heldout.json` (15 benchmark cases)  
**Accuracy:** **8/15 passed (53.3%)**  
**Median Latency:** 2.416 s/call  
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
| `heldout-01` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.49 |
| `heldout-02` | **FAIL** | Yes | 2900.0% | 2900.0% | 0.00 | Yes | Yes | No | 2.33 |
| `heldout-03` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.42 |
| `heldout-04` | **FAIL** | Yes | 75.0% | 75.0% | 0.00 | Yes | Yes | Yes | 2.37 |
| `heldout-05` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.10 |
| `heldout-06` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.47 |
| `heldout-07` | **FAIL** | Yes | 75.0% | 37.5% | 0.00 | Yes | Yes | Yes | 2.38 |
| `heldout-08` | **FAIL** | Yes | 0.0% | 0.0% | 0.00 | Yes | No | Yes | 2.66 |
| `heldout-09` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.38 |
| `heldout-10` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.80 |
| `heldout-11` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.06 |
| `heldout-12` | **FAIL** | Yes | 0.0% | 100.0% | 0.00 | Yes | Yes | Yes | 2.69 |
| `heldout-13` | **FAIL** | No | 600.0% | 600.0% | 0.00 | Yes | Yes | No | 2.47 |
| `heldout-14` | **FAIL** | No | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.21 |
| `heldout-15` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.60 |

## Summary & Conclusion
The `local-llm` extractor achieved **53.3% accuracy** across all 15 benchmark workloads with median latency of **2.416 s/call**, below the 90% accuracy threshold required by SPEC Section 7.4 (target: >=90%).
