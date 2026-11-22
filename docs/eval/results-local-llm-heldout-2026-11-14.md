# TokenWatt AI Sizing Assistant Evaluation: `local-llm`
**Date:** 2026-11-14  
**Provider:** `local-llm`  
**Dataset:** `docs/eval/heldout.json` (15 benchmark cases)  
**Accuracy:** **11/15 passed (73.3%)**  
**Median Latency:** 3.196 s/call  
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
| `heldout-01` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.18 |
| `heldout-02` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.42 |
| `heldout-03` | **FAIL** | Yes | 100.0% | 49999900.0% | 0.00 | Yes | Yes | No | 2.99 |
| `heldout-04` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.03 |
| `heldout-05` | **FAIL** | Yes | 19999900.0% | 100.0% | 0.00 | Yes | Yes | No | 3.20 |
| `heldout-06` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.85 |
| `heldout-07` | **FAIL** | Yes | 100.0% | 0.0% | 0.00 | Yes | Yes | Yes | 2.78 |
| `heldout-08` | **FAIL** | Yes | 0.0% | 90.0% | 0.00 | Yes | Yes | Yes | 3.55 |
| `heldout-09` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.35 |
| `heldout-10` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.17 |
| `heldout-11` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.25 |
| `heldout-12` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.50 |
| `heldout-13` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.70 |
| `heldout-14` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.14 |
| `heldout-15` | **PASS** | Yes | 0.0% | 0.0% | 0.00 | Yes | Yes | Yes | 3.66 |

## Summary & Conclusion
The `local-llm` extractor achieved **73.3% accuracy** across all 15 benchmark workloads with median latency of **3.196 s/call**, below the 90% accuracy threshold required by SPEC Section 7.4 (target: >=90%).
