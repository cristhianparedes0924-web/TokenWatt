"""TokenWatt dashboard: API vs self-hosted LLM cost, sizing and carbon.

Run:  streamlit run src/tokenwatt/app/streamlit_app.py
All math comes from tokenwatt.engine; this file only collects inputs and displays results.
"""

from __future__ import annotations

import json
import math
import os
import time
import urllib.request
from datetime import datetime
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from tokenwatt.app import data
from tokenwatt.app.explain import alpha_mix, math_rows
from tokenwatt.app.fmt import money, per_1m, short_tokens, tokens
from tokenwatt.engine.cost import compare
from tokenwatt.engine.sizing import node_capacity_per_day, nodes_needed, required_vram_gb
from tokenwatt.models import Assumptions, Workload
from tokenwatt.storage import find_feasible_offers

PRECISIONS = ["fp16", "bf16", "fp8", "int8", "int4", "awq"]
DEFAULT_MODEL = "meta-llama/llama-3.1-70b-instruct"
DEFAULT_GRID = 0.348

st.set_page_config(page_title="TokenWatt", page_icon="⚡", layout="wide")

st.html("""
<style>
[data-testid="stMain"] { background: #f6f8f6; }
[data-testid="stMainBlockContainer"] { max-width: 80rem; padding-top: 4rem; }
[data-testid="stSidebar"] { border-right: 1px solid #cedbd6; }
[data-testid="stSidebar"] h2 { font-size: 1.2rem; letter-spacing: -.025em; }
.tw-mast { background: #dcefe6; border-radius: 18px; padding: clamp(24px,4vw,54px);
  position: relative; overflow: hidden; isolation: isolate; color: #153e36; }
.tw-mast h1 { font: 550 clamp(2.7rem,5vw,4.7rem)/1.04 Georgia,serif;
  letter-spacing: -.065em; color: inherit; padding: 0; margin: 0; }
.tw-mast p { font-size: 1.02rem; line-height: 1.5; max-width: 34rem; margin: 12px 0 0; }
.tw-mast { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap;
  gap: 26px; background: linear-gradient(105deg,#e2f1e9,#f1f6ef); border: 1px solid #c9dacf; }
.tw-intro { flex: 1 1 230px; }
.tw-mix { display: flex; align-items: center; gap: 16px; }
.tw-ring { width: 86px; height: 86px; border-radius: 50%; display: grid; place-items: center; }
.tw-ring::after { content: ""; width: 62px; height: 62px; border-radius: 50%; background: #eff5ee; }
.tw-mix strong { display: block; font-size: 1.1rem; margin-bottom: 4px; }
.tw-key { display: block; font-size: .88rem; }
.tw-key::before { content: ""; display: inline-block; width: .55rem; height: .55rem;
  margin-right: .45rem; border-radius: 50%; background: var(--ink); }
.tw-memory { max-width: 44rem; padding: 4px 0 12px; }
.tw-memory-row { display: grid; grid-template-columns: 65px 1fr 78px; gap: 12px;
  align-items: center; margin: 9px 0; font-size: .86rem; }
.tw-memory-row b { text-align: right; font-variant-numeric: tabular-nums; }
.tw-track { background: #edf1f0; height: 10px; border-radius: 4px; overflow: hidden; }
.tw-track i { display: block; height: 100%; border-radius: inherit; }
.st-key-cost_sheet, .st-key-volume_sheet, .st-key-hardware_sheet {
  background: white; border: 1px solid #d5dfda; border-radius: 15px;
  padding: clamp(16px,2.5vw,30px); color: #192e31; }
.st-key-cost_sheet h3, .st-key-volume_sheet h3, .st-key-hardware_sheet h3 {
  color: #192e31; letter-spacing: -.03em; padding-top: 0; }
.st-key-api_quote, .st-key-gpu_quote { padding: 16px 20px; border-radius: 9px;
  border-top: 3px solid #246f83; background: #eef6f8; }
.st-key-gpu_quote { border-color: #ae652a; background: #faf3eb; }
[data-testid="stMetricValue"] { font-variant-numeric: tabular-nums; letter-spacing: -.04em; }
@media (max-width: 640px) {
  [data-testid="stMainBlockContainer"] { padding: 3.75rem .85rem 3rem; }
  .tw-mast { padding: 24px 20px; }
  .tw-ring { width: 60px; height: 60px; }
  .tw-ring::after { width: 42px; height: 42px; }
}
</style>
""")


def token_input(label: str, key: str, help_: str) -> int:
    value = st.number_input(label, min_value=0, step=1_000_000, format="%d", key=key, help=help_)
    st.caption(f"= {short_tokens(value)} tokens/day")
    return int(value)


def build_chart(w, res, offer, a, tps, log_x):
    """Break-even chart for the current input mix: API line vs self-host step function."""
    p_eff, dph = res.p_eff, offer.dph_total
    alpha = alpha_mix(w, a)
    cap = node_capacity_per_day(tps, a.utilization)
    be = res.breakeven_volume_1node
    v_now = res.t_total
    has_load = alpha > 0 and res.t_eq > 0
    show_be = res.feasible and has_load and math.isfinite(be)
    v_max = max(2 * v_now, min(1.4 * be, 20 * v_now) if show_be else 0)
    v_min = v_max / 1000 if log_x else 0.0
    to_m = 1e-6

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[v_min * to_m, v_max * to_m], y=[v_min * p_eff, v_max * p_eff], mode="lines",
                             name="API", fill="tozeroy", fillcolor="rgba(36,111,131,.09)",
                             hovertemplate="API · $%{y:,.2f}/day<extra></extra>", line=dict(color="#246f83", width=3)))
    if res.feasible and has_load:
        step_v = cap / alpha  # volume one node can serve
        n_steps = math.ceil(v_max / step_v)
        if n_steps <= 1500:
            # Engine rule: N = ceil(alpha V / C), so volume (k*step, (k+1)*step] costs (k+1) nodes
            # and volume 0 costs nothing.
            xs, ys = ([v_min * to_m], [0.0]) if v_min == 0 else ([], [])
            for k in range(max(0, int(v_min // step_v)), n_steps):
                lo, hi = max(k * step_v, v_min), min((k + 1) * step_v, v_max)
                xs += [lo * to_m, hi * to_m]
                ys += [(k + 1) * dph * 24] * 2
        else:  # very small throughput: sample instead of drawing every step
            vs = [v_min + (v_max - v_min) * i / 1500 for i in range(1501)]
            xs = [v * to_m for v in vs]
            ys = [nodes_needed(alpha * v, cap) * dph * 24 for v in vs]
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", name="GPU rental",
                                 hovertemplate="GPU rental · $%{y:,.2f}/day<extra></extra>",
                                 line=dict(color="#ae652a", width=3, dash="dash")))
        fig.add_trace(go.Scatter(x=[v_now * to_m], y=[res.self_cost_day], mode="markers", showlegend=False,
                                 marker=dict(color="#ae652a", size=11, line=dict(color="white", width=1.5)),
                                 hovertemplate="Self-host now: $%{y:,.2f}/day<extra></extra>"))
    fig.add_trace(go.Scatter(x=[v_now * to_m], y=[res.api_cost_day], mode="markers", showlegend=False,
                             marker=dict(color="#246f83", size=11, line=dict(color="white", width=1.5)),
                             hovertemplate="API now: $%{y:,.2f}/day<extra></extra>"))
    fig.add_vline(x=v_now * to_m, line=dict(color="#555", dash="dot"),
                  annotation_text="Your workload", annotation_position="top left")
    if show_be and be <= v_max:
        fig.add_trace(go.Scatter(
            x=[be * to_m], y=[dph * 24], mode="markers", name="1-node break-even",
            text=[f"1-node break-even {short_tokens(be)}/day"], textposition="top left",
            marker=dict(symbol="diamond", size=14, color="#2ca02c", line=dict(color="white", width=1.5)),
            hovertemplate="1-node break-even: %{x:,.1f}M tok/day, $%{y:,.2f}/day<extra></extra>"))
    fig.update_layout(
        template="plotly_white", plot_bgcolor="#f8faf9", paper_bgcolor="#ffffff", height=365, margin=dict(l=10, r=10, t=30, b=10),
        xaxis=dict(title="Daily tokens (millions)", type="log" if log_x else "linear"),
        yaxis=dict(title="USD per day", tickprefix="$"), legend=dict(orientation="h", y=-0.25),
        hovermode="x unified")
    fig.update_xaxes(showgrid=False, automargin=True)
    fig.update_yaxes(gridcolor="#dce5e2", automargin=True, rangemode="tozero")
    return fig, be, v_max, show_be


def data_panel(conn):
    """Freshness + sync controls. Always reachable, also when the catalog is empty."""
    st.subheader("Pricing data")
    fr = data.freshness(conn)
    when = datetime.fromisoformat(fr.last_sync).strftime("%Y-%m-%d %H:%M UTC") if fr.last_sync else "never"
    st.caption(f"Prices synced: **{when}** · source: **{fr.source}** · Catalog totals: {fr.n_models} models and {fr.n_offers} GPU offers")
    if st.button("Sync now", help="Fetch live OpenRouter and Vast.ai data. Cached data is kept if this fails."):
        with st.spinner("Contacting OpenRouter and Vast.ai..."):
            ok, msg = data.sync_live(conn)
        (st.success if ok else st.error)(msg if ok else f"{msg}. Cached data kept.")
        if ok:
            st.rerun()
    if st.button("Load offline sample data", help="Reload the saved sample files from data/samples (no network)."):
        st.info(data.sync_offline(conn))
        st.rerun()


def stop_with_message(conn, text):
    """Show an error plus the recovery controls, then end this run."""
    with st.sidebar:
        data_panel(conn)
    st.title("TokenWatt")
    st.error(text)
    st.stop()


conn = data.connect()
sb = st.sidebar
sb.header("Scenario settings")

models = data.self_hostable_models(conn)
if not models:
    stop_with_message(conn, "No models in the database. Use 'Load offline sample data' or 'Sync now' in the sidebar.")
gpus = data.gpu_names(conn)
if not gpus:
    stop_with_message(conn, "No GPU rental offers in the database. Use 'Load offline sample data' or 'Sync now'.")
ids = [m.id for m in models]

# first-run defaults (widgets use keys, so the AI tab can fill them)
ss = st.session_state
ss.setdefault("model_id", DEFAULT_MODEL if DEFAULT_MODEL in ids else ids[0])
if ss.model_id not in ids:
    ss.model_id = ids[0]
ss.setdefault("t_in", 20_000_000)
ss.setdefault("t_out", 5_000_000)
ss.setdefault("util", 0.50)
ss.setdefault("gpu", "A100 SXM4" if "A100 SXM4" in gpus else gpus[0])
if ss.gpu not in gpus:
    ss.gpu = gpus[0]
counts = data.gpu_counts(conn, ss.gpu)
if ss.get("n_gpus") not in counts:
    ss.n_gpus = 4 if (ss.gpu == "A100 SXM4" and 4 in counts) else counts[0]

# ---------------------------------------------------------------- sidebar
with sb:
    st.subheader("Workload")
    st.caption("Prompt tokens are the text you send. Completion tokens are the text the model generates.")
    model_id = st.selectbox("Model (from OpenRouter)", ids, key="model_id",
                            help="Only models with a known parameter count are listed; it drives VRAM sizing.")
    model = next(m for m in models if m.id == model_id)
    st.caption(f"{model.params_b:g}B params · API ${model.price_prompt * 1e6:.4f} in / ${model.price_completion * 1e6:.4f} out per 1M")
    t_in = token_input("Prompt tokens per day", "t_in", "Enter the daily total as a whole number.")
    t_out = token_input("Completion tokens per day", "t_out", "Type full numbers: 5000000 = 5M, 500000 = 500k.")

    st.subheader("Self-hosting node")
    gpu = st.selectbox("GPU type (Vast.ai offers)", gpus, key="gpu")
    counts = data.gpu_counts(conn, gpu)
    if ss.get("n_gpus") not in counts:
        ss.n_gpus = counts[0]
    n_gpus = st.selectbox("GPUs per node", counts, key="n_gpus")
    if ss.get("_prec_model") != model_id:  # new model: reset precision to its sensible default
        ss.precision = "int8" if model.params_b >= 30 else "fp16"
        ss._prec_model = model_id
    precision = st.selectbox("Precision", PRECISIONS, key="precision")

    with st.expander("Advanced settings and throughput"):
        util = st.slider("Target utilization", 0.05, 1.0, step=0.05, key="util")
        w_in = st.number_input("w_in (input-token weight)", 0.0, 1.0, 0.10, 0.01, format="%.2f",
                               help="Compute cost of one prompt token relative to one generated token (SPEC 3.2).")
        pue = st.number_input("PUE", 1.0, 3.0, 1.25, 0.05, format="%.2f", help="Data-center power overhead multiplier.")
        regions = data.grid_regions(conn)
        if regions:
            names = [r for r, _ in regions]
            region = st.selectbox("Grid region", names, index=names.index("US_AVERAGE") if "US_AVERAGE" in names else 0)
            grid = dict(regions)[region]
            st.caption(f"{grid:g} kg CO2e per kWh")
        else:
            region = "assumed"
            grid = st.number_input("Grid kg CO2e per kWh (no grid data; assumption)", 0.0, 2.0, DEFAULT_GRID, 0.01, format="%.3f")

        st.subheader("Throughput")
        tp = data.lookup_throughput(conn, gpu, model.params_b, n_gpus, model_id=model.id, precision=precision)
        has_bench = tp.tps is not None
        override = st.checkbox("Override throughput", value=not has_bench, disabled=not has_bench,
                               help="Replace the benchmark lookup with your own tokens/s per node. "
                                    "Always on when no benchmark exists for this selection.")
        if override or not has_bench:
            tps = st.number_input("Output tokens/s per node", 1.0, 1_000_000.0, float(tp.tps or 580.0), 10.0)
            label, detail, url = "user assumption", ("Entered by you." if has_bench else
                                                     "No benchmark for this selection: enter your own tokens/s."), None
        else:
            tps, label, detail, url = tp.tps, tp.label, tp.detail, tp.source_url
            st.metric("Output tokens/s per node", f"{tps:,.1f}")
        badge = {"verified": "🟢 verified", "proxy": "🟡 proxy", "user assumption": "🔴 user assumption"}[label]
        st.markdown(f"**{badge}**")
        st.caption(detail)
        if url:
            st.markdown(f"[Benchmark source]({url})")

    data_panel(conn)

# ---------------------------------------------------------------- main
daily_tokens = t_in + t_out
prompt_share = 100 * t_in / daily_tokens if daily_tokens else 0
ring_fill = (f"conic-gradient(#217365 {prompt_share}%, #97bbc5 0)" if daily_tokens else "#d7e1de")
st.html(f"""
<header class="tw-mast">
  <div class="tw-intro"><h1>TokenWatt</h1>
    <p>Compare API pricing and GPU rental costs for your AI workload.</p></div>
  <div class="tw-mix">
    <span class="tw-ring" style="background:{ring_fill}" aria-hidden="true"></span>
    <div><strong>{short_tokens(daily_tokens)} tokens per day</strong>
      <span class="tw-key" style="--ink:#217365">{short_tokens(t_in)} prompt</span>
      <span class="tw-key" style="--ink:#97bbc5">{short_tokens(t_out)} completion</span>
    </div>
  </div>
</header>
""")
tab_dash, tab_ai = st.tabs(["Dashboard", "Sizing assistant (AI)"])
res = None

with tab_dash:
    if t_in + t_out <= 0:
        st.warning("Enter a daily token volume above zero.")
    else:
        req = required_vram_gb(model.params_b, precision)
        offer, offer_note = data.pick_offer(conn, gpu, n_gpus, req)
        if offer is None:
            st.error(f"No {n_gpus}x {gpu} offer in the database. Try Sync now or another GPU count.")
        else:
            tdp, tdp_known = data.tdp_watts(conn, gpu)
            a = Assumptions(utilization=util, w_in=w_in, pue=pue, grid_kg_per_kwh=grid)
            w = Workload(float(t_in), float(t_out))
            res = compare(w, model, offer, model.params_b, precision, tps, tdp, a)
            reason = getattr(res, "infeasible_reason", None) or (
                None if res.feasible else
                f"{model.params_b:g}B at {precision} needs {res.required_vram_gb:,.1f} GB (with headroom) but the "
                f"{n_gpus}x {gpu} node has {offer.total_vram_gb:,.1f} GB. Pick more GPUs or a lower precision.")
            zero_load = res.feasible and res.t_eq <= 0

            with st.container(key="cost_sheet"):
                st.subheader("Cost comparison")
                st.caption(f"{model.name} · {short_tokens(t_in)} prompt and {short_tokens(t_out)} completion tokens per day")
                left, right = st.columns(2)
                c1 = left.container(key="api_quote")
                c2 = right.container(key="gpu_quote")
                c3 = st.container()
                c1.metric("API per day", money(res.api_cost_day))
                c1.caption(f"{money(res.api_cost_month)} per month (OpenRouter)")
                if res.feasible:
                    c2.metric(f"Self-host per day ({res.nodes} node{'s' if res.nodes != 1 else ''})", money(res.self_cost_day))
                    c2.caption(f"{money(res.self_cost_month)} per month (Vast.ai)")
                    diff = abs(res.savings_day)
                    if zero_load:
                        c3.info("Modelled compute load is zero (no output tokens and w_in = 0), so no GPU is needed.")
                    elif diff < 1e-4:
                        c3.info("**Parity:** API and self-hosting cost the same per day.")
                    elif res.cheaper == "api":
                        c3.success(f"**API is cheaper** by {money(diff)}/day ({money(diff * 30)}/month)")
                    else:
                        c3.success(f"**Self-hosting is cheaper** by {money(diff)}/day ({money(diff * 30)}/month)")
                else:
                    c2.metric("Self-host per day", "infeasible")
                    c3.error(f"**This GPU setup needs more memory.** {reason}")
                st.caption(f"API {per_1m(res.api_cost_per_1m)} per 1M tokens"
                           + (f" · self-host {per_1m(res.self_cost_per_1m)} per 1M" if res.feasible else "")
                           + f" · node: {offer.num_gpus}x {offer.gpu_name} at ${offer.dph_total:,.2f}/hr (Vast.ai)")
                if offer_note:
                    st.caption(offer_note)

                if not res.feasible:
                    fit = find_feasible_offers(conn, min_vram_gb=req).offer
                    if fit and fit.id and fit.total_vram_gb >= req:
                        st.button(
                            f"Try {fit.num_gpus} × {fit.gpu_name} ({fit.total_vram_gb:g} GB)",
                            on_click=ss.update, args=({"gpu": fit.gpu_name, "n_gpus": fit.num_gpus},),
                            help="Use this rental configuration and recalculate the comparison.",
                        )

            with st.container(key="volume_sheet"):
                st.subheader("Cost by daily volume")
                st.caption("The dotted line marks your workload. Each step in GPU rental cost adds another server." if res.feasible else "This curve shows API spending at your current mix of prompt and completion tokens.")
                log_x = st.checkbox("Log x-axis", value=False)
                fig, be, v_max, show_be = build_chart(w, res, offer, a, tps, log_x)
                st.plotly_chart(fig, width="stretch", theme=None)
                if not res.feasible:
                    st.caption("Self-host line and break-even point hidden: this node cannot hold the model.")
                elif zero_load:
                    st.caption("No self-host line: the modelled compute load is zero, so break-even is not defined.")
                elif not math.isfinite(be):
                    st.caption("The API price is zero here: no finite break-even.")
                else:
                    msg = f"1-node break-even at {tokens(be)} tokens/day. "
                    msg += ("One node can serve that volume." if res.breakeven_feasible_1node else
                            "But one node saturates before reaching it, so more nodes (or higher utilization) are needed first.")
                    if be > v_max:
                        msg += " The break-even point is beyond the plotted range."
                    st.caption(msg)

            with st.container(key="hardware_sheet"):
                st.subheader("Hardware and energy estimates")
                memory_scale = max(res.required_vram_gb, offer.total_vram_gb, 1)
                bars = []
                for name, gb, ink in [("Required", res.required_vram_gb, "#426e85"),
                                      ("Available", offer.total_vram_gb, "#719988")]:
                    bars.append(f'<div class="tw-memory-row"><span>{name}</span>'
                                f'<span class="tw-track"><i style="width:{100 * gb / memory_scale:.2f}%;'
                                f'background:{ink}"></i></span><b>{gb:,.1f} GB</b></div>')
                st.html('<div class="tw-memory"><strong>GPU memory per server</strong>' + "".join(bars) + "</div>")
                if res.feasible:
                    s2, s3, s4 = st.columns(3)
                    s2.metric("Nodes needed", f"{res.nodes}")
                    s2.caption(f"{res.nodes * offer.num_gpus} GPUs total")
                    s3.metric("Capacity per node", tokens(res.node_capacity_day))
                    s3.caption("output-equivalent tokens/day")
                    s4.metric("Daily compute demand", tokens(res.t_eq))
                    s4.caption("output-equivalent tokens/day")
                    e1, e2, e3 = st.columns(3)
                    e1.metric("Electricity (kWh/day)", f"{res.energy_kwh_day:,.2f}")
                    e2.metric(f"CO2e kg/day ({region})", f"{res.co2_kg_day:,.2f}")
                    e3.metric("CO2e kg/month", f"{res.co2_kg_day * 30:,.1f}")
                    note = "Informational (Scope 2). Vast.ai prices already include power, so this is not added to the cost."
                    if not tdp_known:
                        note += f" TDP for {gpu} is not in gpu_specs; 400 W assumed."
                    st.caption(note)

            with st.expander("Show the math"):
                st.caption("Every number above, with its formula (your inputs substituted) and the section of docs/SPEC.md. "
                           f"Throughput {tps:,.1f} tok/s is a **{label}**.")
                st.dataframe(pd.DataFrame(math_rows(w, model, offer, res, a, model.params_b, precision, tps, tdp)),
                             hide_index=True, width="stretch")


# ---------------------------------------------------------------- AI tab
def use_inputs():
    """Callback: copy the edited AI form into the sidebar widgets."""
    n = ss.get("ai_n", 0)
    ss.model_id = ss[f"ai_model_{n}"]
    ss.t_in = int(ss[f"ai_tin_{n}"])
    ss.t_out = int(ss[f"ai_tout_{n}"])
    ss.util = float(ss[f"ai_util_{n}"])
    ss._prec_model = ss.model_id  # keep the extracted precision instead of the model default
    ss.precision = ss[f"ai_prec_{n}"]
    ss.ai_applied = True


LOCAL_LLM_URL = "http://127.0.0.1:8765/v1"
SUMMARY_MD = data.ROOT / "docs" / "eval" / "SUMMARY.md"
PROVIDER_CHOICES = {
    "Auto (LLM if configured, else rules)": None,
    "Rules only (no LLM)": "rules",
    "Local LLM": "local-llm",
}


def configured_llm_url() -> str:
    """Return configured OpenAI-compatible local LLM URL without mutating os.environ."""
    return (os.environ.get("TOKENWATT_LLM_BASE_URL", LOCAL_LLM_URL) or "").strip()


def local_llm_reachable(base_url: str | None = None) -> bool:
    """True if an OpenAI-compatible local server answers with JSON on its /models endpoint."""
    base = (configured_llm_url() if base_url is None else base_url).strip().rstrip("/")
    if not base:
        return False
    try:
        with urllib.request.urlopen(base + "/models", timeout=0.7) as r:
            if r.status != 200:
                return False
            payload = json.loads(r.read(65536).decode("utf-8"))
            return isinstance(payload, dict) and ("data" in payload or "object" in payload)
    except Exception:
        return False


def finite_or(value, default):
    """float(value) if it is a finite number, else default (extractors may return None/NaN)."""
    try:
        v = float(value)
        return v if math.isfinite(v) else default
    except (TypeError, ValueError):
        return default


with tab_ai:
    st.markdown("Describe the workload in plain English. The extractor only turns text into the form below; "
                "**all sizing and cost math stays in Python.**")
    choice = st.radio("Extractor", list(PROVIDER_CHOICES), horizontal=True, key="ai_provider",
                      help="Rules need nothing installed. The local LLM is a free model on this computer.")
    selected_provider = PROVIDER_CHOICES[choice]
    llm_url = configured_llm_url()
    if selected_provider == "local-llm":
        if local_llm_reachable(llm_url):
            st.caption(f"Local model server found at {llm_url}")
        elif llm_url:
            st.warning(
                f"The local model is not reachable at {llm_url}. Start it in a terminal with "
                "`scripts/run_local_llm.sh`, then try again. Until then the rules extractor is used as a fallback."
            )
        else:
            st.warning(
                "No local model endpoint is configured (`TOKENWATT_LLM_BASE_URL` is empty). "
                "The rules extractor will be used as a fallback."
            )
    text = st.text_area("Workload description", key="ai_text",
                        placeholder="We run 10k customer-support chats a day on Llama 3.1 70B, 400 prompt and 100 completion tokens each...")
    if st.button("Extract workload", type="primary", disabled=not text.strip()):
        try:
            from tokenwatt.ai.extractor import extract_workload

            t0 = time.perf_counter()
            ss.ai_result = extract_workload(text, provider_name=selected_provider, conn=conn)
            ss.ai_elapsed = time.perf_counter() - t0
            ss.ai_asked = selected_provider
            ss.ai_n = ss.get("ai_n", 0) + 1
            ss.ai_applied = False
        except Exception as exc:  # extractor bug or provider failure must not break the page
            ss.pop("ai_result", None)
            st.error(f"Extraction failed ({type(exc).__name__}: {exc}). Use the sidebar form instead.")
    ex = ss.get("ai_result")
    if ex is None:
        st.info("No API key is needed: without one, a deterministic rules extractor runs locally. "
                "The sidebar form works on its own.")
    else:
        n = ss.ai_n
        method = str(getattr(ex, "extraction_method", "rules") or "rules")
        cause = getattr(ex, "fallback_cause", None) or getattr(ex, "fallback_reason", None)
        if method == "rules" and ss.get("ai_asked") == "local-llm":
            st.warning("**Fallback:** the local LLM did not give a usable answer"
                       + (f" ({cause})" if cause else "") + ", so the **rules** extractor ran instead.")
        elif method == "rules":
            st.success("Extractor used: **rules** (local, deterministic). No API key needed.")
        else:
            st.success(f"Extractor used: **LLM ({method})**. Rules are the automatic fallback if it fails.")
        raw_lat = getattr(ex, "latency_s", None)
        if raw_lat is None:
            raw_lat = getattr(ex, "latency_sec", None)
        lat = finite_or(raw_lat, ss.get("ai_elapsed"))
        st.caption(f"Latency: {lat:.2f} s" if lat is not None else "Latency: n/a")

        audit_f = getattr(ex, "audit_formula", None)
        if audit_f:
            st.info(f"**Audit Computation:** `{audit_f}`")
        raw_v = getattr(ex, "raw_volume", None)
        if raw_v and isinstance(raw_v, dict) and raw_v.get("kind") == "per_request":
            period_str = raw_v.get("period") or raw_v.get("requests_period") or "day"
            hrs = finite_or(raw_v.get("active_hours_per_day"), None)
            hours_str = f" over {hrs:g}h shift" if hrs else ""
            req_num = finite_or(raw_v.get("requests"), 0.0)
            in_req = finite_or(raw_v.get("prompt_tokens_per_request"), 0.0)
            out_req = finite_or(raw_v.get("completion_tokens_per_request"), 0.0)
            st.caption(f"**Extracted Quantities:** {req_num:g} req/{period_str}{hours_str} | "
                       f"{in_req:g} prompt / {out_req:g} completion tokens/req")

        # values that need the user's attention instead of crashing the form
        util_raw = finite_or(getattr(ex, "utilization", None), None)
        util_assumed = bool(getattr(ex, "utilization_assumed", False))
        t_in_raw = finite_or(getattr(ex, "tokens_in_per_day", None), None)
        t_out_raw = finite_or(getattr(ex, "tokens_out_per_day", None), None)
        model_raw = getattr(ex, "model_id", None)
        prec_raw = getattr(ex, "precision", None)

        missing_prompt = t_in_raw is None or t_in_raw <= 0
        missing_completion = t_out_raw is None or t_out_raw <= 0
        invalid_util = util_raw is None or not (0.05 <= util_raw <= 1.0)
        in_catalog = bool(model_raw and model_raw in ids)

        problems = []
        if invalid_util:
            problems.append("utilization is missing or outside 5%-100%")
        if missing_prompt and missing_completion:
            problems.append("no token volume was found (enter prompt and completion tokens)")
        elif missing_prompt:
            problems.append("prompt tokens per day are missing or 0 (enter prompt tokens)")
        elif missing_completion:
            problems.append("completion tokens per day are missing or 0 (enter completion tokens)")
        if not model_raw:
            problems.append("no model was recognised (select a model)")
        elif not in_catalog:
            problems.append(f"model '{model_raw}' is not in the catalog (select a model)")

        if util_assumed and not invalid_util:
            st.info("Utilization assumed at 50% (not stated in text). Adjust the slider below if your cluster target differs.")

        notes = getattr(ex, "notes", None)
        if notes:
            notes_str = str(notes).strip()
            is_benign_note = (
                notes_str.startswith("Extracted via")
                or notes_str.startswith("Audit:")
                or notes_str == "assumed 50%, not stated"
            )
            if problems and not is_benign_note:
                st.warning(f"Extractor note: {notes_str}")
            elif not is_benign_note:
                st.caption(f"Extractor note: {notes_str}")
            elif notes_str.startswith("Extracted via"):
                st.caption(notes_str)
        if problems:
            st.warning("Needs correction: " + "; ".join(problems) + ". Fix the fields below before applying.")
        st.caption("Edit anything that looks wrong, then apply it.")
        f1, f2 = st.columns(2)
        f1.selectbox("Model", ids, index=ids.index(model_raw) if in_catalog else ids.index(ss.model_id), key=f"ai_model_{n}")
        if not model_raw:
            f1.caption("⚠️ Needs correction: select a model from the catalog.")
        elif not in_catalog:
            f1.warning(f"Extracted model '{model_raw}' is not in the catalog (or has no known size); pick one.")
        prec_norm = str(prec_raw).strip().lower() if isinstance(prec_raw, str) else ""
        prec = prec_norm if prec_norm in PRECISIONS else "fp16"
        f2.selectbox("Precision", PRECISIONS, index=PRECISIONS.index(prec), key=f"ai_prec_{n}")
        t_in_val = max(0, int(round(t_in_raw))) if t_in_raw is not None else 0
        t_out_val = max(0, int(round(t_out_raw))) if t_out_raw is not None else 0
        f1.number_input("Prompt tokens per day", min_value=0, value=t_in_val,
                        step=1_000_000, format="%d", key=f"ai_tin_{n}")
        if missing_prompt:
            f1.caption("⚠️ Needs correction: enter prompt tokens per day.")
        f2.number_input("Completion tokens per day", min_value=0, value=t_out_val,
                        step=1_000_000, format="%d", key=f"ai_tout_{n}")
        if missing_completion:
            f2.caption("⚠️ Needs correction: enter completion tokens per day.")
        util_val = min(max(util_raw if util_raw is not None else 0.50, 0.05), 1.0)
        f1.slider("Utilization", 0.05, 1.0, util_val, 0.05, key=f"ai_util_{n}")
        if invalid_util:
            f1.caption("⚠️ Needs correction: set utilization between 5% and 100%.")
        elif util_assumed:
            f1.caption("Utilization assumed at 50% (not stated in text)")
        st.button("Use these inputs", on_click=use_inputs, help="Fills the sidebar and refreshes the dashboard.")
        if ss.get("ai_applied"):
            st.success("Sidebar updated. See the Dashboard tab.")
            if res is not None:
                try:
                    from tokenwatt.ai.memo import generate_memo

                    st.subheader("Memo")
                    st.caption("Memo from the engine result for the current sidebar inputs (numbers come only from the engine).")
                    st.code(generate_memo(res, None, model.name), language=None, wrap_lines=True)
                except Exception as exc:
                    st.warning(f"Memo unavailable ({type(exc).__name__}).")
            else:
                st.warning("No memo: the comparison could not be computed for these inputs.")

    with st.expander("How accurate is the extractor?"):
        if SUMMARY_MD.exists():
            st.markdown(SUMMARY_MD.read_text(encoding="utf-8"))
        else:
            st.caption("Evaluation summary not available yet (docs/eval/SUMMARY.md). Rules scored well on the "
                       "authors' own cases but poorly on fresh ones; treat extractions as drafts and check the form.")
