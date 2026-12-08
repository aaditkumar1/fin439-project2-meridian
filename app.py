"""Meridian Foundation portfolio committee app. Run: python -m streamlit run app.py"""
import json

import pandas as pd
import streamlit as st

from committee import (AS_OF, CATEGORY, SCENARIOS, TICKERS, Inputs, calculate, signal)

st.set_page_config(page_title="Meridian | Portfolio Committee", layout="wide")

RECOMMENDATION = """
**Recommendation: PILOT.** One quarter of paper monitoring, **0% live allocation**.

- **Paper portfolio:** 25% BIL / 0% IEF / 25% LQD / 50% VT. Allowed paper range: BIL 20–25%,
  IEF 0%, LQD 20–25%, VT 50–55%, only where the joint mix passes every screen.
- **Committee decision needed (S9 vs S7):** this mix lost 13.1% in calendar 2022. If the committee
  defines S9 as "worst 12-month loss no worse than 10%", no mix within the 25% turnover limit passes.
  The lowest-volatility mix that does is 60% BIL / 40% VT, which needs 60% turnover and committee approval.
  Track it on paper beside the primary mix.
- **Stop:** evidence fails its integrity check, or no grid mix passes every screen.
- **Escalate:** net headroom below 15 bp, a sleeve moves 10 pp or more between windows,
  turnover above 25%, worst 12-month loss beyond 10%, DGS10 at or above 5.00%.
"""


@st.cache_data
def run(inputs):
    return calculate(inputs)


def describe(row):
    if row is None:
        return {"Mandate verdict": "FAIL", "Failed rules": "No grid mix passes every rule"}
    return {"Mandate verdict": "PASS" if row["pass"] else "FAIL",
            "Failed rules": "; ".join(k for k, ok in row["rules"].items() if not ok) or "None",
            **{t: f"{row['weights'][t]:.1%}" for t in TICKERS},
            "Net return proxy": f"{row['net']:.2%}", "Headroom (bp)": f"{row['headroom_bp']:.1f}",
            "Volatility": f"{row['volatility']:.2%}", "Turnover": f"{row['turnover']:.1%}",
            "Worst 12-month": f"{row['worst_12m']:.1%}",
            "Worst calendar year": f"{row['worst_year_return']:.1%} ({row['worst_year']})"}


with st.sidebar:
    st.header("Scenario")
    scenario = st.selectbox("Case", [*SCENARIOS, "Custom"])
    if scenario == "Custom":
        with st.form("custom"):
            months = st.selectbox("Estimation window (monthly returns)", [60, 36])
            shift = st.number_input("VT return change (percentage points)", -25., 25., 0., .1)
            cost = st.number_input("Trading cost (bp of one-way traded notional)", 0., 500., 10., 1.)
            reserve = st.number_input("Minimum BIL reserve (%)", 3., 100., 3., 1.)
            cap = st.number_input("Allowed turnover (%; above 25 = committee-approved)", 25., 100., 25., 5.)
            loss = st.number_input("S9 worst 12-month loss limit (%; 0 = undefined)", 0., 50., 0., 1.)
            anchor = st.checkbox("Use DGS10 yield as IEF expected return")
            submitted = st.form_submit_button("Run custom scenario")
        if submitted:
            try:
                st.session_state.applied_inputs = Inputs(months, shift, cost, reserve, cap, loss, anchor)
            except ValueError as error:
                st.error(str(error))
        inputs = st.session_state.get("applied_inputs", SCENARIOS["Base"])
    else:
        inputs = SCENARIOS[scenario]

st.title("Meridian Foundation | Portfolio committee")
st.caption("AI use: built with ChatGPT Codex and Claude (see docs/validation-and-ai-use.md). "
           "The analysis and decision are the author's. Education, not investment advice. "
           f"Fictional $100M reserve • evidence snapshot {AS_OF} • returns through 2026-09-30")

try:
    rates = signal()
    result = run(inputs)
except (ValueError, OSError, KeyError) as error:
    st.error(f"STOP: input evidence unavailable or invalid. {error}")
    st.stop()

best = result["portfolios"]["Constrained"]
(st.success if best else st.error)(f"This run: {result['decision']}")
st.write(f"Applied inputs: {inputs.months} months · VT {inputs.vt_shift_pp:+g} pp · "
         f"{inputs.cost_bp:g} bp cost · BIL floor {inputs.reserve_pct:g}% · turnover cap "
         f"{inputs.turnover_cap_pct:g}% · S9 limit {inputs.loss_limit_pct:g}% (0 = undefined) · "
         f"IEF anchored to DGS10: {'yes' if inputs.ief_yield_anchor else 'no'} · "
         f"{result['feasible_grid_mixes']} eligible grid mixes")
if result["approval_diagnostic"]:
    d = result["approval_diagnostic"]
    st.warning("Lowest-volatility mix that fails only the turnover rule: "
               + " / ".join(f"{t} {d['weights'][t]:.0%}" for t in TICKERS)
               + f", turnover {d['turnover']:.0%}. Needs committee approval (S7).")

with st.expander("Committee recommendation (base evidence)", expanded=True):
    st.markdown(RECOMMENDATION)

verdicts, stress, triggers, mandate = st.tabs(
    ["Mandate verdicts", "Stress run", "Triggers and signal", "Mandate and data"])

with verdicts:
    st.dataframe(pd.DataFrame.from_dict(
        {name: describe(row) for name, row in result["portfolios"].items()}, orient="index"))
    st.caption("Equal weight and inverse volatility are the two transparent baselines; the 60/40 policy "
               "benchmark is the S4 reference. Turnover is measured from the benchmark as the assumed "
               "starting holdings. Worst 12-month and calendar-year returns use all 60 months, including 2022.")
    st.download_button("Download this run (JSON)",
                       json.dumps({"as_of": AS_OF, "signal": rates, "case": result}, indent=2),
                       "portfolio-run.json", "application/json")

with stress:
    cases = {}
    for label, entry in SCENARIOS.items():
        case = run(entry)
        row = case["portfolios"]["Constrained"]
        cases[label] = {"Type": CATEGORY[label], "Decision": case["decision"], **describe(row)}
    st.dataframe(pd.DataFrame.from_dict(cases, orient="index").fillna("—"))
    st.write("**Stop condition:** the process stops when the evidence fails its integrity check or no "
             "grid mix passes every screen (see the S9 and thesis-break rows).")

with triggers:
    st.subheader("Monitoring triggers for this run")
    st.dataframe(pd.DataFrame({"Fired": {k: "YES" if v else "no" for k, v in result["triggers"].items()}}))
    if result["window_shift_pp"] is not None:
        st.write(f"Largest sleeve change between the 60- and 36-month windows: "
                 f"{result['window_shift_pp']:.0f} percentage points.")
    st.subheader("Point-in-time signal: 10-year Treasury yield (DGS10)")
    st.metric("DGS10, ALFRED vintage " + rates["vintage"], f"{rates['yield_pct']:.2f}%",
              f"observed {rates['observation']}", delta_color="off")
    st.write("Rule: use the latest non-missing observation in the vintage, at most seven calendar days old. "
             "At or above 5.00%, review IEF and LQD before adding duration. In the "
             "'IEF anchored to DGS10 yield' stress, the yield replaces IEF's -1.79% historical mean as its "
             "expected return; the constrained mix does not change.")
    st.link_button("Open the archived vintage source", rates["source"])

with mandate:
    st.subheader("Mandate (adapted from Lab 13, Meridian Foundation)")
    st.table(pd.DataFrame({"Mandate": {
        "Objective": "CPI + 4% a year net of costs over rolling 5 years; screened as a 6.50% "
                     "first-year net expected-return proxy (2.5% assumed CPI)",
        "Universe": "BIL (Treasury bills), IEF (7-10y Treasuries), LQD (IG credit), VT (global equity)",
        "Benchmark": "60% VT / 40% LQD (S4); also the assumed starting holdings",
        "Risk measure": "Annualized sample volatility (minimized); worst 12-month and calendar-year "
                        "historical return reported for S9",
        "Limits": "Long-only, fully invested, 5-point grid; BIL >= 3% ($3M = 4 x $0.75M payouts); "
                  "turnover <= 25% without approval; 90% five-day liquidity; 8% single issuer "
                  "(diversified funds exempt)",
        "Open item": "S9 ('no calendar-year loss above 10%') has no measure or breach rule; the CIO must define it",
    }}))
    st.write(f"Returns: {result['sample']['first_return']} to {result['sample']['last_return']}, "
             "monthly adjusted closes (Yahoo Finance, archived with SHA-256 hashes). Mean monthly return "
             "x 12; sample covariance x 12. Transition cost = one-way turnover x cost rate, charged once. "
             "No taxes or market impact. See docs/data-card.md.")
