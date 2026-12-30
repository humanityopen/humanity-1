"""Print a reproducible UTF-8 CSV table to stdout. Usage: tabelle.py celle|passi|incroci.
HumanityAI · SPDX-License-Identifier: Apache-2.0
"""
from pathlib import Path
import csv
import sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import verifica as v


def table(mode):
    rows,counts=v.read()
    audit=v.tidy(v.evaluate(rows,counts))
    if mode=="celle":
        keys=("gpu","case","rate","valid","processed","padded","sums","steps","seconds","mean_s","median_s",
              "min_s","max_s","cv_step_pct","spread_pct","processed_s","valid_s","per_ccu","sums_per_ccu",
              "reported_per_ccu","avg_fixed_s","average_fixed_ccu","average_step_ccu","max_alloc_gib",
              "max_reserved_gib","capacity_gib")
        for key,x in audit["summaries"].items():
            yield dict(id=key,**{k:x[k] for k in keys},r1_per_ccu=x["per_ccu_by_run"][0],r2_per_ccu=x["per_ccu_by_run"][1],
                       **x["fingerprints"])
    elif mode=="passi":
        for row in rows:
            data=row["events"]
            r=next(s for s in data if s["event"]=="replay")
            timed=[("discarded",r["first"]),("replay",r["replay"])]
            timed.extend((s["event"],s) for s in data if s["event"] in ("step","warmup"))
            for stage,x in timed:
                yield dict(id=row["id"],phase=stage,in_rate=int(stage=="step"),
                        **{k:x[k] for k in ("step","seconds","tokens_valid","tokens_processed","tokens_padded",
                                           "loss","grad_norm","peak_allocated_bytes","peak_reserved_bytes")})
    elif mode=="incroci":
        for row in audit["comparisons"]:
            yield dict(left=row["left"],right=row["right"],
                       **{"same_"+k:int(match) for k,match in row["same"].items()})
    else:
        raise ValueError("use celle, passi or incroci")


def write(mode,file):
    data=list(table(mode))
    out=csv.DictWriter(file,fieldnames=list(data[0]),lineterminator="\n")
    out.writeheader()
    out.writerows(data)


if __name__=="__main__":
    if len(sys.argv)!=2:
        raise SystemExit(__doc__)
    write(sys.argv[1],sys.stdout)

