# Data card

| Field | Portfolio inputs | Point-in-time signal |
|---|---|---|
| Series | BIL, IEF, LQD, VT adjusted closing prices, USD | DGS10: 10-year U.S. Treasury constant-maturity market yield |
| Source | Yahoo Finance chart API responses, archived in Lab 15 (`data/sources/`) | Board of Governors H.15 via St. Louis Fed ALFRED, archived in Lab 17 |
| As-of boundary | 61 last-trading-day month-end prices, Sep 30, 2021 to Sep 30, 2026; downloaded Oct 20, 2026 UTC | Vintage dated Oct 29, 2026 (the decision snapshot); latest non-missing observation Oct 28, 2026 = 5.05% |
| Units | Price in USD, adjusted for distributions and splits by the vendor | Percent per year, daily, not seasonally adjusted |
| Transformation | Monthly simple return = price / previous price − 1. Annual expected return = mean × 12; covariance = sample covariance × 12. The 36-month mode drops the oldest 24 returns. Loss history = monthly-rebalanced portfolio returns compounded over every 12-month window and every complete calendar year (2022–2025), always on all 60 months | Value read as a number. Used two ways: (1) duration-review flag at or above 5.00%; (2) in the "IEF anchored to DGS10 yield" stress only, 5.05% replaces IEF's −1.79% historical mean as its expected return |
| Exclusions | None. No filling, sorting or outlier removal; non-contiguous months, blanks or non-positive prices stop the run | Missing values (".") are skipped; an observation more than 7 calendar days before the vintage stops the run |
| Integrity gate | SHA-256 of `prices.csv` and of each archived daily response; expected tickers, end date, contiguous months | SHA-256 of the vintage file; finite value; 0–7 day lag |
| Point-in-time logic | All prices are dated on or before Sep 30, 2026, before the Oct 29 decision | The vintage shows what was published on Oct 29, 2026, so later revisions cannot leak in |
| Licensing and privacy | Vendor data used for coursework; no personal data | Public-domain federal data; no personal data |
| Limitations | Vendor adjustments are retrospective; a past price snapshot cannot be rebuilt. Four ETFs stand in for the Lab 13 holdings. Five years is one rate cycle | A Treasury yield is not an ETF total return or a credit spread. Using it as IEF's expected return ignores fund fees, roll-down and the gap between IEF's duration and 10 years. The 5.00% threshold is my judgment, not a calibrated forecast |

## Why this signal

A bond's starting yield is a better guide to its return over the next several years than its trailing
five-year return, which here is dominated by the 2022 rate shock. Swapping it in tests whether my
recommendation depends on an unrealistically low bond estimate. It does not: the constrained mix is unchanged.

Links: [price source fields and hashes](../data/prices_sources.json) ·
[ALFRED vintage download](https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=DGS10&vintage_date=2026-10-29) ·
[FRED DGS10 definition](https://fred.stlouisfed.org/series/DGS10)
