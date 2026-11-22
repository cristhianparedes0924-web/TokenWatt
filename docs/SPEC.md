# TokenWatt: Engineering Specification & Architecture Blueprint

**Document Version:** Draft v2 (Post-Orchestrator Review)  
**Status:** Draft v2, awaiting user approval  
**Author:** Requirements Lead (`agy8132`)  
**Date:** 2026-11-10  
**Target Repository:** `bus216f-team-project`

---

## Document Changelog (Draft v2 Updates)

- **Sizing Metric & Load Formulation**: Fixed throughput sizing definition. Acknowledged that serving throughput $\tau_{\text{node}}$ measures *output* token generation. Redefined cluster load in **output-equivalent tokens**: $T_{\text{eq}} = T_{\text{out}} + (w_{\text{in}} \times T_{\text{in}})$, introducing an explicit, user-configurable prompt-weight parameter $w_{\text{in}}$ (default $0.1$, labelled as an assumption to be updated as empirical measurements become available). Nodes provisioned is now $N = \lceil T_{\text{eq}} / C_{\text{node}} \rceil$.
- **Break-Even with Workload Mix**: Refined break-even analysis to explicitly account for prompt/completion mix ratios ($r_{\text{in}}, r_{\text{out}}$), deriving load factor $\alpha_{\text{mix}} = r_{\text{out}} + (w_{\text{in}} \times r_{\text{in}})$. Updated the step-function table to illustrate multi-node capacity jumps.
- **Reference Data Consistency**: Aligned all constants and schema names with `DATA.md` and reference CSV files:
  - Default grid carbon intensity updated to EPA national average $I_{\text{grid}} = 0.348\text{ kg CO}_2\text{e/kWh}$ (`US_AVERAGE` from `data/reference/grid_intensity.csv`, updated from $0.385$).
  - PUE baseline updated to $1.25$ (modern AI colocation standard documented in `DATA.md`).
  - GPU naming standardized to Vast.ai and `gpu_specs.csv` exact strings (`RTX 4090`, `A100 SXM4`, etc.).
  - Vast.ai endpoint URL aligned to `https://console.vast.ai/api/v0/bundles/?q={}`. Documented VRAM conversion from Vast.ai raw megabytes (`gpu_ram / 1024`).
- **Course & Educational Alignment**: Switched CLI interface framework from `click` to standard library `argparse` (taught in Lecture 01), retaining `rich` solely for tabular formatting. Replaced internal schema models with standard Python `dataclasses` (confining `pydantic` strictly to `src/tokenwatt/ai/` for LLM JSON extraction validation) to ensure code remains accessible and fully explainable for business analytics students.
- **Tone & Calibration**: Removed non-academic claims ("1.0.0-PROD", "Approved for Implementation", "100% coverage"). Updated worked-example throughputs to be explicitly labelled as *illustrative example inputs*, not empirical facts. Added open decision question regarding empirical Vast.ai self-benchmarking vs. published benchmark tables.

---

## 1. Target Users & Core Decision Questions

TokenWatt is an open-source capacity planning, FinOps, and sustainability analysis tool designed for teams deploying open-weight Large Language Models (LLMs). It evaluates the trade-offs between **paying per token through commercial APIs** (via OpenRouter) versus **renting dedicated cloud GPU instances** (via Vast.ai).

### Target Personas
1. **Engineering Manager / Tech Lead**: Evaluates when team query volume justifies provisioning dedicated GPU infrastructure rather than relying on commercial API tokens.
2. **AI Platform / Infrastructure Lead**: Sizes GPU clusters (GPU model, count, VRAM headroom, quantization precision) to support expected throughput and latency requirements.
3. **FinOps / Financial Analyst**: Compares fixed hourly instance rentals against variable per-token API billing, identifying break-even crossover points and unit costs per million tokens.
4. **Corporate Sustainability Lead**: Quantifies the operational electricity draw (kWh/day) and Scope 2 greenhouse gas emissions (kg CO2e/day) associated with self-hosted hardware.

### Core Decision Questions Answered
1. **Break-Even Crossover**: *"At our current and projected daily token volume, is it cheaper to pay per token on OpenRouter or rent dedicated GPU instances on Vast.ai?"*
2. **Hardware Sizing**: *"How many GPU nodes of a given specification (e.g., 2x A100 SXM4 or 1x RTX 4090) are required to fit model weights, maintain KV-cache headroom, and sustain our peak daily query load at 50% target utilization?"*
3. **Effective Marginal Unit Economics**: *"What is our effective cost per 1M processed tokens under both architectures across our specific prompt-to-completion token mix?"*
4. **Carbon & Energy Footprint**: *"What is the daily electrical energy draw (kWh/day) and carbon footprint (kg CO2e/day) of running our self-hosted inference cluster under realistic operational load factors?"*

---

## 2. Rigorous Glossary & Dimensional Units

| Term / Variable | Notation | Dimensional Units | Definition & Operational Context |
| :--- | :--- | :--- | :--- |
| **Input Tokens** | $T_{\text{in}}$ | $\text{tokens/day}$ | Total prompt tokens processed by the system in a 24-hour window. |
| **Output Tokens** | $T_{\text{out}}$ | $\text{tokens/day}$ | Total generation/completion tokens emitted by the LLM in a 24-hour window. |
| **Total Daily Tokens** | $T_{\text{total}}$ | $\text{tokens/day}$ | Sum of input and output tokens: $T_{\text{total}} = T_{\text{in}} + T_{\text{out}}$. |
| **Prompt Weight** | $w_{\text{in}}$ | $\text{dimensionless}$ | Compute cost of processing 1 prompt token relative to generating 1 output token. Default: $0.10$ *(assumption, to be updated with measured data)*. |
| **Output-Equivalent Tokens** | $T_{\text{eq}}$ | $\text{eq-tokens/day}$ | Standardized daily computational workload: $T_{\text{eq}} = T_{\text{out}} + (w_{\text{in}} \times T_{\text{in}})$. |
| **API Prompt Price** | $P_{\text{in}}$ | $\text{USD/token}$ | Unit price charged by OpenRouter per input token (`pricing.prompt`). |
| **API Completion Price** | $P_{\text{out}}$ | $\text{USD/token}$ | Unit price charged by OpenRouter per output token (`pricing.completion`). |
| **Effective API Price** | $P_{\text{eff}}$ | $\text{USD/token}$ | Volume-weighted average API cost: $P_{\text{eff}} = \text{Cost}_{\text{API}} / T_{\text{total}}$. |
| **Model Parameters** | $P_{\text{model}}$ | $\text{billions (B)}$ | Uncompressed parameter count of the model (e.g., 8.0 for 8B, 70.0 for 70B). |
| **Precision Factor** | $B_{\text{param}}$ | $\text{bytes/param}$ | Memory weight per parameter: $\text{FP16}=2.0$, $\text{INT8}=1.0$, $\text{INT4}=0.5$. |
| **VRAM Headroom Factor** | $H_{\text{vram}}$ | $\text{dimensionless}$ | Safety multiplier for KV-cache context and runtime CUDA context. Fixed standard: $1.20$ (20% buffer). |
| **Required VRAM** | $M_{\text{req}}$ | $\text{GB}$ | Minimum VRAM required: $M_{\text{req}} = P_{\text{model}} \times B_{\text{param}} \times 1.20$. |
| **Node VRAM** | $M_{\text{node}}$ | $\text{GB}$ | Aggregate VRAM per rented machine: $M_{\text{node}} = N_{\text{gpu}} \times M_{\text{gpu}}$. Converted from Vast.ai MB via $\text{MB}/1024$. |
| **Serving Throughput** | $\tau_{\text{node}}$ | $\text{output-tokens/s}$ | Aggregate generation throughput sustained by one node under continuous batching (e.g., vLLM). |
| **Target Utilization** | $U$ | $\text{fraction [0.05, 1.00]}$ | Average fraction of 24h capacity utilized to accommodate peak diurnal demand. Default: $0.50$. |
| **Daily Node Capacity** | $C_{\text{node}}$ | $\text{eq-tokens/day}$ | Effective daily output-equivalent capacity: $C_{\text{node}} = \tau_{\text{node}} \times 86,400 \times U$. |
| **Active Nodes Needed** | $N$ | $\text{nodes}$ | Integer count of discrete GPU machines rented: $N = \lceil T_{\text{eq}} / C_{\text{node}} \rceil$. |
| **Node Rental Rate** | $R_{\text{node}}$ | $\text{USD/hour}$ | Hourly rental price for the node from Vast.ai (`dph_total`). |
| **Self-Host Daily Cost** | $\text{Cost}_{\text{self}}$ | $\text{USD/day}$ | Daily rental cost: $\text{Cost}_{\text{self}} = N \times R_{\text{node}} \times 24$. |
| **Unit Cost per 1M** | $\text{Cost}_{\text{1M}}$ | $\text{USD / 10}^6\text{ tokens}$ | Normalized unit rate: $\text{Cost}_{\text{1M}} = \text{Cost}_{\text{daily}} / (T_{\text{total}} / 10^6)$. |
| **1-Node Break-Even Volume** | $V_{\text{be, 1-node}}$ | $\text{tokens/day}$ | Volume where API cost matches 1-node rental: $V_{\text{be, 1-node}} = (1 \times R_{\text{node}} \times 24) / P_{\text{eff}}$. |
| **Workload Load Factor** | $\alpha_{\text{mix}}$ | $\text{eq-tokens / token}$ | Load ratio for fixed prompt/completion mix: $\alpha_{\text{mix}} = r_{\text{out}} + (w_{\text{in}} \times r_{\text{in}})$. |
| **GPU Rated TDP** | $\text{TDP}_{\text{gpu}}$ | $\text{Watts (W)}$ | Thermal Design Power rating per individual GPU card from `gpu_specs.csv`. |
| **Server Load Factor** | $LF$ | $\text{dimensionless}$ | Empirical power draw scale accounting for idle baseline: $LF = 0.30 + (0.70 \times U)$. |
| **Power Usage Effectiveness**| $\text{PUE}$ | $\text{dimensionless}$ | Facility cooling and power overhead ratio. Modern default: $1.25$ (from `DATA.md`). |
| **Electricity Draw** | $E_{\text{daily}}$ | $\text{kWh/day}$ | Daily electrical energy consumed by the self-hosted cluster. |
| **Grid Carbon Intensity** | $I_{\text{grid}}$ | $\text{kg }\text{CO}_2\text{e/kWh}$ | Carbon emissions per unit electricity generated. Default: $0.348\text{ kg CO}_2\text{e/kWh}$ (`US_AVERAGE` from `grid_intensity.csv`). |

---

## 3. Mathematical Cost & Sizing Model

### 3.1. API Cost Formulation
For any workload defined by daily input tokens $T_{\text{in}}$ and output tokens $T_{\text{out}}$, evaluated against OpenRouter prices ($P_{\text{in}}$ and $P_{\text{out}}$ in USD/token):

$$\text{Cost}_{\text{API/day}} = (T_{\text{in}} \times P_{\text{in}}) + (T_{\text{out}} \times P_{\text{out}}) \quad [\text{USD/day}]$$

$$\text{Cost}_{\text{API/month}} = \text{Cost}_{\text{API/day}} \times 30 \quad [\text{USD/month}]$$

$$\text{Cost}_{\text{API/1M}} = \frac{\text{Cost}_{\text{API/day}}}{T_{\text{total}} / 10^6} \quad [\text{USD}/10^6\text{ tokens}]$$

$$P_{\text{eff}} = \frac{\text{Cost}_{\text{API/day}}}{T_{\text{total}}} \quad [\text{USD/token}]$$

### 3.2. Hardware Sizing & Output-Equivalent Capacity
LLM serving engines (such as vLLM) spend compute during two distinct phases:
1. **Prefill (Prompt Processing)**: Highly parallel matrix multiplication across input tokens.
2. **Decoding (Token Generation)**: Autoregressive, memory-bandwidth-bound sequential token generation. Generating an output token requires substantially more time and memory bandwidth than processing a prompt token.

Published benchmark throughputs $\tau_{\text{node}}$ measure **output token generation rate** [tokens/s]. To prevent over-sizing clusters by treating prompt tokens identically to completion tokens, TokenWatt standardizes the daily workload into **output-equivalent tokens**:

$$T_{\text{eq}} = T_{\text{out}} + (w_{\text{in}} \times T_{\text{in}}) \quad [\text{eq-tokens/day}]$$

where $w_{\text{in}}$ represents the relative computational burden of processing one input token relative to generating one output token. TokenWatt adopts an editable baseline default of $w_{\text{in}} = 0.10$ *(assumption, to be replaced by measured data)*.

#### VRAM Feasibility
$$M_{\text{req}} = P_{\text{model}} \times B_{\text{param}} \times 1.20 \quad [\text{GB}]$$

A candidate node with $N_{\text{gpu}}$ GPUs offering $M_{\text{gpu}}$ GB VRAM each ($M_{\text{gpu}} = \text{round}(\text{gpu\_ram}_{\text{MB}} / 1024)$) is feasible if and only if:
$$M_{\text{node}} = (N_{\text{gpu}} \times M_{\text{gpu}}) \ge M_{\text{req}}$$

#### Capacity & Node Provisioning
Given benchmark generation throughput $\tau_{\text{node}}$ [output-tokens/s] and target utilization $U \in [0.05, 1.00]$:

$$C_{\text{node}} = \tau_{\text{node}} \times 86,400 \times U \quad [\text{eq-tokens/day}]$$

$$N = \left\lceil \frac{T_{\text{eq}}}{C_{\text{node}}} \right\rceil \quad [\text{nodes}]$$

### 3.3. Self-Hosting Rental Cost
Let $R_{\text{node}}$ [USD/hour] be the total instance rental rate reported by Vast.ai (`dph_total`).

$$\text{Cost}_{\text{Self/day}} = N \times R_{\text{node}} \times 24 \quad [\text{USD/day}]$$

$$\text{Cost}_{\text{Self/month}} = \text{Cost}_{\text{Self/day}} \times 30 \quad [\text{USD/month}]$$

$$\text{Cost}_{\text{Self/1M}} = \frac{\text{Cost}_{\text{Self/day}}}{T_{\text{total}} / 10^6} \quad [\text{USD}/10^6\text{ tokens}]$$

$$\Delta_{\text{savings/day}} = \text{Cost}_{\text{API/day}} - \text{Cost}_{\text{Self/day}} \quad [\text{USD/day}]$$

### 3.4. Break-Even Volume Analysis (Fixed Mix Ratio)
Because cloud GPU instances are provisioned in integer units ($N \in \{1, 2, 3, \dots\}$), self-hosting costs follow a step function, whereas API costs scale continuously.

For a fixed prompt-to-completion workload mix:
$$r_{\text{in}} = \frac{T_{\text{in}}}{T_{\text{total}}}, \quad r_{\text{out}} = \frac{T_{\text{out}}}{T_{\text{total}}} = 1 - r_{\text{in}}$$

The effective API rate per token is $P_{\text{eff}} = (r_{\text{in}} \times P_{\text{in}}) + (r_{\text{out}} \times P_{\text{out}})$.  
The output-equivalent workload factor is:
$$\alpha_{\text{mix}} = r_{\text{out}} + (w_{\text{in}} \times r_{\text{in}}) \quad [\text{eq-tokens / token}]$$

1. **1-Node Financial Break-Even Volume**:
   The total daily token volume where 1 rented node matches API expenditure:
   $$V_{\text{be, 1-node}} = \frac{1 \times R_{\text{node}} \times 24}{P_{\text{eff}}} \quad [\text{tokens/day}]$$

2. **1-Node Physical Capacity Check**:
   At volume $V_{\text{be, 1-node}}$, the equivalent load on the node is $T_{\text{eq, be}} = \alpha_{\text{mix}} \times V_{\text{be, 1-node}}$. A single node can physically sustain this volume at utilization $U$ if and only if:
   $$T_{\text{eq, be}} \le C_{\text{node}}$$
   If $T_{\text{eq, be}} > C_{\text{node}}$, the node reaches throughput saturation before reaching financial break-even, indicating that self-hosting requires higher utilization or a more cost-effective GPU configuration.

3. **Multi-Node Step Function Curve**:
   For any daily token volume $V$, the required nodes and self-hosting cost are:
   $$N(V) = \left\lceil \frac{\alpha_{\text{mix}} \times V}{C_{\text{node}}} \right\rceil, \quad \text{Cost}_{\text{Self}}(V) = N(V) \times R_{\text{node}} \times 24$$
   Self-hosting is more economical whenever $\text{Cost}_{\text{Self}}(V) < (V \times P_{\text{eff}})$.

### 3.5. Energy & Carbon Footprint Modeling
> [!NOTE]
> **FinOps Scope Boundary**: Vast.ai hourly rental prices (`dph_total`) already include electricity costs charged by datacenter hosts. Power and carbon calculations below are **strictly informational** for Scope 2 sustainability reporting and are **not added** to rental costs.

1. **Dynamic Power Consumption**:
   $$LF = 0.30 + (0.70 \times U) \quad [\text{dimensionless}]$$

2. **Electrical Energy Draw**:
   $$E_{\text{daily}} = N \times N_{\text{gpu}} \times \left( \frac{\text{TDP}_{\text{gpu}}}{1000} \right) \times LF \times 24 \times \text{PUE} \quad [\text{kWh/day}]$$

3. **Scope 2 Carbon Dioxide Emissions**:
   $$\text{CO2}_{\text{daily}} = E_{\text{daily}} \times I_{\text{grid}} \quad [\text{kg CO}_2\text{e/day}]$$

---

### 3.6. Canonical Hand-Worked Examples (For Pytest Verification)

The following three examples establish exact floating-point test cases for unit testing. All throughput figures are explicitly designated as **illustrative example inputs**.

```
Reference Parameters:
- Input Token Weight (w_in): 0.10 (assumption, to be replaced by measured data)
- Workload Mix: 80% prompt / 20% completion (r_in = 0.80, r_out = 0.20)
- alpha_mix = 0.20 + (0.10 * 0.80) = 0.2800 eq-tokens / token
- Facility PUE: 1.25 (modern AI colocation standard)
- Grid Carbon Intensity: 0.3480 kg CO2e/kWh (US_AVERAGE from grid_intensity.csv)
```

#### Example 1: Small Workload (Llama-3.1-8B-Instruct)
- **Workload**: $T_{\text{in}} = 4,000,000$, $T_{\text{out}} = 1,000,000$ ($T_{\text{total}} = 5,000,000\text{ tok/day}$).
- **Output-Equivalent Load**: $T_{\text{eq}} = 1,000,000 + (0.10 \times 4,000,000) = \mathbf{1,400,000\text{ eq-tok/day}}$.
- **API Model**: `meta-llama/llama-3.1-8b-instruct`. $P_{\text{in}} = P_{\text{out}} = \$0.0000000550/\text{tok}$ ($\$0.055/1\text{M}$).
- **Node Specs**: 1x NVIDIA `RTX 4090` (24GB VRAM, 450W TDP), $R_{\text{node}} = \$0.3500/\text{hr}$.
- **Serving Parameters**: Precision FP16 ($B_{\text{param}}=2.0$). Illustrative throughput input $\tau_{\text{node}} = 100.0\text{ tok/s}$. $U = 0.50$.

| Step | Metric | Formula / Operation | Exact Value | Unit |
| :--- | :--- | :--- | :--- | :--- |
| **API** | API Daily Cost | $(4\text{M} \times 0.055/1\text{M}) + (1\text{M} \times 0.055/1\text{M})$ | **$0.2750** | USD/day |
| **API** | API Monthly Cost | $0.2750 \times 30$ | **$8.25** | USD/mo |
| **API** | Effective API $/tok | $\$0.2750 / 5,000,000$ | **$0.0000000550** | USD/tok |
| **VRAM** | Required VRAM | $8.0 \times 2.0 \times 1.20$ | **19.20** | GB |
| **VRAM** | VRAM Feasibility | $24.0 \ge 19.20$ | **True** (+4.80 GB headroom) | Boolean |
| **Capacity**| Node Capacity/day | $100.0 \times 86,400 \times 0.50$ | **4,320,000** | eq-tok/day |
| **Sizing** | Nodes Needed | $\lceil 1,400,000 / 4,320,000 \rceil = \lceil 0.3241 \rceil$ | **1** | node |
| **Self-Host**| Self-Host Daily Cost| $1 \times \$0.3500 \times 24$ | **$8.4000** | USD/day |
| **Self-Host**| Self-Host Monthly Cost| $8.4000 \times 30$ | **$252.00** | USD/mo |
| **Self-Host**| Self-Host $/1M | $\$8.4000 / (5\text{M} / 1\text{M})$ | **$1.6800** | USD/1M tok |
| **Delta** | Daily Savings | $\$0.2750 - \$8.4000$ | **-$8.1250** (API cheaper) | USD/day |
| **Break-Even**| 1-Node Break-Even Vol| $(1 \times 0.35 \times 24) / 0.0000000550$ | **152,727,273** | tok/day |
| **Break-Even**| 1-Node Physical Cap? | $152,727,273 \times 0.2800 = 42,763,636 > 4,320,000$ | **False** (1 node saturates) | Boolean |
| **Energy** | Daily Electricity | $1 \times 1 \times 0.450 \times 0.65 \times 24 \times 1.25$ | **8.78** (8.7750) | kWh/day |
| **Carbon** | Daily Emissions | $8.7750 \times 0.3480$ | **3.05** (3.0537) | kg CO2e/day |

---

#### Example 2: Medium Workload (Llama-3.1-70B-Instruct)
- **Workload**: $T_{\text{in}} = 20,000,000$, $T_{\text{out}} = 5,000,000$ ($T_{\text{total}} = 25,000,000\text{ tok/day}$).
- **Output-Equivalent Load**: $T_{\text{eq}} = 5,000,000 + (0.10 \times 20,000,000) = \mathbf{7,000,000\text{ eq-tok/day}}$.
- **API Model**: `meta-llama/llama-3.1-70b-instruct`. $P_{\text{in}} = P_{\text{out}} = \$0.0000007200/\text{tok}$ ($\$0.72/1\text{M}$).
- **Node Specs**: 2x NVIDIA `A100 SXM4` (160GB total VRAM, 400W TDP each), $R_{\text{node}} = \$1.6000/\text{hr}$.
- **Serving Parameters**: Precision INT8 ($B_{\text{param}}=1.0$). Illustrative throughput input $\tau_{\text{node}} = 580.0\text{ tok/s}$. $U = 0.50$.

| Step | Metric | Formula / Operation | Exact Value | Unit |
| :--- | :--- | :--- | :--- | :--- |
| **API** | API Daily Cost | $(20\text{M} \times 0.72/1\text{M}) + (5\text{M} \times 0.72/1\text{M})$ | **$18.0000** | USD/day |
| **API** | API Monthly Cost | $18.0000 \times 30$ | **$540.00** | USD/mo |
| **API** | Effective API $/tok | $\$18.0000 / 25,000,000$ | **$0.0000007200** | USD/tok |
| **VRAM** | Required VRAM | $70.0 \times 1.0 \times 1.20$ | **84.00** | GB |
| **VRAM** | VRAM Feasibility | $160.0 \ge 84.00$ | **True** (+76.00 GB headroom) | Boolean |
| **Capacity**| Node Capacity/day | $580.0 \times 86,400 \times 0.50$ | **25,056,000** | eq-tok/day |
| **Sizing** | Nodes Needed | $\lceil 7,000,000 / 25,056,000 \rceil = \lceil 0.2794 \rceil$ | **1** | node |
| **Self-Host**| Self-Host Daily Cost| $1 \times \$1.6000 \times 24$ | **$38.4000** | USD/day |
| **Self-Host**| Self-Host Monthly Cost| $38.4000 \times 30$ | **$1,152.00** | USD/mo |
| **Self-Host**| Self-Host $/1M | $\$38.4000 / (25\text{M} / 1\text{M})$ | **$1.5360** | USD/1M tok |
| **Delta** | Daily Savings | $\$18.0000 - \$38.4000$ | **-$20.4000** (API cheaper) | USD/day |
| **Break-Even**| 1-Node Break-Even Vol| $(1 \times 1.60 \times 24) / 0.0000007200$ | **53,333,333** | tok/day |
| **Break-Even**| 1-Node Physical Cap? | $53,333,333 \times 0.2800 = 14,933,333 \le 25,056,000$| **True** (1 node can serve) | Boolean |
| **Energy** | Daily Electricity | $1 \times 2 \times 0.400 \times 0.65 \times 24 \times 1.25$ | **15.60** (15.6000) | kWh/day |
| **Carbon** | Daily Emissions | $15.6000 \times 0.3480$ | **5.43** (5.4288) | kg CO2e/day |

---

#### Example 3: Large Workload (Llama-3.1-70B-Instruct at 250M tokens/day)
- **Workload**: $T_{\text{in}} = 200,000,000$, $T_{\text{out}} = 50,000,000$ ($T_{\text{total}} = 250,000,000\text{ tok/day}$).
- **Output-Equivalent Load**: $T_{\text{eq}} = 50,000,000 + (0.10 \times 200,000,000) = \mathbf{70,000,000\text{ eq-tok/day}}$.
- **API Model**: `meta-llama/llama-3.1-70b-instruct` ($P_{\text{in}} = P_{\text{out}} = \$0.0000007200/\text{tok}$).
- **Node Specs**: Same 2x NVIDIA `A100 SXM4` nodes ($R_{\text{node}} = \$1.6000/\text{hr}$, $\tau_{\text{node}} = 580.0\text{ tok/s}$, INT8).

| Step | Metric | Formula / Operation | Exact Value | Unit |
| :--- | :--- | :--- | :--- | :--- |
| **API** | API Daily Cost | $(200\text{M} \times 0.72/1\text{M}) + (50\text{M} \times 0.72/1\text{M})$ | **$180.0000** | USD/day |
| **API** | API Monthly Cost | $180.0000 \times 30$ | **$5,400.00** | USD/mo |
| **API** | Effective API $/tok | $\$180.0000 / 250,000,000$ | **$0.0000007200** | USD/tok |
| **Sizing** | Nodes Needed | $\lceil 70,000,000 / 25,056,000 \rceil = \lceil 2.7937 \rceil$ | **3** | nodes (6 GPUs total) |
| **Self-Host**| Self-Host Daily Cost| $3 \times \$1.6000 \times 24$ | **$115.2000** | USD/day |
| **Self-Host**| Self-Host Monthly Cost| $115.2000 \times 30$ | **$3,456.00** | USD/mo |
| **Self-Host**| Self-Host $/1M | $\$115.2000 / (250\text{M} / 1\text{M})$ | **$0.4608** | USD/1M tok |
| **Delta** | Daily Savings | $\$180.0000 - \$115.2000$ | **+$64.8000** (Self-Host saves!)| USD/day |
| **Break-Even**| 1-Node Break-Even Vol| $(1 \times 1.60 \times 24) / 0.0000007200$ | **53,333,333** | tok/day |
| **Break-Even**| 1-Node Physical Cap? | $53,333,333 \times 0.2800 = 14,933,333 \le 25,056,000$| **True** | Boolean |
| **Energy** | Daily Electricity | $3 \times 2 \times 0.400 \times 0.65 \times 24 \times 1.25$ | **46.80** (46.8000) | kWh/day |
| **Carbon** | Daily Emissions | $46.8000 \times 0.3480$ | **16.29** (16.2864) | kg CO2e/day |

---

## 4. Relational SQLite Data Model

TokenWatt maintains an embedded SQLite database (`tokenwatt.db`). All column names and foreign key references align directly with `DATA.md` and `data/reference/`.

```mermaid
erDiagram
    api_models ||--o{ throughput_benchmarks : "benchmarked on"
    gpu_specs ||--o{ gpu_offers : "specifies"
    gpu_specs ||--o{ throughput_benchmarks : "measured on"
    fetch_log ||--o{ gpu_offers : "logged in"

    api_models {
        text id PK "OpenRouter slug, e.g. meta-llama/llama-3.1-70b-instruct"
        text name "Display name"
        real params_b "Extracted parameter count in billions"
        integer context_length "Max token context window"
        real price_prompt "Price in USD per input token"
        real price_completion "Price in USD per output token"
        text provider "Upstream hosting provider"
        text updated_at "ISO-8601 timestamp"
    }

    gpu_specs {
        text gpu_name PK "Exact name from gpu_specs.csv (e.g. RTX 4090, A100 SXM4)"
        integer vram_gb "VRAM per card in GB"
        integer tdp_watts "Thermal Design Power rating in Watts"
        text source_url "Datasheet citation URL"
    }

    gpu_offers {
        integer id PK "Vast.ai offer contract ID"
        text gpu_name FK "Foreign key matching gpu_specs"
        integer num_gpus "GPU count in machine bundle"
        integer gpu_ram_mb "VRAM per GPU in Megabytes (raw from Vast.ai)"
        real total_vram_gb "Total VRAM in GB = round(num_gpus * gpu_ram_mb / 1024)"
        real dph_total "Total hourly rental rate in USD/hour"
        real reliability "Host reliability score [0.0 - 1.0]"
        text geolocation "Host country / region"
        text fetched_at "ISO-8601 timestamp"
    }

    throughput_benchmarks {
        integer id PK "Autoincrement primary key"
        text model_family "e.g. Llama 3.1"
        real params_b "Model size in billions"
        text precision "BF16, FP16, INT8, FP8, AWQ INT4"
        text gpu_name FK "Foreign key to gpu_specs"
        integer num_gpus "Number of GPUs utilized in benchmark"
        real tokens_per_second "Benchmark output generation throughput"
        text batch_concurrency_note "Batching and concurrency conditions"
        text quote "Verbatim quote containing throughput number"
        text source_url "Primary benchmark source URL"
        text retrieved "Date verified"
    }

    fetch_log {
        integer id PK "Autoincrement primary key"
        text endpoint "API URL polled"
        integer status_code "HTTP response status code"
        integer records_ingested "Number of records written"
        real latency_sec "Network duration in seconds"
        text timestamp "ISO-8601 timestamp"
    }

    ai_log {
        integer id PK "Autoincrement primary key"
        text prompt "Plain-English user workload text"
        text model_used "Model version used"
        text raw_response "Raw completion string"
        text parsed_json "Validated JSON payload"
        integer is_fallback "1 if non-LLM form fallback used, 0 if LLM"
        real latency_sec "Request latency in seconds"
        text timestamp "ISO-8601 timestamp"
    }
```

---

## 5. Software Package Layout & Architectural Separation

To keep the codebase accessible to business analytics students and ensure that students can explain every line, TokenWatt is organized as a clean Python package relying primarily on Python's standard library (`argparse`, `dataclasses`, `sqlite3`, `urllib.request`) alongside `rich` for formatting.

```
bus216f-team-project/
├── pyproject.toml              # Build config and dependencies
├── README.md                   # Quickstart instructions
├── tokenwatt.db                # Pre-seeded SQLite database snapshot
├── docs/
│   ├── SPEC.md                 # This engineering specification
│   ├── DATA.md                 # Data sources, API schemas, and reference citations
│   ├── eval/
│   │   └── workloads.json      # 20 hand-labeled NLP benchmark workloads
│   └── ai-log/                 # AI usage logs (transparency compliance)
│       └── agy8132.md
├── src/
│   └── tokenwatt/
│       ├── __init__.py         # Package entry
│       ├── models/             # Standard library dataclasses (NO pydantic here)
│       │   ├── __init__.py
│       │   ├── workload.py     # WorkloadInput, WorkloadMix
│       │   ├── hardware.py     # GPUSpec, GPUOffer, HardwareFit
│       │   └── comparison.py   # ComparisonResult, BreakEvenStep
│       ├── storage/            # SQLite schema initialization and query repository
│       │   ├── __init__.py
│       │   ├── schema.py       # DDL table creation statements
│       │   └── repository.py   # SQL query and insert routines
│       ├── fetchers/           # External API ingestion clients (urllib + backoff)
│       │   ├── __init__.py
│       │   ├── openrouter.py   # Ingests https://openrouter.ai/api/v1/models
│       │   └── vastai.py       # Ingests https://console.vast.ai/api/v0/bundles/?q={}
│       ├── engine/             # Pure mathematical calculation modules
│       │   ├── __init__.py
│       │   ├── sizing.py       # VRAM headroom, T_eq load, node capacity
│       │   ├── cost.py         # API cost, self-host cost, step-function solver
│       │   └── carbon.py       # TDP load factor, kWh/day, CO2 kg/day
│       ├── ai/                 # GenAI Sizing Assistant (pydantic used strictly here)
│       │   ├── __init__.py
│       │   ├── schemas.py      # Pydantic extraction schema
│       │   └── extractor.py    # Zero-shot LLM extractor with form fallback
│       ├── cli/                # argparse CLI interface with Rich formatting
│       │   ├── __init__.py
│       │   └── main.py         # Subcommands: sync, models, compare, breakeven
│       └── app/                # Streamlit graphical user interface
│           ├── __init__.py
│           └── streamlit_app.py
└── tests/
    ├── __init__.py
    ├── conftest.py             # Mock fixtures and in-memory test database
    ├── test_engine_cost.py     # Assertions on the 3 worked examples
    ├── test_engine_sizing.py   # Tests for VRAM fit, T_eq, and node ceilings
    ├── test_fetchers_mock.py   # Mocked tests verifying API parsing & error handling
    └── test_ai_eval.py         # Evaluation harness verifying workloads.json
```

---

## 6. CLI Command Specifications (`argparse` & `rich`)

As taught in Lecture 01, the command-line interface uses Python's standard `argparse` module for parsing flags, with `rich.table` and `rich.console` formatting terminal outputs.

### 6.1. `tokenwatt sync`
```bash
$ tokenwatt sync --source all
```
Synchronizes local SQLite catalog with live API endpoints, recording status and latency to `fetch_log`.

### 6.2. `tokenwatt models`
```bash
$ tokenwatt models --search llama
```
Queries `api_models` and outputs a formatted Rich table showing supported models, parameter sizes, and per-token pricing.

### 6.3. `tokenwatt compare`
```bash
$ tokenwatt compare --model meta-llama/llama-3.1-70b-instruct --tokens-in 20000000 --tokens-out 5000000 --utilization 0.50
```

**Formatted Console Output**:
```
================================================================================
TOKENWATT INFERENCE ARCHITECTURE EVALUATION
================================================================================
Target Model:      meta-llama/llama-3.1-70b-instruct (70.0B params)
Workload:          20,000,000 prompt / 5,000,000 completion (25,000,000 total tok/day)
Computational Load:7,000,000 output-equivalent tokens/day (w_in = 0.10)
Serving Config:    INT8 Precision | 50.0% Target Utilization | PUE 1.25
Candidate Node:    2x A100 SXM4 (160 GB total VRAM, $1.60/hr on Vast.ai)
================================================================================

1. FINANCIAL COST BREAKDOWN
--------------------------------------------------------------------------------
Metric                         OpenRouter API            Self-Hosted (Vast.ai)
--------------------------------------------------------------------------------
Daily Cost                     $18.0000 / day            $38.4000 / day
Monthly Cost (30-day)          $540.00 / month           $1,152.00 / month
Unit Cost ($/1M tokens)        $0.7200 / 1M              $1.5360 / 1M
Net Savings with Self-Host:    -$20.4000 / day (-$612.00 / month) -> API IS CHEAPER

2. HARDWARE SIZING & CAPACITY
--------------------------------------------------------------------------------
Required VRAM (INT8 + 20%):    84.00 GB
Candidate Node VRAM:           160.00 GB (Sufficient Headroom: +76.00 GB)
Throughput (Example Input):    580.0 output tokens/sec
Node Capacity @ 50% Util:      25,056,000 eq-tokens/day
Discrete Nodes Required:       1 node (2 GPUs total)

3. SUSTAINABILITY & EMISSIONS (Informational)
--------------------------------------------------------------------------------
Daily Electricity Draw:        15.60 kWh / day (468.00 kWh / month)
Daily Carbon Emissions:        5.43 kg CO2e / day (162.86 kg CO2e / month)
*Note: Vast.ai rental rates include power; electricity is not added to rental cost.
================================================================================
```

### 6.4. `tokenwatt breakeven`
```bash
$ tokenwatt breakeven --model meta-llama/llama-3.1-70b-instruct --gpu "A100 SXM4" --gpus 2 --prompt-ratio 0.80
```

**Formatted Console Output**:
```
================================================================================
BREAK-EVEN VOLUME ANALYSIS: meta-llama/llama-3.1-70b-instruct
================================================================================
Workload Mix:           80% prompt / 20% completion (alpha_mix = 0.2800 eq-tok/tok)
Effective API Price:    $0.0000007200 / token ($0.7200 / 1M)
1-Node 24h Rental:      $38.4000 / day (2x A100 SXM4 @ $1.60/hr)
1-Node Capacity:        25,056,000 eq-tokens/day @ 50% utilization (at 580 tok/s)

1-Node Financial Break-Even:    53,333,333 tokens/day
Physical Feasibility on 1 Node:  True (Load at break-even = 14,933,333 eq-tok <= 25.06M cap)

STEP-FUNCTION VOLUME COMPARISON:
Volume (tokens/day)   API Cost/day   T_eq/day        Nodes Needed   Self-Host Cost/day   Optimal Choice
--------------------------------------------------------------------------------------------------------
10,000,000            $7.20          2,800,000       1              $38.40               API (cheaper)
25,000,000            $18.00         7,000,000       1              $38.40               API (cheaper)
50,000,000            $36.00         14,000,000      1              $38.40               API (cheaper)
53,333,333            $38.40         14,933,333      1              $38.40               Parity
75,000,000            $54.00         21,000,000      1              $38.40               Self-Host ($15.60 savings)
100,000,000           $72.00         28,000,000      2              $76.80               API (cheaper due to step)
150,000,000           $108.00        42,000,000      2              $76.80               Self-Host ($31.20 savings)
200,000,000           $144.00        56,000,000      3              $115.20              Self-Host ($28.80 savings)
250,000,000           $180.00        70,000,000      3              $115.20              Self-Host ($64.80 savings)
================================================================================
```

---

## 7. AI Sizing Assistant Specification

The AI Sizing Assistant enables plain-English workload inputs without compromising calculation determinism.

### 7.1. Anti-Hallucination Design: Extraction Only
> [!IMPORTANT]
> The LLM is **strictly prohibited from doing arithmetic**. It extracts structured workload parameters into a validated Pydantic model (`WorkloadInput`). All sizing, cost, break-even, and carbon formulas execute entirely within Python modules in `src/tokenwatt/engine/`.

```mermaid
flowchart TD
    User["Plain-English Prompt:\n'We run 10k customer support chats/day on Llama 3.1 70B...'"] --> Assistant["AI Assistant (Gemini 2.5 Flash / Groq Free Tier)"]
    Assistant --> Schema["Validated Schema:\n- model_id\n- tokens_in_per_day\n- tokens_out_per_day\n- target_latency_s\n- utilization"]
    Schema --> PyEngine["Python Engine (Deterministic Math)\n- Sizing & VRAM fit\n- T_eq & node capacity\n- API & rental costs\n- Scope 2 emissions"]
    PyEngine --> Results["Exact Comparison Results & Charts"]
```

### 7.2. Fallback Mechanism & Audit Logging
1. **Free Tier Providers**: Defaults to Google Gemini API (`gemini-2.5-flash`) or Groq free tier (`llama-3.3-70b-versatile`).
2. **Deterministic Non-LLM Fallback**: If no API key is set, network connectivity is lost, or JSON extraction fails, TokenWatt falls back immediately to an interactive command-line form (or Streamlit sliders) with zero application failure.
3. **Audit Log**: Every query records prompt text, model version, raw output, parsed JSON, fallback flag, and latency to SQLite table `ai_log`.
4. **Evaluation Benchmark**: Tested against `docs/eval/workloads.json` (20 hand-labeled workload scenarios). Target pass rate: $\ge 90\%$.

---

## 8. Pytest Quality Assurance & Test Plan

1. **`test_engine_cost.py`**:
   - Asserts exact calculations for the 3 worked examples from Section 3.6:
     - Example 1 (Small): API cost $=\$0.2750$, $T_{\text{eq}} = 1,400,000$, nodes $=1$, self-host cost $=\$8.4000$, energy $=8.78\text{ kWh}$, CO2 $=3.05\text{ kg}$.
     - Example 2 (Medium): API cost $=\$18.0000$, $T_{\text{eq}} = 7,000,000$, nodes $=1$, self-host cost $=\$38.4000$, energy $=15.60\text{ kWh}$, CO2 $=5.43\text{ kg}$.
     - Example 3 (Large): API cost $=\$180.0000$, $T_{\text{eq}} = 70,000,000$, nodes $=3$, self-host cost $=\$115.2000$, energy $=46.80\text{ kWh}$, CO2 $=16.29\text{ kg}$, net savings $=+\$64.8000$.
   - Validates break-even calculations with fixed mix $\alpha_{\text{mix}}$.
2. **`test_engine_sizing.py`**:
   - Tests VRAM requirement formula across precisions: FP16 ($2\times$), INT8 ($1\times$), INT4 ($0.5\times$) with $1.20\times$ headroom factor.
   - Tests node ceiling calculation $\lceil T_{\text{eq}} / C_{\text{node}} \rceil$.
   - Asserts rejection of configurations where node VRAM is insufficient.
3. **`test_fetchers_mock.py`**:
   - Tests OpenRouter and Vast.ai parsers against saved JSON fixtures (`data/samples/`).
   - Verifies HTTP backoff and error handling for 429 and 500 status codes.
4. **`test_ai_eval.py`**:
   - Evaluates LLM extraction against `docs/eval/workloads.json` using mocked responses when running offline.

---

## 9. 4-Week Milestone Plan & 5-Minute In-Class Presentation Script

### 9.1. 4-Week Implementation Plan

| Week | Focus Area | Deliverables | Definition of Done (DoD) |
| :--- | :--- | :--- | :--- |
| **Week 1** | **Data Sourcing & Storage** | Ingestion fetchers for OpenRouter and Vast.ai, SQLite schema DDL, seed snapshot (`tokenwatt.db`). | `tokenwatt sync` updates local database with HTTP 200 OK; offline tests pass using bundled sample data. |
| **Week 2** | **Core Calculation Engine** | Sizing module ($T_{\text{eq}}$, VRAM fit), cost engine, step-function solver, carbon footprint model. | `pytest tests/test_engine_cost.py` passes all assertions on the 3 worked examples with zero arithmetic errors. |
| **Week 3** | **CLI & AI Sizing Assistant** | `argparse` CLI commands (`sync`, `models`, `compare`, `breakeven`), GenAI extractor with fallback, `ai_log`. | CLI outputs formatted Rich tables matching Section 6; AI extractor achieves $\ge 90\%$ accuracy on `workloads.json`. |
| **Week 4** | **Streamlit UI & Polish** | Interactive Streamlit web interface with sliders, break-even visual curves, rehearsal of 5-minute demo script. | Dashboard runs locally via `streamlit run src/tokenwatt/app/streamlit_app.py`; 5-minute presentation rehearsed. |

---

### 9.2. 5-Minute In-Class Presentation Script

- **Minute 0:00 - 1:00 | The Decision Problem & Arithmetic Trap**:
  *"Good morning. Every engineering team building with open-weight LLMs faces a fundamental FinOps choice: do we pay per token on OpenRouter, or rent dedicated GPUs on Vast.ai and host the model ourselves? Many teams make arithmetic errors—confounding monthly rates with daily rates by a factor of 30, or forgetting that generating output tokens takes roughly ten times more compute time than reading prompt tokens. We built **TokenWatt** to provide disciplined, verifiable capacity planning and carbon accounting for LLM infrastructure."*
- **Minute 1:00 - 2:00 | Live CLI Sizing & Cost Comparison**:
  *[Presenter shares terminal]*  
  *"Let's evaluate a realistic scenario: `tokenwatt compare --model meta-llama/llama-3.1-70b-instruct --tokens-in 20000000 --tokens-out 5000000 --utilization 0.5`. TokenWatt queries live OpenRouter token prices, calculates that 70B INT8 requires 84 GB VRAM with headroom, finds a 2x A100 SXM4 node on Vast.ai at $1.60/hr, and converts the prompt/completion load into output-equivalent tokens. At 25M tokens/day, the API costs $18.00/day, while the dedicated GPU node costs $38.40/day. The API is cheaper! Self-hosting at this volume would waste over $600 a month."*
- **Minute 2:00 - 3:00 | The Step-Function Break-Even & Carbon Footprint**:
  *"When does self-hosting become cheaper? Running `tokenwatt breakeven` reveals the step function. Because GPU instances cannot be rented in fractions, self-hosting only breaks even at 53.3 million tokens per day for this node. Beyond 150 million tokens per day, self-hosting savings exceed $30 to $64 per day. TokenWatt also computes Scope 2 environmental impact: that 2x A100 node draws 15.6 kWh/day, generating 5.43 kg of CO2e per day under US average grid intensity."*
- **Minute 3:00 - 4:00 | AI Sizing Assistant with Non-LLM Fallback**:
  *[Presenter opens Streamlit interface]*  
  *"Not every manager knows their exact daily token volume. In our Streamlit dashboard, a user can type in natural language: 'We process 20M prompt tokens and 5M completion tokens daily on Llama-3.1-70B.' Our AI Assistant extracts structured parameters into validated schemas. Crucially, the LLM performs zero arithmetic—all financial and sizing calculations remain strictly in Python, with an interactive form fallback if no API key is provided."*
- **Minute 4:00 - 5:00 | Architecture & Course Synthesis**:
  *"Under the hood, TokenWatt embodies the core skills of BUS216F: standard library argparse CLI, clean OOP dataclasses, pandas data processing, relational SQLite audit trails for API syncs and AI prompts, 100% reproducible pytest verification over our mathematical test cases, and a comprehensive evaluation benchmark over 20 real-world workloads."*

---

## 10. Risks, Decisions & Open Questions

### Operational & Technical Risks

| Risk Identifier | Severity | Likelihood | Impact Description | Concrete Mitigation Strategy |
| :--- | :--- | :--- | :--- | :--- |
| **R1: External API Availability** | High | Low | OpenRouter or Vast.ai endpoints become temporarily unreachable during demo. | Bundled SQLite database snapshot (`tokenwatt.db`) allows 100% of CLI and UI features to operate completely offline. |
| **R2: Spot Host Reliability** | Medium | Medium | Inexpensive consumer GPU offers on Vast.ai may have intermittent host availability. | Ingestion query filters for `reliability >= 0.95` and `inet_down >= 100 Mbps` before recommending offers. |
| **R3: Throughput Variability** | Medium | Medium | Actual generation throughput varies based on prompt length, KV-cache reuse, and batch size. | Throughput benchmark table is explicitly cited and editable; UI provides an interactive sensitivity slider ($\pm 50\%$). |
| **R4: LLM Key Absence** | Low | Low | Classroom evaluators may not have a Gemini or Groq API key configured. | Seamless fallback to interactive CLI and Streamlit input forms; GenAI key is completely optional. |

### Open Decision Question for the Team / User

> [!IMPORTANT]
> **Decision (user, 2026-11-10): Throughput Source = published, verified benchmarks only.**  
> The team will not rent any hardware. TokenWatt only reads public price lists (OpenRouter, Vast.ai) and
> models the rental hypothetically. Throughput rows must come from reachable published sources that contain
> the number (quote recorded in `throughput_benchmarks.csv`). Where no verified row exists for a
> model/GPU pair, the app says "no verified benchmark" and lets the user enter an assumed throughput,
> clearly labelled as an assumption. $w_{\text{in}}$ stays an editable assumption unless a published source
> gives prefill vs decode rates.
