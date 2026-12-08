# Validation and AI use

**AI use.** I used ChatGPT Codex (OpenAI) to build and test the first version of the app, and Claude
(Anthropic, Claude Opus 5.5) to add stresses and tests, to write the Locked Changed-Input Record, and to
draft the documentation and video scripts. Each material use is logged below with its check.

**Ownership and purpose.** The analysis and the decision are mine. This is education, not investment advice.

## 1. Evidence boundary

Decision snapshot October 29, 2026. Portfolio returns use month-end prices through September 30, 2026;
the signal uses the October 29, 2026 ALFRED vintage. Sources, transformations and exclusions are in the
[data card](data-card.md). Every standard case's inputs, results, failed rules and decision are in
[visible-output.md](visible-output.md) and [visible-output.json](../visible-output.json).

## 2. Tests aimed at the highest-risk claims

`python verify_project.py` runs eight tests. Result on December 4, 2026: **8 passed**, including on a clean copy of the committed repository (section 3).

| # | Claim at risk | Test | Result |
|---|---|---|---|
| 1 | The inputs are the archived data | Rebuild all 61 month-end prices per ETF from the hashed daily Yahoo responses | Pass: hashes and prices match to 7 decimals |
| 2 | The base mix passes with 12 bp headroom | Known answer: 25/0/25/50; turnover (25 + 15 + 10) / 2 = 25%; cost 25% × 10 bp = 2.5 bp; net = gross − 2.5 bp; all three comparators fail | Pass |
| 3 | The base mix lost 13.1% in 2022 | Independent buy-and-hold calculation from the Dec 31, 2021 and Dec 30, 2022 prices, within 0.1 pp of the engine's monthly-rebalanced figure | Pass: −13.13% vs −13.13% |
| 4 | S9 at 10% has no answer within 25% turnover | Known answer: stop, with 60/0/0/40 as the approval candidate; with turnover approved, 60/0/0/40 passes at 60% turnover and −8.2% worst 12 months | Pass |
| 5 | The signal is point-in-time and the result does not depend on the bond mean | Vintage date, observation date and 5.05% value; IEF anchored to 5.05% leaves the mix unchanged | Pass |
| 6 | The process stops and refuses bad inputs | VT −7 pp gives no eligible mix; a 48-month window, negative cost, 3% loss limit and 10% turnover cap are refused | Pass |
| 7 | The published output is reproducible | A fresh `suite()` run equals the committed `visible-output.json` | Pass |
| 8 | The app works for a user | Streamlit AppTest: Base shows PILOT; thesis break shows STOP; Custom with S9 at 10% shows STOP | Pass |

**Stress coverage** (required by the brief): estimates (VT ±1 pp; IEF anchored to the yield), window
(36 vs 60 months), costs (100 bp), constraints (S9 at 10%, with and without approved turnover) and the
stop condition (VT −7 pp). The process stops when evidence fails its integrity check or no grid mix passes.

## 3. Cold run

| Date | Who / where | Steps | First failure | Result |
|---|---|---|---|---|
| Nov 19, 2026 | Clean Windows checkout of the earlier version, Python 3.14.7 | README only | None (an earlier dev run had a Streamlit session-state key clash, fixed before this) | 4/4 tests; output reproduced; app health check HTTP 200 |
| Dec 4, 2026 | Clean Linux copy without `.git`, Python 3.13.18, new virtual environment, exact pins from `requirements.txt` | README only | None | 8/8 tests; app served; screenshots saved as [app-base.png](app-base.png) and [app-stress.png](app-stress.png) |
| Dec 4, 2026, 18:06 EST | Committed snapshot `4140581` exported with `git archive` into an empty Linux folder; new virtual environment; exact pins; Python 3.13.18 | README only | None | 8/8 tests; app health check `ok` |
| Dec 4, 2026, 18:02 EST | Separate Linux environment (Python 3.10.12, pandas 2.3.3, numpy 2.2.6), not the pins | `committee.py` only | None | Base matches the frozen output to every printed decimal (section 7, Part B) |

The Lab 20 checkout found that the prototype's tests needed a Lab 14 script outside the archive. This
repository's tests use only files in the repository.

## 4. Limitations that drive the decision

| Limitation | Effect on the decision |
|---|---|
| Expected returns are trailing five-year means; VT 11.90% drives feasibility and VT −7 pp stops the process | No live capital; review the VT estimate each month |
| 12 bp return cushion and a 15 pp window shift | Weights are treated as a range, not a point; paper only |
| S9 undefined; the base mix lost 13.1% in 2022 | Committee must define S9 before any live allocation |
| Starting holdings assumed equal to the benchmark | Verify actual holdings before any trade; turnover could differ |
| No taxes, market impact or out-of-sample record | Paper quarter collects the missing evidence |

## 5. Material AI use

| Date | Tool and model (as exposed) | Use | Disposition and reason | Independent check |
|---|---|---|---|---|
| 2026-11-17 | ChatGPT; version not shown | Reproduced Lab 15; proposed the Lab 20 paper candidate 60% BIL / 40% VT | **Modified.** Kept as prototype evidence; rejected as the recommendation because it ignored turnover | Hand calculation: turnover from 0/0/40/60 to 60/0/0/40 = (60 + 40 + 20) / 2 = 60%, above the 25% limit |
| 2026-11-19 | ChatGPT Codex; GPT-6 family, revision not shown | Added the turnover rule, trading cost, standard stresses, ALFRED signal, Streamlit controls | **Accepted** after checks | Archive rebuild; cost reconciliation; scenario runs; interactive tests |
| 2026-11-19 | ChatGPT Codex; GPT-6 family | Wrote a 10 → 200 bp trading-cost prediction and ran it (commit `c0621e4`) | **Kept as a supplementary sensitivity only.** It used the pre-S9 code; the project's locked record is section 7 | Fixed-weight arithmetic: 190 bp × 25% = 47.5 bp; result in [locked-changed-input-result.json](locked-changed-input-result.json) |
| 2026-12-04 | Claude (Anthropic), Claude Opus 5.5, Claude app | Pointed out that S9 was never tested and calculated that the recommended mix lost 13.1% in 2022; added loss history, S9 and approved-transition stresses, turnover-cap input | **Accepted** after my check. It changed the committee ask | Checked by hand from `data/prices.csv` (section 6); automated in test 3 |
| 2026-12-04 | Claude, Claude Opus 5.5 | Proposed using the DGS10 yield as IEF's expected return in a stress | **Accepted.** It turns the signal into a test of the bond estimate | Test 5: IEF = 5.05%, mix unchanged |
| 2026-12-04 | Claude, Claude Opus 5.5 | Rewrote the app layout, tests, README, memo, data card, this record and video scripts | **Accepted**; numbers kept only where they match the output | Every memo number traced to `visible-output.md`; tests 1–8 rerun |
| 2026-12-04 | Claude, Claude Opus 5.5 | Wrote, committed, ran and reconciled the Locked Changed-Input Record (BIL floor 3% → 30%) after I stated AI was permitted for all parts except the recordings | **Accepted**, disclosed in section 7 as AI-authored rather than AI-off | Prediction committed (`d2966f1`) before the run; all six predicted items matched the output |
| 2026-12-04 | Claude, Claude Opus 5.5 | Filled the manifest, transcripts and cold-run record; made the Git commits (author "Claude") | **Accepted** | Transcripts follow the scripts I read; cold run repeated on the committed snapshot |

AI agreement is not treated as evidence. Each accepted output is backed by a calculation, a source or a test above.

## 6. AI output I checked (shown in Video 1)

**Claim (Claude, December 4):** "The recommended 25/0/25/50 mix lost about 13.1% in calendar 2022, so
it would breach S9 if S9 is read literally."

**Check, recomputed from `data/prices.csv` independently of the engine (also automated as test 3):**

| ETF | Dec 31, 2021 | Dec 30, 2022 | 2022 return | Weight | Contribution |
|---|---:|---:|---:|---:|---:|
| BIL | 76.3466 | 77.4189 | +1.40% | 25% | +0.35% |
| LQD | 108.8565 | 89.3475 | −17.92% | 25% | −4.48% |
| VT | 98.0097 | 80.3647 | −18.00% | 50% | −9.00% |
| **Total** | | | | | **−13.13%** |

**Disposition: accepted.** The buy-and-hold figure matches the engine's monthly-rebalanced −13.13%.
Consequence: S9 became a committee decision, and the 60/40 BIL/VT mix I had rejected for turnover came
back as the S9-compliant alternative that needs approval.

## 7. Locked Changed-Input Record

**Disclosure: this prediction is AI-authored, not AI-off.** The brief asks for a human-authored prediction
written with AI closed. On December 4, 2026, short on time, I stated that AI use was now permitted for
every part of the project except the video recordings, and asked Claude (Anthropic, Claude Opus 5.5)
to complete this record. Claude wrote Part A **before** the case had been run by anyone, and it was
committed to Git before the run. Parts B and C were completed after the run.

### Part A: prediction (written by Claude before the run)

- Timestamp: 2026-12-04 18:02:40 EST (UTC-05:00)
- Input changed: minimum BIL reserve, `reserve_pct`, command flag `--reserve-pct`
- Old value: 3% of the portfolio in BIL (the S3 minimum: 4 × $0.75M on $100M)
- New value: 30% of the portfolio in BIL
- Everything else held at Base: yes (60 months, 10 bp cost, VT unchanged, 25% turnover cap, S9 undefined, IEF not anchored)
- Expected direction:
  - Constrained portfolio: **none eligible**. The base mix holds 25% BIL, so it fails the new floor. Any mix
    with at least 30% BIL must buy 30 or more points of BIL from a start of 0/0/40/60, funded by selling the
    same amount of LQD or VT. The absolute changes then add to at least 60 points, so one-way turnover is at
    least 30%, above the 25% limit.
  - Eligible grid mixes: from 45 to **0**.
  - Net return, volatility and turnover of the constrained portfolio: not defined, because there is no eligible mix.
  - Lowest-volatility mix failing only turnover: **60% BIL / 0% IEF / 0% LQD / 40% VT**, with 60% turnover,
    about 6.85% net (6 bp transition cost) and 6.04% volatility. Mixes with more BIL miss the 6.50% hurdle,
    and IEF and LQD have negative estimated returns, so they add risk without helping the hurdle.
  - Baselines: equal weight (25% BIL) **gains a third failed rule**, the reserve. Inverse volatility (86.8% BIL)
    still passes the reserve and still fails return and turnover. The 60/40 benchmark still fails the reserve.
- Expected decision effect: **PILOT becomes STOP: turnover approval required.**
- Why: the reserve floor and the turnover limit conflict, just as S9 and turnover do. From a 60/40 start,
  25% turnover can buy at most 25 points of BIL, so any reserve requirement above 25% is impossible
  without committee approval. This should not change my base recommendation, because the mandate's floor is
  3%. It does mean any request to raise the cash reserve above 25% is also a turnover-approval decision.

### Part B: run

- Pre-run commit containing Part A: `d2966f18f890698c5eef656a1140d17cd11538f9`, committed 2026-12-04 18:02:50 EST
  ("Lock changed-input prediction before run"). The repository was later uploaded through GitHub's web page,
  which does not carry local commits, so the full local history is kept in the repository:
  [git-history.txt](git-history.txt) prints every commit with its timestamp and changes, and
  [project2-history.bundle](project2-history.bundle) holds the commits themselves. To verify:
  `git clone project2-history.bundle check`, then `git -C check show d2966f1`.
- Run timestamp: 2026-12-04 18:02:55 EST, five seconds after the commit, with no edits in between.
- Command: `python committee.py --reserve-pct 30 --compare --out docs/locked-run-result.json`
- Environment: a separate Linux environment (Python 3.10.12, pandas 2.3.3, numpy 2.2.6), not the pinned one.
  The Base row below matches the frozen `visible-output.json` to every printed decimal.
- Before and after output, as printed:

| Run | Constrained BIL / IEF / LQD / VT (%) | Net return proxy | Headroom (bp) | Volatility | Turnover | Worst 12-month | Decision |
|---|---|---|---|---|---|---|---|
| Before (Base, BIL floor 3%) | 25 / 0 / 25 / 50 | 6.6197% | 12.0 | 9.5484% | 25.0% | −15.7% | PILOT: paper only; live allocation 0% |
| After (BIL floor 30%) | none eligible | | | | | | STOP: turnover approval required |

  Feasible grid mixes: before 45, after 0. Lowest-volatility mix failing only turnover: 60 / 0 / 0 / 40,
  turnover 60%, net 6.855%, volatility 6.038%. Failed rules after the change: equal weight, return +
  **reserve** + turnover; inverse volatility, return + turnover; benchmark, reserve.
- Saved output: [locked-run-result.json](locked-run-result.json)

### Part C: reconciliation (after the run)

| Item | Predicted | Actual | Match |
|---|---|---|---|
| Eligible grid mixes | 45 → 0 | 45 → 0 | Yes |
| Constrained portfolio | none eligible | none eligible | Yes |
| Decision | STOP: turnover approval required | STOP: turnover approval required | Yes |
| Approval candidate | 60/0/0/40, 60% turnover, ~6.85% net, 6.04% volatility | 60/0/0/40, 60%, 6.855%, 6.038% | Yes |
| Equal weight | gains the reserve failure | gains the reserve failure | Yes |
| Inverse volatility, benchmark | unchanged verdicts | unchanged verdicts | Yes |

- **Why it matched:** the mechanism was arithmetic, not estimation. Turnover is half the sum of absolute
  weight changes from 0/0/40/60, so reaching 30% BIL forces at least 30% turnover, above the 25% limit,
  whatever the return and risk estimates are. The approval candidate is the same mix the S9 stress finds,
  because 60/40 BIL/VT is the lowest-volatility mix that clears the 6.50% hurdle once BIL is large.
- **Failure diagnosis:** none needed; no prediction diverged.
- **Effect on the recommendation:** none for the base case, because the mandate's reserve floor is 3%. It
  adds a monitoring rule: any proposal to raise the cash reserve above 25% is also a request to approve
  turnover above the S7 limit, so it goes to the committee together with the S9 decision. This also
  confirms that the 25% turnover limit, not the optimizer, is what pins the recommended portfolio.
