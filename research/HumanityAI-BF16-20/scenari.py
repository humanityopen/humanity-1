"""HumanityAI · Sensitivity to alternative Colab rates. Does not launch any job.
Usage: python3 -I -S -B scenari.py Q8L 16 [--a40 10.50] [--a80 13.10] [--l4 2.73]
SPDX-License-Identifier: Apache-2.0
"""
import argparse
import json
import math
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import verifica as v


def positive(s):
    x=float(s.replace(",","."))
    if not math.isfinite(x) or not 1e-8<=x<=1e8:
        raise argparse.ArgumentTypeError("tariffa positiva richiesta")
    return x


def estimate(case,steps,rates):
    if case not in v.CASES or type(steps) is not int or not 1<=steps<=1_000_000:
        raise ValueError("use a known profile and between 1 and 1000000 measured steps")
    if set(rates)-set(v.DEVICES):
        raise ValueError("unknown device")
    groups=v.evaluate(*v.read())["summaries"]
    rows=[]
    for row in groups.values():
        if row["case"]!=case:continue
        g=row["gpu"]
        rate=rates.get(g)
        if rate is None:rate=row["rate"]
        if type(rate) not in (float,int) or not 1e-8<=rate<=1e8:
            raise ValueError("invalid rate")
        t=row["avg_fixed_s"]+steps*row["mean_s"]
        cost=t*rate/3600
        rows.append(dict(device=g,ccu_hour=rate,override=rates.get(g) is not None,
                 projected_ccu=cost,projected_seconds=t,
                 supervised_tokens_per_ccu_including_recorded_startup=steps*row["valid_per_step"]/cost,
                 supervised_tokens_per_ccu_steady=row["valid_s"]*3600/rate))
    if {g for g in rates if rates[g] is not None}-{x["device"] for x in rows}:
        raise ValueError("device not observed for this profile")
    return v.tidy(dict(profile=case,steps=steps,observed_steps_per_run=5,assumption="constant measured mean time",
                 costs_are_estimates=True,all_setup_costs_accounted_for=False,
                 same_initial_adapter_in_all_devices=(len({groups[x["device"]+"-"+case]["fingerprints"]["initial_sha256"] for x in rows})==1) if len(rows)>1 else None,
                 rows=sorted(rows,key=lambda x:x["projected_ccu"])))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("case",choices=tuple(v.CASES))
    p.add_argument("steps",type=int)
    for k in v.DEVICES:
        p.add_argument("--"+k.lower(),type=positive)
    args=p.parse_args()
    try:
        result=estimate(args.case,args.steps,{k:getattr(args,k.lower()) for k in v.DEVICES})
    except ValueError as exc:
        p.error(str(exc))
    print(json.dumps(result,sort_keys=True,allow_nan=False,indent=2))

