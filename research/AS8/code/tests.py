"""AS8-01 | Small offline regression tests. No writes or fitting.
Copyright 2026 HumanityAI. SPDX-License-Identifier: Apache-2.0
"""
from itertools import permutations
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit
from reference import R, cost, exact, family, greedy, hungarian, matrix, partition, swaps


class Checks(unittest.TestCase):
    def test_all_ties(self):
        a = [[97] * 8 for _ in R]
        self.assertEqual(exact(a), (776, list(R), 40320))
        self.assertEqual(hungarian(a), (776, list(R)))
        p = list(reversed(R))
        self.assertEqual(swaps(a, p), (p, 0))

    def test_two_optima(self):
        a = [[1 if i == j or max(i,j) < 2 else 97 for j in R] for i in R]
        self.assertEqual(exact(a), (8, list(R), 2))
        self.assertEqual(hungarian(a), (8, list(R)))
        self.assertEqual(cost(a, [1,0,2,3,4,5,6,7]), 8)

    def test_greedy_trap(self):
        a = [[1 if i == j else 97 for j in R] for i in R]
        a[0][1], a[1][0], a[1][1] = 2, 1, 97
        p = greedy(a)
        q, n = swaps(a,p)
        self.assertEqual(p, list(R))
        self.assertEqual(n, 1)
        self.assertEqual(cost(a,p), 104)
        self.assertEqual(cost(a,q), 9)

    def test_independent_brute_force(self):
        for seed in [0, 1, 2**32-1]:
            a = matrix(seed)
            values = [(sum(a[i][p[i]] for i in R), p) for p in permutations(R)]
            total, best = min(values)
            count = sum(t == total for t, _ in values)
            self.assertEqual(exact(a), (total, list(best), count))
            self.assertEqual(hungarian(a), (total, list(best)))

    def test_invalid_assignments(self):
        for invalid in [[], [0]*8, [False]+list(R)[1:], list(R)[1:]+[8]]:
            with self.assertRaises(ValueError):
                cost(matrix(1), invalid)

    def test_invalid_inputs(self):
        for seed, index in [(0,32),(-1,0),(2**32,0),(1,True)]:
            with self.assertRaises(ValueError):
                family(seed,index)
        for x in [False, 1.0, 98, 0]:
            a = matrix(0)
            a[0][0] = x
            with self.assertRaises(ValueError):
                exact(a)
        with self.assertRaises(ValueError):
            audit.decode(b'{"index":1,"index":2}')

    def test_labels_and_split(self):
        r = audit.lines(audit.ROOT,'data/test.jsonl')[0]
        self.assertEqual(partition(family(r["seed"],r["index"])), "test")
        with self.assertRaises(ValueError):
            audit.validate_row(r, "train")
        with self.assertRaises(ValueError):
            audit.validate_row(dict(r,minimum=r["minimum"]+1), "test")
        with self.assertRaises(ValueError):
            audit.validate_row(dict(r,columns=[1]*8), "test")

    def test_corruption(self):
        for name in audit.FILES:
            data = audit.verified(audit.ROOT, name)
            with patch.object(Path,'read_bytes',return_value=data[:-1]+bytes([data[-1]^1])):
                with self.assertRaisesRegex(ValueError, 'digest mismatch'):
                    audit.verified(audit.ROOT, name)

    def test_paired_transitions(self):
        self.assertEqual(audit.paired([0,2,0,1],[2,0,0,2]), dict(
            lower_cost=2, same_cost=1, higher_cost=1, new_optima=1, lost_optima=1))


if __name__ == "__main__":
    unittest.main()
