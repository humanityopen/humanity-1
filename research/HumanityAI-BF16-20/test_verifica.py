"""Run with python3 -I -S -B test_verifica.py. Python standard library only.
HumanityAI · SPDX-License-Identifier: Apache-2.0
"""
from copy import deepcopy
from decimal import Decimal
import itertools
import json
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))


def offline(event,args):
    if event.startswith("socket.") or event in ("subprocess.Popen","os.system"):
        raise AssertionError("offline tests only")


if __name__=="__main__":
    sys.addaudithook(offline)

import verifica as v


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows,cls.counts=v.read()
        cls.evidence=v.evaluate(cls.rows,cls.counts)

    def test_exact_record_reproduction(self):
        ref=(ROOT/"dati"/"risultati.json").read_bytes()
        new=(json.dumps(v.tidy(self.evidence),sort_keys=True,allow_nan=False,indent=2)+"\n").encode()
        self.assertEqual(ref,new)
        self.assertEqual((self.evidence["receipts"],self.evidence["configurations"],
                           self.evidence["measured_steps"],self.evidence["timing_observations"]),(20,10,100,160))

    def test_decimal_independent_numerator_denominator(self):
        for key,m in self.evidence["summaries"].items():
            items=[r for r in self.rows if r["id"].rsplit("-",1)[0]==key]
            self.assertEqual(len(items),2)
            total=sum(x["events"][-1]["valid"] for x in items)
            paid=sum(Decimal(str(x["events"][-1]["step_seconds"]["sum"]))*
                     Decimal(str(x["ccu_hour"]))/3600 for x in items)
            self.assertAlmostEqual(m["per_ccu"],float(total/paid),places=7)
            self.assertEqual(m["sums"]*(8 if key.endswith(("Q8","Q30")) else 16),total)
            self.assertLess(m["reported_per_ccu"],m["per_ccu"])

    def test_cost_order_and_crossing(self):
        m=self.evidence["summaries"]
        x,y=m["A40-Q8L"],m["L4-Q8L"]
        self.assertLess(x["reported_per_ccu"],y["reported_per_ccu"])
        self.assertGreater(x["per_ccu"],y["per_ccu"])
        def cost(r,n):
            return r["rate"]/3600*(r["avg_load_s"]+sum(r["warm_s"]+r["first_s"])/2+n*r["mean_s"])
        self.assertGreater(cost(x,15),cost(y,15))
        self.assertLess(cost(x,16),cost(y,16))
        self.assertTrue(all(15<a<16 for a in self.evidence["q8l_break_even_sensitivity"]))

    def test_cross_gpu_limits(self):
        m=self.evidence["comparisons"]
        self.assertEqual(len(m),9)
        all_equal=[item for item in m if all(item["same"].values())]
        self.assertEqual(len(all_equal),3)
        for item in all_equal:
            self.assertEqual({item[x].split("-")[0] for x in ("left","right")},{"A40","A80"})
        self.assertTrue(all(j["same"]["data_sha256"] for j in m))
        self.assertEqual(sum(r["same"]["initial_sha256"] for r in m),5)

    def test_reject_duplicate_and_missing_receipts(self):
        for rows in [self.rows[:19],[*self.rows[:19],self.rows[0]],self.rows+self.rows[:1]]:
            with self.assertRaises(ValueError):
                v.evaluate(rows,self.counts)

    def test_reject_mutations_of_steps(self):
        for key,new in [("tokens_valid",129),("tokens_valid",True),("tokens_processed",1),
                        ("tokens_padded",0),("seconds",float("inf")),("step",20),("valid_per_s",0),
                        ("grad_norm",0),("peak_allocated_bytes",2**42),("loss",float("nan"))]:
            with self.subTest(field=key):
                row=deepcopy(self.rows[0])
                ev=next(x for x in row["events"] if x["event"]=="step")
                ev[key]=new
                with self.assertRaises(ValueError):
                    v.one(row,self.counts)

    def test_reject_mutations_of_protocol(self):
        for key,new in [("ccu_hour",0),("local_source_sha256","1"*64),("gpu","L4"),("run",3)]:
            row=dict(self.rows[0])
            row[key]=new
            with self.assertRaises(ValueError):
                v.one(row,self.counts)
        for key,new in [("valid",1),("data_sha256","0"*64),("batch",0),("synthetic_cpu",True),
                        ("first_update_sha256","0"*64),("revision","0"*40),("warmup_seconds",[])]:
            row=deepcopy(self.rows[0])
            row["events"][-1][key]=new
            with self.assertRaises(ValueError):
                v.one(row,self.counts)

    def test_reject_false_replay_or_merged_runs(self):
        for mode in range(4):
            rows=deepcopy(self.rows)
            row=rows[0]
            rep=next(s for s in row["events"] if s["event"]=="replay")
            if mode==0:rep["first"]["grad_norm"]+=1
            if mode==1:rep["replay_sha256"]="0"*64
            if mode==2:row["events"][-1]["final_sha256"]="0"*64
            if mode==3:row["events"].pop(-2)
            with self.assertRaises(ValueError):
                v.evaluate(rows,self.counts)

    def test_token_hashes_and_label_density(self):
        self.assertEqual(len(self.counts),3)
        for k,expected in [("512",(1018,128,16,67)),("1024",(8008,4096,256,256)),("1536",(3022,1568,98,98))]:
            x=self.counts[k]["per_update"]
            self.assertEqual(tuple(x[n] for n in ("processed","supervised","sums","input_rows")),expected)
            self.assertEqual(x["arithmetic_digits"],x["sums"]*3)
        self.assertEqual(len(set(x["data_sha256"] for x in self.counts.values())),3)

    def test_reject_duplicate_json(self):
        with self.assertRaises(ValueError):
            json.loads('{"x":1,"x":1}',object_pairs_hook=v.unique)


if __name__=="__main__":
    unittest.main(verbosity=2)

