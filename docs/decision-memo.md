# Meridian Foundation | Decision memo

**AI use.** I used ChatGPT Codex to build and test the first version of the app, and Claude (Anthropic,
Claude Opus 5.5) to add the loss and turnover stresses, write the changed-input test and draft this memo. Every material AI output
and the check I ran on it is in the [validation and AI-use record](validation-and-ai-use.md).

**Ownership and purpose.** The analysis and the decision are mine. This is education, not investment advice.

**To:** Investment Committee and CIO, Meridian Foundation (fictional $100 million reserve)
**From:** Aadit Krishna Kumar, portfolio analyst
**Evidence as of:** October 29, 2026 (returns through September 30, 2026). **Prepared:** December 2026

## Recommendation: PILOT, 0% live

1. **Approve one quarter of paper monitoring, with 0% of the reserve allocated live.** Track the paper
   portfolio at **25% BIL / 0% IEF / 25% LQD / 50% VT**. Allowed paper range: BIL 20–25%, IEF 0%,
   LQD 20–25%, VT 50–55%, only where the combined mix passes every screen.
2. **Define S9.** "No calendar-year loss greater than 10%" has no measure or breach rule. The paper mix above
   **lost 13.1% in calendar 2022** and 15.7% over its worst 12 months. If S9 is meant literally, it already fails.
3. **If S9 is defined at 10%, decide on turnover.** No portfolio within the 25% turnover limit (S7) would
   have kept its worst 12-month loss within 10%. The lowest-volatility mix that does is **60% BIL / 40% VT**
   (only four grid mixes qualify, all within BIL 55–60 / VT 40–45 / up to 5% LQD or IEF), which needs
   **60% turnover** and your approval.
   Track it on paper beside the primary mix this quarter.

I do not recommend **adopt** or **allocate**: the return cushion is 12 basis points, the mix changes with the
estimation window, and the loss rule is undefined. I do not recommend **reject**: the process works as
designed, stops when it should, and the open questions are policy questions only the committee can answer.

## Mandate (from Lab 13, Meridian case)

Objective: CPI + 4% a year net of costs over rolling five years, screened as a **6.50% first-year net
expected-return proxy** (2.5% assumed CPI). Universe: BIL (bills), IEF (7–10 year Treasuries), LQD
(investment-grade credit), VT (global equity). Benchmark: 60% VT / 40% LQD, also used as the starting
holdings. Risk measure: annualized sample volatility, minimized on a 5-point grid; worst 12-month and
calendar-year loss reported for S9. Limits: long-only, fully invested; BIL ≥ 3% (four $0.75M payouts on
$100M); turnover ≤ 25% without approval; 90% five-day liquidity; 8% single-issuer cap (diversified funds exempt).

## Evidence: base case (60 monthly returns, 10 bp trading cost)

| Portfolio | BIL / IEF / LQD / VT (%) | Net return proxy | Volatility | Turnover | Worst calendar year | Verdict (rule failed) |
|---|---|---:|---:|---:|---:|---|
| Equal weight | 25 / 25 / 25 / 25 | 3.17% | 7.50% | 50% | −12.4% (2022) | FAIL (return; turnover) |
| Inverse volatility | 86.8 / 5.7 / 4.5 / 2.9 | 3.24% | 1.40% | 93% | −1.1% (2022) | FAIL (return; turnover) |
| 60/40 benchmark | 0 / 0 / 40 / 60 | 6.81% | 12.29% | 0% | −17.8% (2022) | FAIL (BIL reserve) |
| **Constrained** | **25 / 0 / 25 / 50** | **6.62%** | **9.55%** | **25%** | **−13.1% (2022)** | **PASS** |

The constrained mix is the lowest-volatility mix that passes every screen. Its turnover uses the full 25%
allowance; 25% × 10 bp costs 2.5 bp of NAV once, leaving **12 bp** above the 6.50% hurdle.

## Stress run (full table in [visible output](visible-output.md))

| Stress | What changed | Constrained mix | Decision |
|---|---|---|---|
| Estimates | VT return +1 pp / −1 pp | unchanged / 25-0-20-55 | Pilot holds |
| Estimates + signal | IEF return set to the 5.05% DGS10 yield instead of −1.79% | unchanged | Pilot holds |
| Window | 36 months instead of 60 | 25-0-40-35 (VT −15 pp) | Pilot holds; window trigger fires |
| Costs | 100 bp instead of 10 bp | 25-0-20-55, volatility 9.86% | Pilot holds; more equity |
| Constraints | S9 defined as worst 12-month loss ≤ 10% | none within 25% turnover | **STOP** |
| Constraints | S9 at 10% and turnover approved | 60-0-0-40, worst 12-month −8.2% | Pilot, needs approval |
| Stop test | VT return −7 pp | none | **STOP** |

**What I learn from it.** The base mix survives estimate, signal and cost changes, but it is a corner
solution: the 25% turnover limit, not the optimizer's preference, sets it. The binding conflict is
**S7 (turnover) against S9 (loss)**. With the reserve starting at 60/40, staying inside 25% turnover
keeps at least three-quarters of it in bond and equity funds that fell 15–18% in 2022.

## Point-in-time signal

DGS10 was **5.05%** in the October 29, 2026 ALFRED vintage (October 28 observation), above my 5.00%
duration-review level. Using it as IEF's expected return does not change the recommended mix, so the
recommendation does not rest on the depressed 2022-era bond mean. It does mean: review IEF and LQD and
credit spreads before adding duration.

## Risks and limitations

Expected returns are trailing five-year means, not forecasts; VT's 11.90% is the main driver and a 7 pp
downgrade stops the process. Results are in-sample with no live record. Starting holdings are assumed.
Taxes and market impact are not modeled. Volatility does not measure the calendar-year loss S9 cares about.

## Monitoring triggers and reversal

Review monthly during the paper quarter and before any trade.

| Trigger | Status at base | Action |
|---|---|---|
| Net headroom below 15 bp | **Fired (12 bp)** | No live capital until headroom ≥ 15 bp on refreshed data |
| A sleeve moves ≥ 10 pp between 60- and 36-month windows | **Fired (15 pp)** | Treat weights as unstable; keep paper only |
| Turnover above 25% | Not fired (25%) | Committee approval required |
| Worst 12-month loss beyond 10% | **Fired (−15.7%)** | Committee must define S9 |
| DGS10 at or above 5.00% | **Fired (5.05%)** | Review duration and credit before adding IEF or LQD |
| No eligible mix, or data fails its integrity check | Not fired | **Stop** the process |

**Reverses to REJECT:** the committee defines S9 at 10% and declines turnover approval (no compliant
portfolio exists), or no mix passes on refreshed data. **Moves to ALLOCATE:** after the quarter, S9 is
defined, actual holdings and costs are verified, and on refreshed data the chosen mix passes with ≥ 15 bp
headroom and no window trigger. I would then propose a phased live allocation inside the approved range.

## Committee ask

Vote to (1) approve one paper quarter at 0% live, (2) define S9 with a measure and a breach response, and
(3) say whether you would approve a transition above 25% turnover if S9 is set at 10%.

Sources and checks: [visible output](visible-output.md) · [data card](data-card.md) ·
[validation and AI-use record](validation-and-ai-use.md)
