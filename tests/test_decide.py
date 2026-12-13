"""Tests for decide.py. Run: python3 -m unittest discover tests"""
import io
import json
import math
import pathlib
import sys
import unittest
from contextlib import redirect_stdout, redirect_stderr

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "decision-engineering" / "scripts"))

import decide  # noqa: E402


class AHPTest(unittest.TestCase):
    def test_consistent_matrix_recovers_weights(self):
        r = decide.ahp(["a", "b", "c"], [["a", "b", 2], ["a", "c", 4], ["b", "c", 2]], "t")
        w = r["priorities"]
        self.assertAlmostEqual(w["a"], 4 / 7, places=6)
        self.assertAlmostEqual(w["b"], 2 / 7, places=6)
        self.assertAlmostEqual(w["c"], 1 / 7, places=6)
        self.assertAlmostEqual(r["consistency"]["ci"], 0.0, places=6)
        self.assertTrue(r["consistency"]["acceptable"])

    def test_inconsistent_matrix_is_flagged(self):
        # a > b, b > c, but c > a: a cycle.
        r = decide.ahp(["a", "b", "c"], [["a", "b", 5], ["b", "c", 5], ["c", "a", 5]], "t")
        c = r["consistency"]
        self.assertGreater(c["cr"], 0.10)
        self.assertFalse(c["acceptable"])
        self.assertIsNotNone(c["most_inconsistent"])

    def test_reciprocal_value_below_one(self):
        r = decide.ahp(["a", "b"], [["a", "b", 0.5]], "t")
        self.assertAlmostEqual(r["priorities"]["b"], 2 / 3, places=6)

    def test_missing_pair_is_reported(self):
        with self.assertRaises(decide.InputError) as cm:
            decide.ahp(["a", "b", "c"], [["a", "b", 2]], "t")
        self.assertIn("missing comparisons", str(cm.exception))


class ChooseTest(unittest.TestCase):
    def spec(self):
        return {
            "options": ["x", "y", "z"],
            "criteria": [
                {"name": "price", "values": {"x": 100, "y": 200, "z": 400}, "better": "lower"},
                {"name": "quality", "ratings": {"x": 3, "y": 6, "z": 9}},
            ],
            "criteria_weights": {"price": 1, "quality": 1},
        }

    def test_lower_is_better_uses_reciprocals(self):
        r = decide.run_choose(self.spec())
        p = r["local_scores"]["price"]
        self.assertAlmostEqual(p["x"], 4 / 7, places=3)
        self.assertGreater(p["x"], p["y"])

    def test_scores_sum_to_one(self):
        r = decide.run_choose(self.spec())
        self.assertAlmostEqual(sum(x["score"] for x in r["ranking"]), 1.0, places=3)

    def test_sensitivity_point_is_a_tie(self):
        spec = self.spec()
        r = decide.run_choose(spec)
        leader = r["ranking"][0]["option"]
        for s in r["sensitivity"]:
            if s["to"] is None:
                continue
            k, t = s["criterion"], s["to"]
            w = r["weights"]
            new = {c: (t if c == k else w[c] * (1 - t) / (1 - w[k])) for c in w}
            loc = r["local_scores"]
            score = lambda o: sum(new[c] * loc[c][o] for c in new)
            self.assertAlmostEqual(score(leader), score(s["overtaken_by"]), places=3)

    def test_must_excludes_option(self):
        spec = self.spec()
        spec["must"] = [{"criterion": "price", "max": 300}]
        r = decide.run_choose(spec)
        self.assertIn("z", r["excluded"])
        self.assertNotIn("z", [x["option"] for x in r["ranking"]])


    def test_excluded_option_is_dropped_from_pairs(self):
        spec = self.spec()
        spec["criteria"].append({"name": "feel", "pairs": [["x", "y", 2], ["x", "z", 3], ["y", "z", 2]]})
        spec["criteria_weights"]["feel"] = 1
        spec["exclude"] = {"z": "sold out"}
        r = decide.run_choose(spec)
        self.assertEqual(len(r["ranking"]), 2)
        self.assertAlmostEqual(r["local_scores"]["feel"]["x"], 2 / 3, places=3)

    def test_typo_in_pairs_still_errors(self):
        spec = self.spec()
        spec["criteria"].append({"name": "feel", "pairs": [["x", "yy", 2], ["x", "z", 3], ["y", "z", 2]]})
        spec["criteria_weights"]["feel"] = 1
        with self.assertRaises(decide.InputError):
            decide.run_choose(spec)


class CostTest(unittest.TestCase):
    def spec(self):
        return {"horizon_months": 12, "uses_per_month": 4, "options": [
            {"name": "own", "initial": 1200, "per_use": 1},
            {"name": "share", "per_use": 26},
        ]}

    def test_totals(self):
        r = decide.run_cost(self.spec())
        t = {x["option"]: x["total"] for x in r["totals"]}
        self.assertEqual(t["own"], 1200 + 4 * 12)
        self.assertEqual(t["share"], 26 * 4 * 12)

    def test_breakeven_usage(self):
        r = decide.run_cost(self.spec())
        be = r["breakeven_usage"][0]
        # 1200 + 12u = 312u  ->  u = 4
        self.assertAlmostEqual(be["uses_per_month"], 4.0, places=2)
        self.assertEqual(be["cheaper_above"], "own")

    def test_discounting_lowers_future_costs(self):
        spec = {"horizon_months": 120, "options": [{"name": "a", "monthly": 100}, {"name": "b", "initial": 1}]}
        flat = decide.run_cost(spec)["totals"]
        spec["discount_rate"] = 0.05
        disc = decide.run_cost(spec)["totals"]
        get = lambda rows: next(x["total"] for x in rows if x["option"] == "a")
        self.assertLess(get(disc), get(flat))

    def test_fixed_residual_skips_horizon_scan(self):
        spec = {"options": [{"name": "a", "initial": 100, "residual": 50}, {"name": "b", "monthly": 5}]}
        r = decide.run_cost(spec)
        self.assertEqual(r["breakeven_horizon"][0].get("skipped"), "fixed residual")


    def test_loan_payment_and_balance(self):
        pay, bal, k = decide._loan({"loan": {"amount": 1200, "rate": 0, "years": 1}}, 6)
        self.assertAlmostEqual(pay, 100)
        self.assertAlmostEqual(bal, 600)
        pay, bal, _ = decide._loan({"loan": {"amount": 54_000_000, "rate": 0.015, "years": 35}}, 420)
        self.assertAlmostEqual(pay, 165_340, delta=5)
        self.assertAlmostEqual(bal, 0)

    def test_sale_with_loan_nets_out_balance(self):
        # Buy for 1000 cash-free with a 0% loan, sell at the same price after 6 of 12 months:
        # paid 6 x 100, still owe 600, sale returns 1000 -> net cost 600 + 600 - 1000 = 200
        opt = {"name": "x", "loan": {"amount": 1200, "rate": 0, "years": 1}, "residual": 1000}
        self.assertAlmostEqual(decide.option_cost(opt, 6, 0, 0), 200)

    def test_value_per_month_is_reported_separately(self):
        spec = self.spec()
        spec["options"][0]["value_per_month"] = 10
        r = decide.run_cost(spec)
        own = next(x for x in r["totals"] if x["option"] == "own")
        self.assertEqual(own["money_only"] - own["total"], 120)

    def test_sweep_matches_linear_breakeven(self):
        spec = self.spec()
        spec["sweep"] = {"field": "uses_per_month", "from": 0, "to": 10, "steps": 10}
        r = decide.run_cost(spec)
        self.assertAlmostEqual(r["sweep"]["crossings"][0]["value"], 4.0, places=3)

    def test_sweep_over_option_field(self):
        spec = {"horizon_months": 12, "options": [
            {"name": "buy", "loan": {"amount": 1200, "rate": 0.0, "years": 1}},
            {"name": "rent", "monthly": 105}]}
        spec["sweep"] = {"option": "buy", "field": "loan.rate", "from": 0, "to": 0.3, "steps": 30}
        r = decide.run_cost(spec)
        c = r["sweep"]["crossings"][0]
        self.assertEqual((c["from"], c["to"]), ("buy", "rent"))
        pay, _, _ = decide._loan({"loan": {"amount": 1200, "rate": c["value"], "years": 1}}, 12)
        self.assertAlmostEqual(pay, 105, places=2)


class RiskTest(unittest.TestCase):
    def spec(self):
        return {"scenarios": [{"name": "good", "p": 0.5}, {"name": "bad", "p": 0.5}],
                "options": [
                    {"name": "bold", "payoffs": {"good": 100, "bad": -20}},
                    {"name": "safe", "payoffs": {"good": 30, "bad": 30}},
                ]}

    def test_rules(self):
        r = decide.run_risk(self.spec())
        self.assertEqual(r["picks"]["expected_value"], "bold")   # 40 vs 30
        self.assertEqual(r["picks"]["maximin"], "safe")          # -20 vs 30
        self.assertEqual(r["picks"]["minimax_regret"], "bold")   # 50 vs 70

    def test_probability_sensitivity(self):
        r = decide.run_risk(self.spec())
        s = next(x for x in r["sensitivity"] if x["scenario"] == "bad")
        # EV(bold) = 100 - 120p, EV(safe) = 30  ->  p = 70/120
        self.assertAlmostEqual(s["to"], 70 / 120, places=3)

    def test_lower_is_better(self):
        spec = self.spec()
        spec["better"] = "lower"
        r = decide.run_risk(spec)
        self.assertEqual(r["picks"]["expected_value"], "safe")

    def test_probabilities_must_sum_to_one(self):
        spec = self.spec()
        spec["scenarios"][0]["p"] = 0.9
        with self.assertRaises(decide.InputError):
            decide.run_risk(spec)


class ExamplesTest(unittest.TestCase):
    """Every example in examples/ runs and renders in both formats."""

    def test_examples(self):
        files = sorted((ROOT / "examples").glob("*.json"))
        self.assertTrue(files)
        for f in files:
            cmd = f.stem.split(".")[0].split("-")[-1]
            for fmt in ("md", "json"):
                out = io.StringIO()
                with redirect_stdout(out), redirect_stderr(io.StringIO()):
                    code = decide.main([cmd, str(f), "--format", fmt])
                self.assertEqual(code, 0, f"{f.name} {fmt}")
                if fmt == "json":
                    json.loads(out.getvalue())


if __name__ == "__main__":
    unittest.main()
