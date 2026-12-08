"""Reproduce the evidence and test the decision paths. Run: python verify_project.py"""
import csv
from datetime import datetime, timezone
import json
import math
import unittest

from streamlit.testing.v1 import AppTest

from committee import DATA, ROOT, SCENARIOS, Inputs, calculate, digest, signal, suite


def close(a, b, tol=1e-9):
    """Recursive comparison of JSON-like data with a float tolerance."""
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(close(a[k], b[k], tol) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(close(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, float) or isinstance(b, float):
        return math.isclose(a, b, rel_tol=tol, abs_tol=tol)
    return a == b


class ProjectChecks(unittest.TestCase):
    def test_1_archive_matches_price_rows(self):
        """Every monthly price is rebuilt from the hashed daily archives."""
        with (DATA / "prices.csv").open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        sources = json.loads((DATA / "prices_sources.json").read_text(encoding="utf-8-sig"))["sources"]
        for ticker, meta in sources.items():
            path = DATA / "sources" / f"{ticker}_yahoo_daily.json"
            self.assertEqual(digest(path), meta["sha256"])
            raw = json.loads(path.read_text(encoding="utf-8-sig"))["chart"]["result"][0]
            days = {}
            for stamp, adjusted in zip(raw["timestamp"], raw["indicators"]["adjclose"][0]["adjclose"]):
                day = datetime.fromtimestamp(stamp, timezone.utc).date().isoformat()
                days[day[:7]] = (day, adjusted)
            self.assertEqual(len(days), 61)
            for row in rows:
                day, value = days[row["Date"][:7]]
                self.assertEqual(day, row["Date"])
                self.assertAlmostEqual(value, float(row[ticker]), places=7)

    def test_2_base_hand_check(self):
        """Known answer: 25/0/25/50, 25% turnover, 2.5 bp cost; all baselines fail."""
        result = calculate(SCENARIOS["Base"])
        best = result["portfolios"]["Constrained"]
        self.assertEqual(best["weights"], {"BIL": .25, "IEF": 0., "LQD": .25, "VT": .50})
        self.assertTrue(math.isclose(best["turnover"], .25))   # (25 + 15 + 10) / 2
        self.assertTrue(math.isclose(best["cost"], .00025))    # 25% x 10 bp
        gross = sum(w * result["estimates"][t]["return"] for t, w in best["weights"].items())
        self.assertTrue(math.isclose(best["net"], gross - .00025))
        self.assertAlmostEqual(best["headroom_bp"], 12.0, places=1)
        for key in ("Equal weight", "Inverse volatility", "Policy benchmark"):
            self.assertFalse(result["portfolios"][key]["pass"])
        self.assertFalse(result["portfolios"]["Policy benchmark"]["rules"]["BIL reserve >= 3%"])

    def test_3_loss_history_hand_check(self):
        """2022 loss of 25/0/25/50 vs a buy-and-hold calculation from raw prices."""
        with (DATA / "prices.csv").open(newline="", encoding="utf-8") as handle:
            rows = {r["Date"]: r for r in csv.DictReader(handle)}
        start, end = rows["2021-12-31"], rows["2022-12-30"]
        weights = {"BIL": .25, "IEF": 0., "LQD": .25, "VT": .50}
        buy_hold = sum(w * (float(end[t]) / float(start[t]) - 1) for t, w in weights.items())
        best = calculate(SCENARIOS["Base"])["portfolios"]["Constrained"]
        self.assertEqual(best["worst_year"], 2022)
        self.assertAlmostEqual(best["worst_year_return"], buy_hold, delta=.001)
        self.assertLess(best["worst_12m"], -.10)    # breaches the S9 wording

    def test_4_s9_constraint_stresses(self):
        """S9 defined at 10%: stop within 25% turnover; 60/0/0/40 if approved."""
        capped = calculate(SCENARIOS["S9 defined: 12-month loss <= 10%"])
        self.assertIsNone(capped["portfolios"]["Constrained"])
        self.assertTrue(capped["decision"].startswith("STOP"))
        self.assertEqual(capped["approval_diagnostic"]["weights"], {"BIL": .6, "IEF": 0., "LQD": 0., "VT": .4})
        approved = calculate(SCENARIOS["S9 defined + approved transition"])["portfolios"]["Constrained"]
        self.assertEqual(approved["weights"], {"BIL": .6, "IEF": 0., "LQD": 0., "VT": .4})
        self.assertTrue(math.isclose(approved["turnover"], .60))
        self.assertGreaterEqual(approved["worst_12m"], -.10)

    def test_5_signal_vintage_and_anchor(self):
        rates = signal()
        self.assertEqual((rates["observation"], rates["vintage"], rates["yield_pct"]),
                         ("2026-10-28", "2026-10-29", 5.05))
        self.assertTrue(rates["duration_review"])
        anchored = calculate(SCENARIOS["IEF anchored to DGS10 yield"])
        self.assertAlmostEqual(anchored["estimates"]["IEF"]["return"], .0505, places=12)
        self.assertEqual(anchored["portfolios"]["Constrained"]["weights"],
                         calculate(SCENARIOS["Base"])["portfolios"]["Constrained"]["weights"])

    def test_6_stop_and_refusals(self):
        self.assertIsNone(calculate(SCENARIOS["Thesis break: equity -7 pp"])["portfolios"]["Constrained"])
        for bad in (dict(months=48), dict(cost_bp=-1), dict(loss_limit_pct=3), dict(turnover_cap_pct=10)):
            with self.assertRaises(ValueError):
                Inputs(**bad)

    def test_7_frozen_output_reproduces(self):
        """visible-output.json in the repository equals a fresh run."""
        frozen = json.loads((ROOT / "visible-output.json").read_text(encoding="utf-8-sig"))
        fresh = json.loads(json.dumps(suite()))
        self.assertTrue(close(fresh, frozen))

    def test_8_app_paths(self):
        app = AppTest.from_file(str(ROOT / "app.py")).run(timeout=60)
        self.assertFalse(app.exception)
        self.assertIn("PILOT", app.success[0].value)
        app.selectbox[0].set_value("Thesis break: equity -7 pp").run(timeout=60)
        self.assertFalse(app.exception)
        self.assertIn("STOP", app.error[0].value)
        app.selectbox[0].set_value("Custom").run(timeout=60)
        app.number_input[4].set_value(10)      # define S9 at 10% within 25% turnover
        app.button[0].click().run(timeout=60)
        self.assertFalse(app.exception)
        self.assertIn("STOP", app.error[0].value)


if __name__ == "__main__":
    unittest.main(verbosity=2)
