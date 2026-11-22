# TokenWatt 5-Minute Live Presentation Demo Script
**Authors:** `agy0924` (Data & Docs), Build 10 Verification Sync (`docs-presentation-lead`)  
**Date:** 2026-11-14 (Build Step 10 Final)  
**Target Duration:** Exactly 5 Minutes  
**Audience:** Prof. Shekhar, BUS216F Teaching Assistants & Peer Analysts  
**Execution Environment:** Linux / macOS / Windows Shell with Python 3.12 (`.venv` active)  
**Data Mode:** 100% Offline Sample Snapshot (Zero External Network Flakiness)  

---

## Demo Timing & Narrative Arc

| Minute | Stage | Action & Key Concept | Command Executed |
| :---: | :--- | :--- | :--- |
| **0:00 - 0:45** | **The FinOps Problem** | Frame the business dilemma: Cloud API vs. Spot GPU Rental. | *Slide / Verbal Intro* |
| **0:45 - 1:30** | **Step 1: Offline Setup** | Populate SQLite with verified reference CSVs & sample data. | `tokenwatt sync --offline` |
| **1:30 - 2:15** | **Step 2: Model Discovery** | Query model catalog, parameter sizes, and token pricing. | `tokenwatt models --search llama-3.1` |
| **2:15 - 3:15** | **Step 3: Low Volume** | Evaluate a 25M token/day workload where **API is Cheaper**. | `tokenwatt compare ... 20M / 5M` |
| **3:15 - 4:15** | **Step 4: Scale & Break-Even**| Analyze the step function & scale to 200M (**Self-Host Wins**). | `tokenwatt breakeven ...` & `compare ... 160M / 40M` |
| **4:15 - 5:00** | **Step 5: AI Assistant** | Run plain-English extraction & executive decision memo. | `tokenwatt assist "..." --provider rules` |

---

## 0:00 – 0:45 | Verbal Introduction: The AI FinOps Dilemma

> *"Good afternoon, Professor Shekhar and colleagues. Every enterprise deploying Generative AI faces a critical capital allocation decision:*  
> *Should we pay commercial API providers like OpenRouter or OpenAI on a per-token basis, or should we rent dedicated spot GPU instances on marketplaces like Vast.ai and self-host open-weight models?*  
>  
> *Pay-per-token APIs have zero fixed costs but scale linearly, becoming exorbitant at enterprise scale. Self-hosting requires renting discrete machines, resulting in fixed step-function costs and capacity planning risks.*  
>  
> *Today, we present **TokenWatt**, a complete Python FinOps analytics engine (verified by 226 automated tests and a 79-case AI evaluation suite) that models financial costs, physical VRAM feasibility, throughput benchmarks, and Scope 2 carbon emissions. Let's see it in action."*

---

## 0:45 – 1:30 | Step 1: Zero-Friction Setup & Offline Synchronization

### Presenter Action
Open the terminal. Explain that to guarantee 100% presentation reliability without depending on guest Wi-Fi, TokenWatt operates seamlessly in offline mode using verified reference CSVs and captured JSON snapshots.

### Command
```bash
.venv/bin/tokenwatt sync --offline
```

### Real Terminal Output (Exact Verified Values)
```text
Loaded reference CSVs from data/reference: {'gpu_specs': 21, 'throughput_benchmarks': 12, 'grid_intensity': 7}
Running offline sync from sample data...
Ingested 118 models from openrouter-2026-11-10.json
Ingested 124 GPU offers from vastai-2026-11-10.json
Sync completed successfully.
```

### Key Numbers to Highlight to the Audience
- **21 GPU specs**: Hardware datasheets with dedicated VRAM and Thermal Design Power (TDP).
- **12 Verified benchmarks**: Zero synthetic numbers; all drawn from MLPerf v4.0 Closed logs, NVIDIA technical publications, and peer-reviewed arXiv surveys.
- **7 Grid emission regions**: EPA eGRID2022 carbon intensity coefficients.
- **118 Models & 124 GPU Offers**: Ingested and indexed into local SQLite (`tokenwatt.db`) in under 0.2 seconds.

---

## 1:30 – 2:15 | Step 2: Model & Pricing Discovery

### Presenter Action
Explain how an analyst searches for open-weight foundation models and compares commercial token rates.

### Command
```bash
.venv/bin/tokenwatt models --search llama-3.1
```

### Real Terminal Output (Exact Verified Values)
```text
                       TokenWatt Model Catalog (2 models)                       
┏━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━┳━━━━━━━━━┓
┃ Model Slug (ID)       ┃ Params (B) ┃ Prompt $/1M ┃ Completion $/1M ┃ Context ┃
┡━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━╇━━━━━━━━━┩
│ meta-llama/llama-3.1- │      70.0B │     $0.7200 │         $0.7200 │ 131,072 │
│ 70b-instruct          │            │             │                 │         │
│ meta-llama/llama-3.1- │       8.0B │     $0.0200 │         $0.0400 │ 131,072 │
│ 8b-instruct           │            │             │                 │         │
└───────────────────────┴────────────┴─────────────┴─────────────────┴─────────┘
```

### Key Numbers to Highlight
- Point out **Llama 3.1 70B**: 70.0 billion parameters, symmetric **$0.7200 per 1M prompt tokens** and **$0.7200 per 1M completion tokens**, with a 131,072-token context window.

---

## 2:15 – 3:15 | Step 3: Low-Volume Scenario — Why the API Wins

### Presenter Action
Simulate a medium customer support workload: 20 million prompt tokens and 5 million completion tokens per day (25 million total tokens/day).

### Command
```bash
.venv/bin/tokenwatt compare --model meta-llama/llama-3.1-70b-instruct --tokens-in 20M --tokens-out 5M
```

### Real Terminal Output (Exact Verified Values)
```text
================================================================================
TOKENWATT INFERENCE ARCHITECTURE EVALUATION
================================================================================
Target Model:      meta-llama/llama-3.1-70b-instruct (70.0B params)
Workload:          20,000,000 prompt / 5,000,000 completion (25,000,000 total tok/day)
Computational Load:7,000,000 output-equivalent tokens/day (w_in = 0.10)
Serving Config:    INT8 Precision | 50.0% Target Utilization | PUE 1.25
Candidate Node:    1x H100 NVL (94 GB total VRAM, $2.34/hr on Vast.ai)
Selection Rule:    cheapest feasible offer across all benchmarked GPUs with reliability >= 0.95 (selected GPU: 1x H100 NVL); 11 alternatives
================================================================================

1. FINANCIAL COST BREAKDOWN
--------------------------------------------------------------------------------
Metric                         OpenRouter API            Self-Hosted (Vast.ai)
--------------------------------------------------------------------------------
Daily Cost                     $18.00 / day             $224.21 / day
Monthly Cost (30-day)          $540.00 / month           $6726.40 / month
Unit Cost ($/1M tokens)        $0.7200 / 1M              $8.9685 / 1M
Net Savings with Self-Host:    -$206.21 / day (-$6186.40 / month) -> API IS CHEAPER

2. HARDWARE SIZING & CAPACITY
--------------------------------------------------------------------------------
Required VRAM (INT8 + 20%):    84.00 GB
Candidate Node VRAM:           94.00 GB (Sufficient Headroom: +10.00 GB)
Throughput:                    51.1 output tokens/sec [PROXY]
Throughput Scope:              Single-stream decode tokens/s per GPU (batch size=1)
Proxy Differences:             model: Llama 3.3 vs Llama 3.1, precision: FP8 vs INT8, GPU: H200 vs H100 NVL
Throughput Source:             NVIDIA Technical Blog (1x H200)
Source URL:                    https://developer.nvidia.com/blog/boost-llama-3-3-70b-inference-throughput-3x-with-nvidia-tensorrt-llm-speculative-decoding/
Benchmark Note:                Single-stream (batch=1) benchmark serves as conservative lower bound.
Node Capacity @ 50% Util:      2,209,248 eq-tokens/day
Discrete Nodes Required:       4 node(s) (4 GPUs total)

3. SUSTAINABILITY & EMISSIONS (Informational)
--------------------------------------------------------------------------------
Daily Electricity Draw:        27.30 kWh / day (819.00 kWh / month)
Daily Carbon Emissions:        9.50 kg CO2e / day (285.01 kg CO2e / month)
*Note: Vast.ai rental rates include power; electricity is not added to rental cost.
================================================================================
```

*(Optional Streamlit/SPEC Comparison Note: When specifying `--gpu "A100 SXM4" --tps 580` on 4x A100 SXM4 at $1.60/hr, self-hosting is $38.47/day vs. $18.00/day API — API still saves $20.47/day / $614.13/month, with 31.20 kWh/day and 10.86 kg CO2e/day.)*

### Key Analytical Takeaways to Explain
1. **Computational Weighting ($w_{\text{in}} = 0.10$):**
   The raw workload is 25M tokens, but because prompt prefill is parallel and 10x faster than sequential decode generation, the load standardizes to **7,000,000 output-equivalent tokens/day** ($5\text{M} + 0.10 \times 20\text{M}$).
2. **Clear Financial Winner:**
   - OpenRouter API: **$18.00 / day** ($540.00 / month).
   - Self-Hosting (conservative single-stream benchmark across 4 nodes): **$224.21 / day** ($6,726.40 / month).
   - Self-hosting loses **$206.21 every single day** (or $20.47/day even on batched 4x A100 assumptions). At low to moderate volume, commercial APIs win decisively.

---

## 3:15 – 4:15 | Step 4: Scale, Break-Even & The Step Function

### Presenter Action
Ask the audience: *"At what volume does self-hosting become cheaper?"* Run the break-even step function analysis using a 2x H100 NVL node running FP16 precision (backed by the MLPerf Inference v4.0 batched proxy benchmark).

### Command A: Break-Even Volume Analysis
```bash
.venv/bin/tokenwatt breakeven --model meta-llama/llama-3.1-70b-instruct --gpu "H100 NVL" --gpus 2 --precision fp16
```

### Real Terminal Output (Exact Verified Values)
```text
================================================================================
BREAK-EVEN VOLUME ANALYSIS: meta-llama/llama-3.1-70b-instruct
================================================================================
Workload Mix:           80% prompt / 20% completion (alpha_mix = 0.2800 eq-tok/tok)
Effective API Price:    $0.0000007200 / token ($0.7200 / 1M)
1-Node 24h Rental:      $121.65 / day (2x H100 NVL @ $5.07/hr)
Throughput Provenance:  5539.5 output tokens/sec [PROXY: MLPerf Inference v4.0 (NVIDIA, 2x H100 SXM) (differs: model: Llama 2 vs Llama 3.1, precision: FP8 vs FP16, GPU: H100 SXM vs H100 NVL)]
1-Node Capacity:        239,305,104 eq-tokens/day @ 50% utilization (5539.5 tok/s)

1-Node Financial Break-Even:    168,962,963 tokens/day
Physical Feasibility on 1 Node:  True (Load at break-even = 47,309,630 eq-tok <= 239.31M cap)

STEP-FUNCTION VOLUME COMPARISON:
Volume (tokens/day)   API Cost/day   T_eq/day        Nodes Needed   Self-Host Cost/day   Optimal Choice
--------------------------------------------------------------------------------------------------------
10,000,000            $7.20          2,800,000       1              $121.65              API (cheaper)
25,000,000            $18.00         7,000,000       1              $121.65              API (cheaper)
50,000,000            $36.00         14,000,000      1              $121.65              API (cheaper)
75,000,000            $54.00         21,000,000      1              $121.65              API (cheaper)
100,000,000           $72.00         28,000,000      1              $121.65              API (cheaper)
150,000,000           $108.00        42,000,000      1              $121.65              API (cheaper)
168,962,963           $121.65        47,309,630      1              $121.65              Parity
200,000,000           $144.00        56,000,000      1              $121.65              Self-Host ($22.35 savings)
250,000,000           $180.00        70,000,000      1              $121.65              Self-Host ($58.35 savings)
================================================================================
```

### Command B: Enterprise Scale Evaluation (200 Million Tokens/Day)
```bash
.venv/bin/tokenwatt compare --model meta-llama/llama-3.1-70b-instruct --tokens-in 160M --tokens-out 40M --gpu "H100 NVL" --gpus 2 --precision fp16
```

### Real Terminal Output (Exact Verified Values)
```text
================================================================================
TOKENWATT INFERENCE ARCHITECTURE EVALUATION
================================================================================
Target Model:      meta-llama/llama-3.1-70b-instruct (70.0B params)
Workload:          160,000,000 prompt / 40,000,000 completion (200,000,000 total tok/day)
Computational Load:56,000,000 output-equivalent tokens/day (w_in = 0.10)
Serving Config:    FP16 Precision | 50.0% Target Utilization | PUE 1.25
Candidate Node:    2x H100 NVL (188 GB total VRAM, $5.07/hr on Vast.ai)
Selection Rule:    cheapest feasible offer with reliability >= 0.95 for GPU H100 NVL; 2 alternatives
================================================================================

1. FINANCIAL COST BREAKDOWN
--------------------------------------------------------------------------------
Metric                         OpenRouter API            Self-Hosted (Vast.ai)
--------------------------------------------------------------------------------
Daily Cost                     $144.00 / day             $121.65 / day
Monthly Cost (30-day)          $4320.00 / month           $3649.60 / month
Unit Cost ($/1M tokens)        $0.7200 / 1M              $0.6083 / 1M
Net Savings with Self-Host:    $22.35 / day ($670.40 / month) -> SELF-HOSTING IS CHEAPER

2. HARDWARE SIZING & CAPACITY
--------------------------------------------------------------------------------
Required VRAM (FP16 + 20%):    168.00 GB
Candidate Node VRAM:           188.00 GB (Sufficient Headroom: +20.00 GB)
Throughput:                    5539.5 output tokens/sec [PROXY]
Throughput Scope:              Aggregate output tokens/s per 2-GPU node (Offline batch)
Proxy Differences:             model: Llama 2 vs Llama 3.1, precision: FP8 vs FP16, GPU: H100 SXM vs H100 NVL
Throughput Source:             MLPerf Inference v4.0 (NVIDIA, 2x H100 SXM)
Source URL:                    https://raw.githubusercontent.com/mlcommons/inference_results_v4.0/main/closed/NVIDIA/results/DGX-H100_H100-SXM-80GBx2_TRT/llama2-70b-99.9/Offline/performance/run_1/mlperf_log_summary.txt
Node Capacity @ 50% Util:      239,305,104 eq-tokens/day
Discrete Nodes Required:       1 node(s) (2 GPUs total)

3. SUSTAINABILITY & EMISSIONS (Informational)
--------------------------------------------------------------------------------
Daily Electricity Draw:        13.65 kWh / day (409.50 kWh / month)
Daily Carbon Emissions:        4.75 kg CO2e / day (142.51 kg CO2e / month)
*Note: Vast.ai rental rates include power; electricity is not added to rental cost.
================================================================================
```

### Key Numbers to Highlight
- At **200,000,000 tokens/day**:
  - OpenRouter API: **$144.00 / day** ($4,320.00 / month).
  - Self-Hosted (2x H100 NVL): **$121.65 / day** ($3,649.60 / month).
  - **Net Savings: +$22.35 / day ($670.40 / month)** $\rightarrow$ **SELF-HOSTING IS CHEAPER!**
  - Unit rate drops from **$0.7200 / 1M** down to **$0.6083 / 1M**.
  - Capacity: The single 2-GPU node can serve up to **239,305,104 eq-tokens/day** at 50% utilization due to MLPerf-verified batched throughput (5,539.5 tok/s).
  - *(On 4x A100 SXM4 INT8 @ 580 tok/s, break-even occurs at **53,432,099 tok/day**, and 200M tok/day saves **$28.59/day** / **$857.60/month** across 3 nodes = 12 GPUs.)*

---

## 4:15 – 5:00 | Step 5: Natural Language AI Sizing Assistant

### Presenter Action
Demonstrate the AI Assistant (CLI `--provider rules` or Streamlit `"Sizing assistant (AI)"` tab with live `local-llm` Qwen2.5-3B on `127.0.0.1:8765/v1`). Explain that the LLM/rules layer only extracts structured parameters; Python computes all totals, audit formulas, costs, and memos deterministically.

### Command
```bash
.venv/bin/tokenwatt assist "We run Llama 3.1 70B for customer support. We process 20 million prompt tokens and 5 million completion tokens per day at 50% cluster utilization." --provider rules
```

### Real Terminal Output (Exact Verified Values)
```text
               AI Workload Sizing Assistant: Extracted Parameters               
┏━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Parameter               ┃ Extracted Value         ┃ Notes / Scope            ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ Model Identifier        │ meta-llama/llama-3.1-7… │ Extraction Method: rules │
│ Extracted Quantities    │ 20,000,000 in (day) /   │ Direct totals stated in  │
│                         │ 5,000,000 out (day)     │ text                     │
│ Daily Prompt Tokens     │ 20,000,000              │ Tier: medium             │
│ Daily Completion Tokens │ 5,000,000               │ Confidence: 98%          │
│ Audit Computation       │ 20,000,000 prompt       │ Computed by Python (SPEC │
│                         │ tokens/day (direct      │ 7.1)                     │
│                         │ daily total); 5,000,000 │                          │
│                         │ completion tokens/day   │                          │
│                         │ (direct daily total)    │                          │
│ Target Utilization      │ 50.0%                   │ Duty cycle assumption    │
│ Quantization Precision  │ FP16                    │ VRAM weighting basis     │
└─────────────────────────┴─────────────────────────┴──────────────────────────┘

╭────────────────── Generated Executive Infrastructure Memo ───────────────────╮
│ EXECUTIVE INFRASTRUCTURE MEMO FOR META-LLAMA/LLAMA-3.1-70B-INSTRUCT          │
│ ---------------------------------------------------------------------------- │
│ ----                                                                         │
│ Conclusion: MANAGED API RECOMMENDED (Below Break-Even Volume)                │
│                                                                              │
│ At a daily volume of 25,000,000 tokens/day (7,000,000 output-equivalent      │
│ tokens/day), managed OpenRouter API billing is more economical at $18.00/day │
│ ($540.00/month), saving $103.65/day ($3109.60/month) compared to renting     │
│ dedicated GPU instances ($121.65/day, $3649.60/month).                       │
│                                                                              │
│ Break-Even Threshold: Dedicated self-hosting only reaches financial parity   │
│ at 168,962,963 tokens/day (Physically achievable on 1 node).                 │
│ Environmental Footprint: Self-hosting would draw 13.65 kWh/day (4.75 kg      │
│ CO2e/day) under the configured grid emission factor.                         │
│                                                                              │
│ Action: Remain on managed API endpoints until token throughput approaches    │
│ break-even volume.                                                           │
╰──────────────────────────────────────────────────────────────────────────────╯
```

### Concluding Verbal Summary (4:50 - 5:00)
> *"In summary, TokenWatt proves that self-hosting is not a silver bullet. At 25 million tokens a day, managed APIs save thousands of dollars a month without operational overhead. But once your company scales past 169 million tokens per day on H100 NVL nodes, self-hosting unlocks predictable unit economics and real cost savings.*  
> *Thank you, and we welcome your questions!"*

---

## Live Presentation Fallback & Defense Plan

Presentations can face unexpected technical disruptions. TokenWatt is engineered with dual-redundancy architectural fallbacks:

```mermaid
flowchart TD
    subgraph Network_Failure_Defense["Fallback Plan A: Wi-Fi or API Outage"]
        NET_ERR["Wi-Fi Fails or Live API Down"] --> NET_ACT["Append --offline flag"]
        NET_ACT --> NET_RES["Loads data/samples/ and data/reference/ CSVs<br/>100% Deterministic & Zero Latency"]
    end

    subgraph LLM_Failure_Defense["Fallback Plan B: Local LLM Server Crash"]
        LLM_ERR["Local LLM Daemon Stopped or OOM"] --> LLM_ACT["Add --provider rules flag"]
        LLM_ACT --> LLM_RES["Runs src/tokenwatt/ai/rules.py grammar engine<br/>86.1% / 79-case Benchmark, ~4ms Execution"]
    end
```

### Fallback Plan A: Classroom / Conference Wi-Fi Fails
- **Symptom**: `tokenwatt sync` times out or reports network connection errors.
- **Immediate Mitigation**: Run `.venv/bin/tokenwatt sync --offline` (the Streamlit app also seeds offline automatically if `tokenwatt.db` is empty).
- **Why It Works**: The offline loader bypasses the network completely, reading directly from `data/samples/openrouter-2026-11-10.json` (118 models) and `data/samples/vastai-2026-11-10.json` (124 GPU offers), plus the three reference CSVs. All downstream CLI and UI analytics work identically.

### Fallback Plan B: Local LLM Daemon Unavailable or Out of VRAM
- **Symptom**: `tokenwatt assist` or Streamlit `"Local LLM"` fails to connect to `http://127.0.0.1:8765/v1` (or `scripts/run_local_llm.sh` isn't running).
- **Immediate Mitigation**: Pass `--provider rules` explicitly (or select `Rules only (no LLM)` / `Auto` in Streamlit, which falls back automatically):
  ```bash
  .venv/bin/tokenwatt assist "We process 20M prompt and 5M completion tokens on Llama 3.1 70B." --provider rules
  ```
- **Why It Works**: The role-tagged grammar extractor in `src/tokenwatt/ai/rules.py` executes in ~4 ms on CPU (`86.1%` / `68/79` across all 6 eval sets, `100%` on `heldout` and `blind4`), emits the exact same intermediate schema for `src/tokenwatt/ai/normalize.py`, and passes deterministic quantities directly to the Python sizing engine.

---

## Rapid Q&A Defense for Presentation Judges

1. **"Why is your break-even curve a step function?"**  
   *Defense:* Because GPUs are physical hardware servers rented in whole-card bundles (1x, 2x, 4x, 8x). You cannot rent 1.4 machines. As workload increases, cost stays flat until the node saturates ($C_{\text{node}}$), at which point you must provision another entire node ($\lceil T_{\text{eq}} / C_{\text{node}} \rceil$), causing a vertical cost jump.
2. **"Why do you discount prompt tokens by 90% ($w_{\text{in}} = 0.10$)?"**  
   *Defense:* Prompt prefill is parallel matrix multiplication that achieves 40–60% Model FLOPs Utilization (MFU) on modern GPUs. In contrast, completion decoding is sequential and memory-bandwidth bound, operating at only 5–15% MFU. It takes approximately 10 prompt tokens to consume the compute time of 1 generated token.
3. **"How do you ensure your AI assistant doesn't invent financial numbers or flip recommendations?"**  
   *Defense:* We strictly enforce SPEC Section 7.1: *"The LLM extracts, Python computes."* The LLM only copies raw stated quantities into JSON; `normalize.py` and `engine/` compute all costs, node counts, and break-even thresholds. Furthermore, `validate_extracted_payload()` rejects invalid payloads (2.5% fallback rate across 79 cases), and `verify_polished_memo_numbers()` + `verify_polished_memo_verdict()` verify both metric slot bindings and verdict consistency before any memo is displayed.
