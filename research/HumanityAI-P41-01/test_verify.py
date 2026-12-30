#!/usr/bin/env python3
# Copyright 2026 HumanityAI
# SPDX-License-Identifier: Apache-2.0
"""Offline unit tests. Counterexamples use artificial counts, never study records."""
from fractions import Fraction
from itertools import product
from pathlib import Path
import hashlib
import sys
import unittest
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify as v

class Arithmetic(unittest.TestCase):
    def test_exact_sign_against_enumeration(self):
        self.assertIsNone(v.sign(0,0))
        for n in range(1,11):
            for w in range(n+1):
                count = sum(abs(2*sum(t)-n) >= abs(2*w-n)
                            for t in product((0,1), repeat=n))
                self.assertEqual(v.sign(w,n-w), Fraction(count,2**n))

    def test_opposite_subgroups_cancel(self):
        t = v.match((0,4,4,0), 4, 4, 8)
        x = v.partition({0:4}, 4, 2, t)
        y = v.partition({-2:2,2:2}, 4, 2, t)
        self.assertEqual((x['tied'], y['tied']), (4,0))
        with self.assertRaises(ValueError):
            v.partition({-1:2,1:2}, 4, 2, t)

    def test_ed_is_not_three_correct(self):
        tab = v.tables()['patterns']
        rows = [r if r[:2] != ('TR','sft') else
                ('TR','sft',0,0,0,0,0,40,0,0,20,20,0) for r in tab]
        t = v.summarize(rows)['TR']['sft']
        self.assertEqual((t['E'],t['D'],t['C'],t['ED'],t['ECD']), (40,40,0,40,0))

    def test_thresholds_on_artificial_margins(self):
        # Only the decision function is exercised here, with a hypothetical 40-unit study.
        x = {'TR': {m:dict(E=28, ED=28, no_eos=0) for m in v.MODELS}}
        d = {'quality': [(m,0,0,24,0,0,19,12,14,9) for m in v.MODELS], 'leaveout': [(5,6)]}
        g = {'TR': {'rlvr-control':dict(wins=6,losses=0,net=6,delta_it=6,delta_en=0),
                    'sft-origin':dict(net=4,delta_it=0,delta_en=4)}}
        s = v.decisions(d,x,g)
        self.assertTrue(s['advance_rlvr'] and s['promising_sft'])
        x['TR']['sft']['ED']=27
        g['TR']['rlvr-control'].update(wins=8,losses=2)
        s = v.decisions(d,x,g)
        self.assertFalse(s['promising_sft'] or s['advance_rlvr'])
        self.assertFalse(s['rlvr_vs_control']['sign_005'])

    def test_type_and_duplicate_rejection(self):
        for value in (b'-0', b'01', b'1.0', b'0.1', b'NaN', b'1e3', b''):
            with self.assertRaises(ValueError):
                v.parse('leaveout',b'net_ed,sources\n0,'+value+b'\n')
        with self.assertRaises(ValueError):
            v.keyed([('left',2),('left',5)],1)
        with self.assertRaises(ValueError):
            v.parse('leaveout',b'sources,net_ed\n1,0\n')

    def test_table_permutation(self):
        tab = v.tables()
        x = v.compute(tab)
        y = v.compute({k: rows[::-1] for k,rows in tab.items()})
        self.assertEqual(v.encode(x), v.encode(y))

    def test_missing_coverage(self):
        for table in v.SCHEMA:
            with self.subTest(table=table):
                tab = v.tables()
                tab[table].pop()
                with self.assertRaises(ValueError):
                    v.compute(tab)

    def test_inconsistent_rows(self):
        for table, field in [('patterns',2), ('paired',4), ('cards',4), ('quality',5),
                             ('sy_changes',8), ('sy_complete',4), ('leaveout',0),
                             ('delegation',9), ('costs',2), ('rewards',2)]:
            with self.subTest(table=table):
                tab = v.tables()
                r = list(tab[table][0])
                r[field] += 100
                tab[table][0] = tuple(r)
                with self.assertRaises(ValueError):
                    v.compute(tab)

    def test_manifest(self):
        get = lambda name: name.encode('ascii')
        raw = ''.join(hashlib.sha256(get(n)).hexdigest()+'  '+n+'\n'
                      for n in sorted(v.FILES)).encode('ascii')
        v.check_manifest(raw,get)
        for malformed in (raw+raw, raw.split(b'\n',1)[1], b'f'*64+b'  ../unknown\n'):
            with self.assertRaises(ValueError):
                v.check_manifest(malformed,get)
        with self.assertRaises(ValueError):
            v.check_manifest(raw, lambda _: b'mutated')

    def test_package(self):
        self.assertEqual(v.audit(), v.read('results.json'))

if __name__ == '__main__':
    unittest.main()
