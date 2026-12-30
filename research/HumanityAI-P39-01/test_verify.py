# Copyright 2026 HumanityAI
# SPDX-License-Identifier: Apache-2.0
"""Entirely synthetic inputs. No files are created or changed."""
from pathlib import Path
from fractions import Fraction as Q
import runpy
import unittest

v = runpy.run_path(str(Path(__file__).with_name("verify.py")))
run = v["report"]
MK = v["METHOD"]


def fixture():
    # Same dimensions as the contract, invented losses and success rates.
    rates = dict(zip(MK, (5, 6, 3, 8, 8, 8, 4, 4, 4)))
    main = ["lang," + ",".join(MK)]
    extra = ["lang,method,documents,bytes,bits,order_wins,order_macro"]
    for lang, (groups, size) in v["LANG"].items():
        for j in range(groups):
            offset = Q(2*j - groups + 1, 100)
            main.append(lang + "," + ",".join(v["show"](rates[k] + offset, 7) for k in MK))
        for k in MK:
            extra.append(f"{lang},{k},100,{size},{size*rates[k]}.000,50,0.50000")
    return tuple(("\n".join(rows) + "\n").encode() for rows in (main, extra))


class Test(unittest.TestCase):
    def setUp(self):
        self.a, self.b = fixture()

    def test_exact_costs_and_checks(self):
        z = run(self.a, self.b)
        self.assertEqual(z["pooled_bpb_both_languages"]["trained_mean"], "4.000000")
        for lang, n in [("it", 6), ("en", 5)]:
            obj = z["languages"][lang]
            self.assertTrue(obj["original_checks_pass"])
            kn = obj["trained_mean_vs"]["kn12"]
            self.assertEqual(kn["saving_pct"], "-33.333333")
            self.assertEqual(kn["seed_by_omission_costlier"], 3*n)
            self.assertEqual(kn["groups_decoder_costlier"], n)
            self.assertTrue(kn["costlier_after_every_omission"])
            b = obj["trained_mean_vs"]["wb4"]
            self.assertEqual(b["saving_pct"], "20.000000")
            self.assertEqual(b["omit_one_saving_bpb_range"], ["1.000000"]*2)
            lo, hi = map(Q, b["saving_pct_rounding_bounds"])
            self.assertTrue(lo < 20 < hi)

    def test_row_permutation(self):
        header, *rows = self.a.splitlines()
        reverse = b"\n".join([header] + rows[::-1]) + b"\n"
        self.assertEqual(run(reverse, self.b), run(self.a, self.b))

    def test_equality_and_rounding(self):
        rows, totals = v["inputs"](self.a, self.b)
        it = rows["it"]
        for r in it:
            r["wb4"] = r["fin3811"] + v["COST_E"]
        score = v["contrast"](it, "wb4")
        self.assertEqual(score["groups_unresolved"], 6)
        self.assertFalse(v["original_checks"](it, totals["it"])["each_beats_wb4"])
        self.assertEqual(v["show"](Q(-1, 2), 1), "-0.5")

    def test_reversal_after_omission(self):
        rows, totals = v["inputs"](self.a, self.b)
        it = rows["it"]
        for i, r in enumerate(it):
            r["wb4"] = r["fin3811"] + (7 if i == 0 else -1)
        checks = v["original_checks"](it, totals["it"])
        self.assertTrue(checks["at_least_2pct_vs_wb4"])
        self.assertFalse(checks["stays_ahead_omitting_each_group"])

    def test_loss_on_one_seed(self):
        rows, totals = v["inputs"](self.a, self.b)
        for r in rows["it"]:
            r["fin4057"] = r["wb4"] + Q(1, 2)
        checks = v["original_checks"](rows["it"], totals["it"])
        self.assertTrue(checks["at_least_2pct_vs_wb4"])
        self.assertFalse(checks["each_beats_wb4"])

    def test_one_third(self):
        rows, totals = v["inputs"](self.a, self.b)
        totals["en"]["fin6923"] = (1, 1, Q(1, 3))
        self.assertFalse(v["original_checks"](rows["en"], totals["en"])["each_order_above_third"])

    def test_bad_costs(self):
        lines = self.a.splitlines(keepends=True)
        for bad in (self.a[:-1], self.a.replace(b"wb4", b"x", 1),
                    self.a.replace(b"4.9500000", b"nan", 1),
                    b"".join(lines[:1] + lines[2:]), self.a + lines[2]):
            with self.assertRaises(ValueError):
                run(bad, self.b)

    def test_bad_totals(self):
        for bad in (self.b.replace(b"0.50000", b"1.00001", 1),
                    self.b.replace(b"10862", b"10861", 1),
                    self.b.replace(b",50,", b",101,", 1),
                    self.b.replace(b"54310.000", b"1.000", 1),
                    self.b.replace(b"it,kn12", b"it,wb4", 1)):
            with self.assertRaises(ValueError):
                run(self.a, bad)


if __name__ == "__main__":
    unittest.main()

