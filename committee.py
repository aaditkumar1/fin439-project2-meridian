"""Meridian Foundation portfolio committee engine.

Weights, returns and losses are decimals unless a name ends in _pct, _pp or _bp.
Run `python committee.py --help` for the command-line options.
"""
import argparse
from dataclasses import asdict, dataclass, replace
from datetime import date
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from portfolio import (covariance_matrix, equal_weights, estimate_from_csv,
                       expected_return, grid_mixes, inverse_volatility_weights,
                       portfolio_volatility)

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
AS_OF = "2026-10-29"                      # decision snapshot (signal vintage date)
TICKERS = ("BIL", "IEF", "LQD", "VT")
BENCHMARK = dict(zip(TICKERS, (0, 0, .4, .6)))   # S4 policy benchmark = assumed starting holdings
TARGET = .065                             # 2.5% assumed CPI + 4% real (S2 proxy)
POLICY_TURNOVER = .25                     # S7: above this needs committee approval
S9_WORDING = .10                          # S9: "no calendar-year loss greater than 10%"
HEADROOM_TRIGGER_BP = 15
WINDOW_TRIGGER_PP = 10
PRICE_SHA = "73884b03b9c4cde97ca1c74a9d99eea2580b19b355641106310d1bd1666aacf7"
RATE_SHA = "8a9e5a870e7128be789391873b374ebf71abc33823a2f0f30788fcd1b03ca8fd"
EPS = 1e-10


@dataclass(frozen=True)
class Inputs:
    months: int = 60                # estimation window: 60 or 36 monthly returns
    vt_shift_pp: float = 0          # change to VT annual return estimate, percentage points
    cost_bp: float = 10             # trading cost, bp of one-way traded notional
    reserve_pct: float = 3          # minimum BIL weight, % (S3)
    turnover_cap_pct: float = 25    # one-way turnover allowed, % (25 = policy; higher = approved)
    loss_limit_pct: float = 0       # 0 = S9 undefined (report only); else worst 12-month loss limit, %
    ief_yield_anchor: bool = False  # True = replace IEF historical mean with the DGS10 signal

    def __post_init__(self):
        if self.months not in (36, 60):
            raise ValueError("Choose 36 or 60 months.")
        checks = (-25 <= self.vt_shift_pp <= 25, 0 <= self.cost_bp <= 500,
                  3 <= self.reserve_pct <= 100, 25 <= self.turnover_cap_pct <= 100,
                  self.loss_limit_pct == 0 or 5 <= self.loss_limit_pct <= 50)
        if not all(checks):
            raise ValueError("Input outside the approved stress range (see --help).")


# Standard stress run. Each case changes one thing from Base, except the
# approved-transition case, which tests the committee decision S9 forces.
SCENARIOS = {
    "Base": Inputs(),
    "Equity estimate +1 pp": Inputs(vt_shift_pp=1),
    "Equity estimate -1 pp": Inputs(vt_shift_pp=-1),
    "IEF anchored to DGS10 yield": Inputs(ief_yield_anchor=True),
    "Shorter window (36 months)": Inputs(months=36),
    "Trading cost 100 bp": Inputs(cost_bp=100),
    "S9 defined: 12-month loss <= 10%": Inputs(loss_limit_pct=10),
    "S9 defined + approved transition": Inputs(loss_limit_pct=10, turnover_cap_pct=100),
    "Thesis break: equity -7 pp": Inputs(vt_shift_pp=-7),
}
CATEGORY = {
    "Base": "Base", "Equity estimate +1 pp": "Estimates", "Equity estimate -1 pp": "Estimates",
    "IEF anchored to DGS10 yield": "Estimates + signal", "Shorter window (36 months)": "Window",
    "Trading cost 100 bp": "Costs", "S9 defined: 12-month loss <= 10%": "Constraints",
    "S9 defined + approved transition": "Constraints", "Thesis break: equity -7 pp": "Stop test",
}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def signal():
    """Point-in-time DGS10 from the archived ALFRED vintage. Fails closed."""
    path = DATA / "DGS10_2026-10-29.csv"
    if digest(path) != RATE_SHA:
        raise ValueError("Rate vintage integrity check failed.")
    frame = pd.read_csv(path, dtype=str)
    rows = [(date.fromisoformat(d), float(v)) for d, v in
            zip(frame["observation_date"], frame["DGS10_20261029"]) if v not in ("", ".")]
    observed, value = max(rows)
    lag = (date.fromisoformat(AS_OF) - observed).days
    if not math.isfinite(value) or not 0 <= lag <= 7:
        raise ValueError("Rate observation is outside the permitted vintage boundary.")
    return {"vintage": AS_OF, "observation": observed.isoformat(), "yield_pct": value,
            "review_threshold_pct": 5, "duration_review": value >= 5,
            "source": "https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=DGS10&vintage_date=2026-10-29"}


def monthly_history():
    """All 60 monthly returns (Oct 2021 - Sep 2026), used for the loss history only.

    Returns the return matrix (months x TICKERS) and the row positions of each
    complete calendar year (2022-2025).
    """
    path = DATA / "prices.csv"
    if digest(path) != PRICE_SHA:
        raise ValueError("Price snapshot integrity check failed.")
    prices = pd.read_csv(path, parse_dates=["Date"]).set_index("Date")[list(TICKERS)]
    returns = prices.pct_change(fill_method=None).iloc[1:]
    years = returns.index.year.to_numpy()
    complete = {int(y): np.flatnonzero(years == y) for y in np.unique(years)
                if (years == y).sum() == 12}
    return {"returns": returns.to_numpy(), "years": complete}


def loss_history(weights, history):
    """Worst trailing 12-month and worst complete calendar-year return.

    Constant weights rebalanced monthly; returns are compounded. The full 60-month
    history is always used so a shorter estimation window cannot hide 2022.
    """
    monthly = history["returns"] @ np.array([weights[t] for t in TICKERS])
    growth = np.log1p(monthly)
    rolling = np.exp(np.convolve(growth, np.ones(12), "valid")) - 1
    by_year = {y: float(np.expm1(growth[rows].sum())) for y, rows in history["years"].items()}
    worst_year = min(by_year, key=by_year.get)
    return {"worst_12m": float(rolling.min()), "worst_year": worst_year,
            "worst_year_return": by_year[worst_year]}


def assess(weights, sleeves, covariance, inputs, history):
    turnover = sum(abs(weights[t] - BENCHMARK[t]) for t in TICKERS) / 2
    gross = expected_return(weights, sleeves)
    cost = turnover * inputs.cost_bp / 10000          # one-time, charged to year one
    net = gross - cost
    losses = loss_history(weights, history)
    cap = inputs.turnover_cap_pct / 100
    rules = {
        "Long-only and fully invested": min(weights.values()) >= -EPS
                                        and abs(sum(weights.values()) - 1) <= EPS,
        "Net return proxy >= 6.50%": net >= TARGET - EPS,
        f"BIL reserve >= {inputs.reserve_pct:g}%": weights["BIL"] >= inputs.reserve_pct / 100 - EPS,
        (f"Turnover <= {inputs.turnover_cap_pct:g}%"
         + (" (policy)" if cap <= POLICY_TURNOVER + EPS else " (committee-approved)")): turnover <= cap + EPS,
        "Five-day liquidity >= 90% (assumed)": sum(weights.values()) >= .90 - EPS,
        "Direct company exposure <= 8% (ETF exemption)": True,
    }
    if inputs.loss_limit_pct:
        rules[f"Worst 12-month loss <= {inputs.loss_limit_pct:g}% (S9 as defined)"] = (
            losses["worst_12m"] >= -inputs.loss_limit_pct / 100 - EPS)
    return {"weights": weights, "gross": gross, "cost": cost, "net": net,
            "headroom_bp": (net - TARGET) * 10000,
            "volatility": portfolio_volatility(weights, sleeves, covariance),
            "turnover": turnover, **losses, "rules": rules, "pass": all(rules.values())}


def estimates(inputs):
    sleeves, corr, sample = estimate_from_csv(DATA / "prices.csv", last_36=inputs.months == 36)
    if tuple(sleeves) != TICKERS or sample["last_return"] != "2026-09-30":
        raise ValueError("Unexpected portfolio data boundary.")
    sleeves["VT"]["return"] += inputs.vt_shift_pp / 100
    if inputs.ief_yield_anchor:
        sleeves["IEF"]["return"] = signal()["yield_pct"] / 100
    return sleeves, corr, sample


def solve(inputs, history):
    """Score both baselines and the benchmark, then search the 5-point grid."""
    sleeves, corr, sample = estimates(inputs)
    covariance = covariance_matrix(sleeves, corr)
    baselines = {"Equal weight": equal_weights(sleeves),
                 "Inverse volatility": inverse_volatility_weights(sleeves),
                 "Policy benchmark": dict(BENCHMARK)}
    rows = {name: assess(w, sleeves, covariance, inputs, history) for name, w in baselines.items()}
    best, exception, feasible = None, None, 0
    for weights in grid_mixes(TICKERS):
        candidate = assess(weights, sleeves, covariance, inputs, history)
        if candidate["pass"]:
            feasible += 1
            if best is None or candidate["volatility"] < best["volatility"] - EPS:
                best = candidate
        # Diagnostic: lowest-volatility mix that fails only the turnover rule.
        if all(ok for rule, ok in candidate["rules"].items() if not rule.startswith("Turnover")):
            if exception is None or candidate["volatility"] < exception["volatility"] - EPS:
                exception = candidate
    rows["Constrained"] = best
    return {"sample": sample, "estimates": sleeves, "portfolios": rows,
            "feasible_grid_mixes": feasible, "approval_diagnostic": exception if best is None else None}


def calculate(inputs):
    history = monthly_history()
    result = solve(inputs, history)
    best = result["portfolios"]["Constrained"]
    if best is None:
        decision = ("STOP: turnover approval required" if result["approval_diagnostic"]
                    else "STOP: no grid mix clears the modeled screens")
    elif best["turnover"] > POLICY_TURNOVER + EPS:
        decision = "PILOT: needs committee turnover approval (S7); live allocation 0%"
    else:
        decision = "PILOT: paper only; live allocation 0%"
    # Window-stability trigger: rerun with the other window (60 <-> 36 months).
    other = solve(replace(inputs, months=96 - inputs.months), history)["portfolios"]["Constrained"]
    shift = (None if best is None or other is None else
             100 * max(abs(best["weights"][t] - other["weights"][t]) for t in TICKERS))
    rates = signal()
    triggers = {
        "Net headroom below 15 bp": best is not None and best["headroom_bp"] < HEADROOM_TRIGGER_BP,
        "Sleeve moves >= 10 pp between 60- and 36-month windows":
            shift is None or shift >= WINDOW_TRIGGER_PP,
        "Turnover above the 25% policy limit": best is not None and best["turnover"] > POLICY_TURNOVER + EPS,
        "Worst 12-month historical loss beyond 10% (S9 wording)":
            best is not None and best["worst_12m"] < -S9_WORDING - EPS,
        "DGS10 at or above 5.00% (duration review)": rates["duration_review"],
        "No eligible portfolio (stop)": best is None,
    }
    return {"inputs": asdict(inputs), **result, "window_shift_pp": shift,
            "decision": decision, "triggers": triggers}


def suite():
    return {"as_of": AS_OF, "signal": signal(),
            "cases": {name: calculate(inputs) for name, inputs in SCENARIOS.items()}}


# ---------- readable output ----------

def _w(row):
    return " / ".join(f"{100 * row['weights'][t]:.1f}".replace(".0", "") for t in TICKERS)


def _rules_failed(row):
    return "; ".join(rule for rule, ok in row["rules"].items() if not ok) or "None"


def portfolio_table(case):
    lines = ["| Portfolio | BIL / IEF / LQD / VT (%) | Net return proxy | Volatility | Turnover "
             "| Worst 12-month return | Worst calendar year | Mandate verdict | Failed rules |",
             "|---|---|---:|---:|---:|---:|---:|---|---|"]
    for name, row in case["portfolios"].items():
        if row is None:
            lines.append(f"| {name} | none eligible | | | | | | FAIL | No grid mix passes every rule |")
            continue
        lines.append(
            f"| {name} | {_w(row)} | {row['net']:.2%} | {row['volatility']:.2%} | {row['turnover']:.1%} "
            f"| {row['worst_12m']:.1%} | {row['worst_year_return']:.1%} ({row['worst_year']}) "
            f"| {'PASS' if row['pass'] else 'FAIL'} | {_rules_failed(row)} |")
    return "\n".join(lines)


def stress_table(cases):
    lines = ["| Stress | Type | Constrained BIL / IEF / LQD / VT (%) | Net | Headroom (bp) | Volatility "
             "| Turnover | Worst 12-month | Decision |", "|---|---|---|---:|---:|---:|---:|---:|---|"]
    for name, case in cases.items():
        row = case["portfolios"]["Constrained"]
        if row is None:
            diag = case["approval_diagnostic"]
            note = (f"none within limits (approval candidate {_w(diag)}, turnover {diag['turnover']:.0%})"
                    if diag else "none")
            lines.append(f"| {name} | {CATEGORY[name]} | {note} | | | | | | {case['decision']} |")
        else:
            lines.append(f"| {name} | {CATEGORY[name]} | {_w(row)} | {row['net']:.2%} | {row['headroom_bp']:.1f} "
                         f"| {row['volatility']:.2%} | {row['turnover']:.0%} | {row['worst_12m']:.1%} "
                         f"| {case['decision']} |")
    return "\n".join(lines)


def markdown_report(data):
    base = data["cases"]["Base"]
    s, est = data["signal"], base["estimates"]
    fired = [k for k, v in base["triggers"].items() if v]
    return f"""# Visible executed output

Generated by `python committee.py --suite --write` from the files in `data/`. Evidence snapshot {data['as_of']};
monthly returns {base['sample']['first_return']} to {base['sample']['last_return']}. Fictional Meridian
Foundation mandate. Education, not investment advice.

**Base decision: {base['decision']}**

## Inputs (Base, 60 monthly returns, annualized)

| Sleeve | ETF | Expected return (mean x 12) | Volatility (sample, x sqrt 12) |
|---|---|---:|---:|
| Treasury bills (reserve) | BIL | {est['BIL']['return']:.2%} | {est['BIL']['volatility']:.2%} |
| 7-10 year Treasuries | IEF | {est['IEF']['return']:.2%} | {est['IEF']['volatility']:.2%} |
| Investment-grade credit | LQD | {est['LQD']['return']:.2%} | {est['LQD']['volatility']:.2%} |
| Global equity | VT | {est['VT']['return']:.2%} | {est['VT']['volatility']:.2%} |

Hurdle 6.50% (2.5% assumed CPI + 4%). Trading cost 10 bp of one-way traded notional, charged once in
year one. Turnover is measured from the 40% LQD / 60% VT policy benchmark, used as the assumed starting holdings.

## Base case: baselines, benchmark and constrained portfolio

{portfolio_table(base)}

Worst 12-month and calendar-year returns use all 60 months (they include 2022). They are reported, not
screened, in Base because S9 has no agreed definition.

## Stress run

{stress_table(data['cases'])}

## Point-in-time signal

DGS10 (10-year Treasury constant-maturity yield, Board of Governors H.15 via ALFRED), vintage {s['vintage']},
observation {s['observation']}: **{s['yield_pct']:.2f}%**. Duration review at or above
{s['review_threshold_pct']:.2f}%: **{'ON' if s['duration_review'] else 'OFF'}**. In the "IEF anchored to DGS10 yield"
stress, this yield replaces IEF's {est['IEF']['return']:.2%} historical mean as its expected return.

## Monitoring triggers fired in Base

{chr(10).join(f'- {k}' for k in fired) or '- None'}
"""


def compare_table(base, case):
    """Before/after table for the Locked Changed-Input Record."""
    def cells(c):
        row = c["portfolios"]["Constrained"]
        if row is None:
            return ["none eligible", "", "", "", "", "", c["decision"]]
        return [_w(row), f"{row['net']:.4%}", f"{row['headroom_bp']:.1f}", f"{row['volatility']:.4%}",
                f"{row['turnover']:.1%}", f"{row['worst_12m']:.1%}", c["decision"]]
    head = ["Run", "Inputs", "Constrained BIL / IEF / LQD / VT (%)", "Net return proxy",
            "Headroom (bp)", "Volatility", "Turnover", "Worst 12-month", "Decision"]
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for label, c in (("Before (Base)", base), ("After", case)):
        out.append("| " + " | ".join([label, json.dumps(c["inputs"])] + cells(c)) + " |")
    out.append(f"\nFeasible grid mixes: before {base['feasible_grid_mixes']}, after {case['feasible_grid_mixes']}.")
    diag = case["approval_diagnostic"]
    if diag:
        out.append(f"Lowest-volatility mix failing only turnover: {_w(diag)}, turnover {diag['turnover']:.0%}.")
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description="Meridian portfolio committee engine.")
    parser.add_argument("--suite", action="store_true", help="Run the standard stress cases.")
    parser.add_argument("--write", action="store_true",
                        help="With --suite: write visible-output.json and docs/visible-output.md.")
    parser.add_argument("--months", type=int, default=60, help="36 or 60 monthly returns.")
    parser.add_argument("--vt-shift-pp", type=float, default=0, help="VT return change, percentage points.")
    parser.add_argument("--cost-bp", type=float, default=10, help="Trading cost, bp of one-way traded notional.")
    parser.add_argument("--reserve-pct", type=float, default=3, help="Minimum BIL weight, percent.")
    parser.add_argument("--turnover-cap-pct", type=float, default=25, help="Allowed one-way turnover, percent.")
    parser.add_argument("--loss-limit-pct", type=float, default=0,
                        help="S9 definition: worst 12-month loss limit, percent (0 = undefined).")
    parser.add_argument("--ief-yield-anchor", action="store_true", help="Use DGS10 as IEF's expected return.")
    parser.add_argument("--compare", action="store_true", help="Print a Base vs this-case markdown table.")
    parser.add_argument("--out", help="Also write the JSON result to this UTF-8 file.")
    args = parser.parse_args()
    if args.suite:
        data = suite()
        if args.write:
            (ROOT / "visible-output.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
            (ROOT / "docs" / "visible-output.md").write_text(markdown_report(data), encoding="utf-8")
            print("Wrote visible-output.json and docs/visible-output.md")
            return
    else:
        inputs = Inputs(args.months, args.vt_shift_pp, args.cost_bp, args.reserve_pct,
                        args.turnover_cap_pct, args.loss_limit_pct, args.ief_yield_anchor)
        data = {"as_of": AS_OF, "signal": signal(), "cases": {"Single case": calculate(inputs)}}
        if args.compare:
            print(compare_table(calculate(SCENARIOS["Base"]), data["cases"]["Single case"]))
    text = json.dumps(data, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    if not args.compare:
        print(text)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError) as error:
        raise SystemExit(f"STOP: {error}")
