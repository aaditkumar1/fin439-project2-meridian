"""Lab 14 risk engine. Annual returns/volatilities and weights are decimals.

Run: python portfolio.py. Importing this module does not print or run the app.
Course-authored inputs, NOT market estimates or guaranteed future returns.
"""
import math

# Editable inputs; keep matrix rows/columns in SLEEVES insertion order.
SLEEVES = {
    "Treasury bills": {"return": 0.035, "volatility": 0.005},
    "Treasury 10-year note": {"return": 0.043, "volatility": 0.070},
    "Investment-grade bond fund": {"return": 0.050, "volatility": 0.060},
    "Global equity index fund": {"return": 0.080, "volatility": 0.160},
}
CORRELATIONS = [
    [1.00, 0.10, 0.05, 0.00],
    [0.10, 1.00, 0.80, -0.10],
    [0.05, 0.80, 1.00, 0.25],
    [0.00, -0.10, 0.25, 1.00],
]
CPI_ESTIMATE = 0.025
REAL_RETURN_TARGET = 0.040
OBJECTIVE_RETURN = CPI_ESTIMATE + REAL_RETURN_TARGET  # Course additive convention.
RESERVE_ELIGIBLE = ("Treasury bills", "Treasury 10-year note")
BENCHMARK = {"Investment-grade bond fund": 0.40, "Global equity index fund": 0.60}


def validate_correlations(correlations, size):
    if len(correlations) != size or any(len(row) != size for row in correlations):
        raise ValueError("Correlation table must be square and match the sleeves.")
    for i in range(size):
        for j in range(size):
            value = correlations[i][j]
            if not math.isfinite(value) or not -1 <= value <= 1:
                raise ValueError(f"Correlation [{i}][{j}] must be between -1 and 1.")
            if not math.isclose(value, correlations[j][i], abs_tol=1e-12):
                raise ValueError("Correlation table must be symmetric.")
        if not math.isclose(correlations[i][i], 1.0, abs_tol=1e-12):
            raise ValueError("Correlation diagonal must be 1.")


def covariance_matrix(sleeves, correlations):
    validate_correlations(correlations, len(sleeves))
    volatilities = [s["volatility"] for s in sleeves.values()]
    if any(not math.isfinite(v) or v <= 0 for v in volatilities):
        raise ValueError("Volatilities must be finite and positive for inverse volatility.")
    return [[correlations[i][j] * vi * vj
             for j, vj in enumerate(volatilities)]
            for i, vi in enumerate(volatilities)]


def equal_weights(sleeves):
    return {name: 1 / len(sleeves) for name in sleeves}


def inverse_volatility_weights(sleeves):
    inverse = {name: 1 / data["volatility"] for name, data in sleeves.items()}
    total = sum(inverse.values())
    return {name: value / total for name, value in inverse.items()}


def expected_return(weights, sleeves):
    return sum(weights.get(name, 0) * data["return"] for name, data in sleeves.items())


def portfolio_variance(weights, sleeves, covariance):
    names = list(sleeves)
    # All ordered pairs: i=j is own variance; i!=j includes covariance twice.
    return sum(weights.get(ni, 0) * weights.get(nj, 0) * covariance[i][j]
               for i, ni in enumerate(names) for j, nj in enumerate(names))


def portfolio_volatility(weights, sleeves, covariance):
    variance = portfolio_variance(weights, sleeves, covariance)
    if variance < -1e-12:
        raise ValueError("Negative portfolio variance: invalid covariance assumptions.")
    return math.sqrt(max(variance, 0.0))


def reserve_weight(weights, eligible):
    return sum(weights.get(name, 0) for name in eligible)


def meets_objective(portfolio_return, objective):
    return portfolio_return >= objective - 1e-12


def define_portfolios(sleeves):
    return {"Benchmark": BENCHMARK.copy(), "Equal weight": equal_weights(sleeves),
            "Inverse volatility": inverse_volatility_weights(sleeves)}


def grid_mixes(names, remaining=20):
    """All integer compositions of 20 units: fully invested 5-point weights."""
    if len(names) == 1:
        yield {names[0]: remaining / 20}
    else:
        for units in range(remaining + 1):
            for rest in grid_mixes(names[1:], remaining - units):
                yield {names[0]: units / 20, **rest}


def lowest_risk_mix(sleeves, correlations, objective, eligible=(), minimum=0.0):
    """Minimum volatility on the 5-point grid, or None if infeasible.

    Decimal inputs/outputs. Ties keep the first mix in insertion-order search.
    """
    import numpy as np
    if not 1 <= len(sleeves) <= 6:
        raise ValueError("Use one to six assets.")
    if not math.isfinite(objective) or not math.isfinite(minimum) or not 0 <= minimum <= 1:
        raise ValueError("Objective must be finite; reserve minimum must be 0 to 100%.")
    if not set(eligible).issubset(sleeves):
        raise ValueError("Reserve-eligible names must be in the asset universe.")
    if any(not math.isfinite(s['return']) for s in sleeves.values()):
        raise ValueError("Return estimates must be finite.")
    covariance = covariance_matrix(sleeves, correlations)
    if np.linalg.eigvalsh(correlations).min() < -1e-10:
        raise ValueError("Correlation table must be positive semidefinite.")
    best = None
    for weights in grid_mixes(list(sleeves)):
        ret = expected_return(weights, sleeves)
        reserve = reserve_weight(weights, eligible)
        if not meets_objective(ret, objective) or reserve < minimum - 1e-12:
            continue
        volatility = portfolio_volatility(weights, sleeves, covariance)
        if best is None or volatility < best['volatility'] - 1e-12:
            best = dict(weights=weights, expected_return=ret,
                        volatility=volatility, reserve_weight=reserve)
    return best


def estimate_from_csv(source, last_36=False):
    """Monthly simple returns; annual arithmetic mean and sample volatility.

    Compute returns before selecting the last 36, retaining the 37th price.
    No missing-value filling or sorting silently changes supplied observations.
    """
    import csv
    import io
    from pathlib import Path
    import numpy as np
    import pandas as pd
    if isinstance(source, (str, Path)):
        raw = Path(source).read_bytes()
    else:
        raw = source.getvalue() if hasattr(source, 'getvalue') else source.read()
    text = raw.decode('utf-8-sig') if isinstance(raw, bytes) else raw
    header = next(csv.reader(io.StringIO(text)))
    if len(header) < 3 or len(header) > 7 or len(set(header)) != len(header):
        raise ValueError("CSV needs date first, two to six unique ticker columns.")
    frame = pd.read_csv(io.StringIO(text))
    dates = pd.to_datetime(frame.iloc[:, 0], errors='raise')
    months = dates.dt.year * 12 + dates.dt.month
    if not dates.is_monotonic_increasing or dates.duplicated().any() or not months.diff().dropna().eq(1).all():
        raise ValueError("Dates must be oldest first, one observation per consecutive month.")
    prices = frame.iloc[:, 1:].apply(pd.to_numeric, errors='raise')
    if len(prices) < 3 or not np.isfinite(prices.to_numpy()).all() or (prices <= 0).any().any():
        raise ValueError("Need at least three rows of finite, positive prices, without blanks.")
    returns = prices.pct_change(fill_method=None).iloc[1:]
    if last_36:
        if len(returns) < 36:
            raise ValueError("Last-36 mode needs at least 37 monthly prices.")
        returns = returns.tail(36)
    means, vols = returns.mean() * 12, returns.std(ddof=1) * math.sqrt(12)
    if (vols <= 0).any() or not np.isfinite(vols).all():
        raise ValueError("Each ticker needs positive sample volatility.")
    sleeves = {name: {'return': float(means[name]), 'volatility': float(vols[name])} for name in prices}
    return sleeves, returns.corr().values.tolist(), {
        'months': len(returns), 'first_return': str(dates.iloc[returns.index[0]].date()),
        'last_return': str(dates.iloc[returns.index[-1]].date())}


def largest_weight_change(first, second):
    """Percentage points, or None when either case is infeasible."""
    if first is None or second is None:
        return None
    return 100 * max(abs(first['weights'][n] - second['weights'][n]) for n in first['weights'])


def main():
    covariance = covariance_matrix(SLEEVES, CORRELATIONS)
    print("Course training inputs; annual return and volatility; no performance guarantee.")
    print(f"Objective: {OBJECTIVE_RETURN:.2%} (CPI estimate {CPI_ESTIMATE:.1%} + 4%).")
    for name, weights in define_portfolios(SLEEVES).items():
        print(f"\n{name}")
        for sleeve in SLEEVES:
            print(f"  {sleeve}: {weights.get(sleeve, 0) * 100:.1f}%")
        ret = expected_return(weights, SLEEVES)
        print(f"  Expected return: {ret:.2%}")
        print(f"  Volatility: {portfolio_volatility(weights, SLEEVES, covariance):.2%}")
        print(f"  Reserve-eligible: {reserve_weight(weights, RESERVE_ELIGIBLE):.1%}")
        print(f"  Meets objective: {'yes' if meets_objective(ret, OBJECTIVE_RETURN) else 'no'}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, ZeroDivisionError) as error:
        raise SystemExit(f"Cannot run: {error}")
