# Meridian Foundation | Portfolio committee app

**AI use.** I used ChatGPT Codex (OpenAI) to build and test the first version of this app, and Claude
(Anthropic, Claude Opus 5.5) to add the S9 loss and turnover-approval stresses, the yield-anchored
estimate and the tests, to write the Locked Changed-Input Record, and to draft the documentation and
video scripts. Every AI output I relied on is
logged and checked in [docs/validation-and-ai-use.md](docs/validation-and-ai-use.md).

**Ownership and purpose.** The analysis and the decision are mine. This project is for education,
not investment advice.

## The decision

| | |
|---|---|
| Intended user | Investment committee and CIO of the Meridian Foundation, a fictional $100 million reserve (Lab 13 case) |
| Decision | Adopt, allocate to, rebalance, pilot or reject a constrained four-ETF allocation process |
| Recommendation | **PILOT**: one quarter of paper monitoring, **0% live**. Paper mix 25% BIL / 0% IEF / 25% LQD / 50% VT (range BIL 20–25, IEF 0, LQD 20–25, VT 50–55) |
| Committee ask | Approve the paper quarter, **define S9** (the 10% loss wording), and decide whether to approve turnover above 25% if S9 is defined at 10% |
| Evidence date | Snapshot October 29, 2026; monthly returns October 2021 to September 2026 |

The full argument is in the [decision memo](docs/decision-memo.md). Results are readable without
running anything in [docs/visible-output.md](docs/visible-output.md), with screenshots of the running app in
[docs/app-base.png](docs/app-base.png) and [docs/app-stress.png](docs/app-stress.png).

## Start the app

You need Python 3.12 or later (tested on 3.14.7 on Windows and 3.13 on Linux) and internet access for the
one-time package install. No API key or live data feed is needed; every input is in `data/`.

Windows PowerShell, from this folder:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

macOS or Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

Your browser opens at http://localhost:8501 (open it yourself if it does not). Stop the app with Ctrl+C.

## Use the app

1. **Base** loads first. The green or red banner is the decision for the selected case. The expander
   holds the committee recommendation.
2. **Mandate verdicts** shows equal weight, inverse volatility, the 60/40 benchmark and the constrained
   portfolio, each with PASS/FAIL and the rule it failed.
3. **Stress run** shows every standard case: estimates, window, costs, constraints and the stop test.
4. Pick another case in the sidebar, or **Custom** to change one input and press **Run custom scenario**.
5. **Triggers and signal** shows which monitoring triggers fire and the point-in-time DGS10 signal.
   **Mandate and data** shows the mandate and data boundary. **Download this run (JSON)** saves the run.

## Reproduce the output and the tests

```powershell
.\.venv\Scripts\python.exe committee.py --suite --write   # rewrites visible-output.json and docs/visible-output.md
.\.venv\Scripts\python.exe verify_project.py              # 8 tests; expect "OK"
.\.venv\Scripts\python.exe committee.py --help            # run one case from the command line
```

On macOS or Linux use `.venv/bin/python` instead. Example single case:
`python committee.py --cost-bp 100 --compare` prints the case beside Base.

## Repository map

| File | What it does |
|---|---|
| `app.py` | Streamlit interface: controls, verdict tables, stress run, triggers, mandate |
| `committee.py` | Decision engine: mandate rules, turnover and cost, loss history, grid search, stress cases, triggers, report writer |
| `portfolio.py` | Lab 14/15 risk engine: monthly returns to annual mean and covariance, baselines, 5-point grid |
| `verify_project.py` | Eight tests: archive rebuild, hand checks, S9 stresses, signal, refusals, frozen output, app paths |
| `data/prices.csv` | 61 month-end adjusted closes for BIL, IEF, LQD, VT (SHA-256 checked) |
| `data/sources/`, `data/prices_sources.json` | Archived daily Yahoo Finance responses and their hashes |
| `data/DGS10_2026-10-29.csv` | ALFRED vintage of the 10-year Treasury yield (SHA-256 checked) |
| `visible-output.json`, `docs/visible-output.md` | Frozen executed output for every standard case |
| `docs/decision-memo.md` | Committee memo |
| `docs/validation-and-ai-use.md` | Tests, cold run, AI-use log, Locked Changed-Input Record |
| `docs/data-card.md` | Sources, timing, transformations, limitations for the prices and the signal |
| `docs/submission-manifest.md`, `docs/transcript-video-*.txt` | Submission manifest and video transcripts |

## Data sources

- BIL, IEF, LQD, VT monthly adjusted closes, September 30, 2021 to September 30, 2026, from Yahoo Finance
  chart responses downloaded October 20, 2026 (Lab 15 archive).
- DGS10, 10-year Treasury constant-maturity yield, Board of Governors H.15, October 29, 2026 vintage from
  [ALFRED](https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=DGS10&vintage_date=2026-10-29) (Lab 17 archive).

Details are in the [data card](docs/data-card.md).

## Known limitations

- Expected returns are five-year historical means. They include the 2022 bond sell-off (IEF −1.79%,
  LQD −0.81% a year) and a strong equity run (VT 11.90%). They are not forecasts.
- Results are in-sample. There is no out-of-sample or live track record.
- Starting holdings are assumed to equal the 60/40 benchmark. Actual holdings would change turnover.
- Costs are a flat rate on traded notional. Taxes and market impact are not modeled.
- S9 has no agreed definition. The 12-month loss limit in the stress run is my proposed definition,
  not the CIO's.
- The 5-point grid can miss a slightly better mix between grid points.
