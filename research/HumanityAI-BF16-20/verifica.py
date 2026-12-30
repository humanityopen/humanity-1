"""HumanityAI · Audit of 20 BF16 training receipts, standard library only.
Run with python3 -I -S -B verifica.py. No GPU, network, training or external packages.
SPDX-License-Identifier: Apache-2.0
"""
from itertools import combinations
import hashlib
import json
import math
from pathlib import Path
import re
import statistics as stat
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import ricostruisci_input as inputs

EXPECTED_FILES={"misure.jsonl":"c1f91e26a7379e6ab57c71ebbc67352f837190d1749b27e102c5a79987be01cc",
   "codifiche.json":"3e5bad1593a9411be7cb63e2574a9244a7a6d94944573828973085375fd97bf9",
   "conteggi.json":"f8c329c34c9ed884367b98f8d9cb79bf4d58767fe8e1fe177be7b1830921df8d"}
# Model, minibatch, accumulation, context length, source code digest.
CASES={
 "Q8":  ("8",2,1,512,"a10cdbe6da4daa2350f91896497d19a21465ecc403a8d19f950774d5c2123804"),
 "Q8L": ("8",2,4,1024,"8a1ad1ca9b3cd6983f177cf05d4615e937ff822053100116ec30c90970c01382"),
 "Q8M": ("8",8,1,1024,"f65fdcca4dd3319e4fca9dd1a01c8fa62c6b6ae32c100e7177e40363445fa3b9"),
 "Q30": ("30",2,1,512,"a63d23c360f56e9e29de85ef8653d3c62f9ef1d1c00bcf0197450ac9efc29597"),
 "Q30L":("30",2,1,1536,"82ae71b492f69a06ff882d62c35cc5a98db32d9cbd58e0b4a2425f72ccf5c582")}
MODELS={
 "8":("Qwen/Qwen3-8B","b968826d9c46dd6066d109eabc6255188de91218",8190735360,174587904),
 "30":("Qwen/Qwen3-30B-A3B-Thinking-2507","144afc2f379b542fdd4e85a1fcd5e1f79112d95d",30532122624,129368064)}
DEVICES={
 "A80":("NVIDIA A100-SXM4-80GB",[8,0],85094825984,13.10,tuple(CASES)),
 "A40":("NVIDIA A100-SXM4-40GB",[8,0],42405855232,9.59,("Q8","Q8L","Q8M")),
 "L4":("NVIDIA L4",[8,9],23659151360,2.73,("Q8","Q8L"))}
SOFTWARE=dict(torch="2.14.1+cu130",python="3.13.18",cuda="13.0",transformers="5.24.1",
              accelerate="1.16.0",huggingface_hub="1.33.0")
DIGEST_FIELDS=("data_sha256","initial_sha256","first_update_sha256","final_sha256")
GB=2**30


def check(ok,reason):
    if not ok:
        raise ValueError(reason)


def eq(x,y,where):
    check(type(x) is type(y) and x==y,where)


def close(x,y,where):
    check(type(x) in (float,int) and math.isfinite(x) and
          math.isclose(x,y,rel_tol=1e-11,abs_tol=1e-12),where)


def unique(pairs):
    x=dict(pairs)
    check(len(x)==len(pairs),"duplicate keys")
    return x


def invalid(n):
    raise ValueError("nonfinite value")


def read():
    raw={}
    for name,digest in EXPECTED_FILES.items():
        path=ROOT/"dati"/name
        check(not path.is_symlink() and path.is_file(),name)
        b=path.read_bytes()
        check(hashlib.sha256(b).hexdigest()==digest,name)
        raw[name]=b
    counts=inputs.validate(json.loads(raw["codifiche.json"]))
    check(counts==json.loads(raw["conteggi.json"]),"input regeneration")
    return [json.loads(x,object_pairs_hook=unique,parse_constant=invalid)
            for x in raw["misure.jsonl"].splitlines()],counts


def one(row,counts):
    gpu,case,i=row["gpu"],row["case"],row["run"]
    name=f"{gpu}-{case}-{i}"
    eq(row["id"],name,"run id")
    check(type(i) is int and i in (1,2),name)
    model,batch,accum,length,source=CASES[case]
    repo,revision,base,adapter=MODELS[model]
    card,cap,vram,rate,cases=DEVICES[gpu]
    check(case in cases,name+" configuration")
    eq(row["ccu_hour"],rate,name+" tariff")
    eq(row["rate_evidence"],"saved_rate_field" if gpu=="A40" else "two_live_readings_reported",name+" tariff source")
    eq(row["local_source_sha256"],source,name+" source")
    check(re.fullmatch("[a-f0-9]{64}",row["original_sha256"]),name)
    data=row["events"]
    tags=[x["event"] for x in data]
    download=name in ("A40-Q8-1","L4-Q8-1")
    expected=["setup"]+["download"]*download+["files"]*(model=="8")+["ready","replay","warmup"]+["step"]*5+["result"]
    eq(tags,expected,name+" events")
    setup,ready,rep,result=data[0],data[tags.index("ready")],data[tags.index("replay")],data[-1]
    if download:
        eq(data[1],dict(event="download",repo=repo,revision=revision),name+" download")
    if model=="8":
        eq(data[tags.index("files")],dict(event="files",bytes=16381516776,count=5,revision_match=True),name+" files")
    common=dict(SOFTWARE,seed=46081,gpu=card,cc=cap,batch=batch,accum=accum,length=length,steps=5,
                synthetic_cpu=False,effective_batch=batch*accum,bf16_native=True,vram_bytes=vram,
                gc_nonreentrant=True,warmup=2,attention="sdpa",repo=repo,revision=revision)
    if model=="8":
        common.update(adamw_fused=True)
    else:
        common.update(expert_dispatch="grouped_mm",expert_layers=4,expert_rank=16,router_rank=64,
                      optimizer="AdamW fused")
    if length>512:
        common["protocol"]="H2-BF16-02"
    eq(set(setup),set(common)|{"event"},name+" setup fields")
    for k,v in common.items():
        eq(setup[k],v,name+" setup "+k)
        eq(result[k],v,name+" summary "+k)
    eq(ready["rank"],64,name+" rank")
    for k,v in ready.items():
        if k not in ("event","rank"):
            eq(result[k],v,name+" loaded "+k)
    eq(result["total_parameters"],base,name+" base")
    eq(result["adapter_parameters"],adapter,name+" adapter")
    check(0<result["peak_load_allocated_bytes"]<=vram and result["load_seconds"]>0,name+" load")
    inp=counts[str(length)]
    eq(result["data_sha256"],inp["data_sha256"],name+" independently generated data")
    c=inp["per_update"]
    for k in DIGEST_FIELDS:
        check(re.fullmatch("[a-f0-9]{64}",result[k]),name+" digest "+k)
    check(len({result[k] for k in DIGEST_FIELDS[1:]})==3,name+" missing update")
    first,replay=rep["first"],rep["replay"]
    eq(rep["first_sha256"],rep["replay_sha256"],name+" replay digest")
    eq(rep["replay_sha256"],result["first_update_sha256"],name+" first update digest")
    for k in ("loss","grad_norm","tokens_valid","tokens_processed","tokens_padded"):
        eq(first[k],replay[k],name+" first update "+k)
    check(rep["identical"] is True and result["first_replay_identical"] is True,name+" replay flag")
    warm=[replay,data[tags.index("warmup")]]
    steps=[x for x in data if x["event"]=="step"]
    all_timed=[first]+warm+steps
    seq=[0,0,1,2,3,4,5,6]
    for s,idx in zip(all_timed,seq):
        eq(s["step"],idx,name+" step index")
        for field,key in [("tokens_processed","processed"),("tokens_valid","supervised"),("tokens_padded","padded")]:
            eq(s[field],c[key],name+" count "+field)
        t=s["seconds"]
        check(type(t) is float and math.isfinite(t) and t>0,name+" positive duration")
        check(0<s["peak_allocated_bytes"]<=s["peak_reserved_bytes"]<=vram,name+" memory")
        check(all(type(s[k]) is float and math.isfinite(s[k]) for k in ("grad_norm","loss"))
              and s["loss"]>=0 and s["grad_norm"]>0,name+" optimization")
        close(s["tokens_per_s"],c["processed"]/t,name+" processed/s")
        close(s["valid_per_s"],c["supervised"]/t,name+" valid/s")
    ts=[s["seconds"] for s in steps]
    equalities=dict(mean=stat.mean(ts),median=stat.median(ts),sum=sum(ts),min=min(ts),max=max(ts))
    for k,v in equalities.items():
        close(result["step_seconds"][k],v,name+" timing "+k)
    eq(result["warmup_seconds"],[x["seconds"] for x in warm],name+" warmup time")
    if model=="8":
        eq(result["measured_seconds"],ts,name+" measured time")
    eq(result["losses"],[x["loss"] for x in steps],name+" losses")
    for key,summary in (("supervised","valid"),("processed","processed"),("padded","padded")):
        eq(result[summary],5*c[key],name+" aggregate "+summary)
    for k,v in [("processed","tokens_per_s"),("valid","valid_per_s"),("padded","padded_per_s")]:
        close(result[v],result[k]/sum(ts),name+" combined "+v)
    for key in ("allocated","reserved"):
        eq(result["peak_train_"+key+"_bytes"],max(s["peak_"+key+"_bytes"] for s in steps),name+" "+key)
    return dict(id=name,case=case,gpu=gpu,ts=ts,load=result["load_seconds"],discarded=first["seconds"],
        download=download,warm=sum(x["seconds"] for x in warm),rate=rate,valid=result["valid"],
        processed=result["processed"],padded=result["padded"],sums=5*c["sums"],vram=vram,
        peak=result["peak_train_allocated_bytes"],reserved=result["peak_train_reserved_bytes"],
        loss=[s["loss"] for s in all_timed],grad=[s["grad_norm"] for s in all_timed],
        **{k:result[k] for k in DIGEST_FIELDS})

def pair(rows):
    a,b=rows
    for k in ("gpu","case","rate","valid","processed","padded","sums","vram"):
        eq(a[k],b[k],"replica configuration "+k)
    for k in (*DIGEST_FIELDS,"loss","grad"):
        eq(a[k],b[k],"replica discrepancy "+a["id"]+" "+k)
    ts=a["ts"]+b["ts"]
    rate=a["rate"]
    seconds=sum(ts)
    num=sum(x["valid"] for x in rows)
    costs=[x["load"]+x["discarded"]+x["warm"] for x in rows]
    sums=sum(x["sums"] for x in rows)
    each=[x["valid"]*3600/rate/sum(x["ts"]) for x in rows]
    overhead=sum(costs)
    peak=max(x["peak"] for x in rows)
    reserved=max(x["reserved"] for x in rows)
    return dict(case=a["case"],gpu=a["gpu"],rate=rate,steps=len(ts),seconds=seconds,
        valid=num,processed=2*a["processed"],padded=2*a["padded"],sums=sums,
        processed_s=2*a["processed"]/seconds,valid_s=num/seconds,
        per_ccu=num*3600/(seconds*rate),sums_per_ccu=sums*3600/(seconds*rate),
        per_ccu_by_run=each,spread_pct=abs(each[1]-each[0])*100/stat.mean(each),
        cv_step_pct=stat.stdev(ts)*100/stat.mean(ts),median_s=stat.median(ts),mean_s=stat.mean(ts),
        min_s=min(ts),max_s=max(ts),max_alloc_gib=peak/GB,max_reserved_gib=reserved/GB,
        capacity_gib=a["vram"]/GB,unreserved_margin_gib=(a["vram"]-reserved)/GB,
        avg_fixed_s=overhead/2,avg_load_s=(a["load"]+b["load"])/2,
        load_s=[x["load"] for x in rows],first_s=[x["discarded"] for x in rows],
        warm_s=[x["warm"] for x in rows],download_marked=[x["download"] for x in rows],
        reported_seconds=seconds+overhead,reported_per_ccu=num*3600/((seconds+overhead)*rate),
        tracked_ccu_per_short_run=(seconds+overhead)*rate/7200,
        average_fixed_ccu=overhead*rate/7200,average_step_ccu=seconds*rate/36000,
        valid_per_step=num//len(ts),fingerprints={k:a[k] for k in DIGEST_FIELDS})


def economic(a,b):
    # A relative to B for one fixed workload; no pooling across distinct token mixes.
    eq(a["valid_per_step"],b["valid_per_step"],"different work")
    speed=a["valid_s"]/b["valid_s"]
    denom=a["average_step_ccu"]-b["average_step_ccu"]
    cross=None if not denom else (b["average_fixed_ccu"]-a["average_fixed_ccu"])/denom
    return dict(time_throughput_ratio=speed,throughput_per_ccu_ratio=a["per_ccu"]/b["per_ccu"],
                reported_window_ratio=a["reported_per_ccu"]/b["reported_per_ccu"],
                rate_for_parity_if_second_fixed=b["rate"]*speed,
                positive_break_even_steps=cross if cross is not None and cross>0 else None)


def cross_ql(groups):
    # Cost of N timed updates plus boot, discarded trial, and two warm-ups.
    out=[]
    for a in groups["A40-Q8L"]:
        for b in groups["L4-Q8L"]:
            def fixed(row):
                return (row["load"]+row["discarded"]+row["warm"])*row["rate"]/3600
            def variable(row):
                return stat.mean(row["ts"])*row["rate"]/3600
            out.append((fixed(b)-fixed(a))/(variable(a)-variable(b)))
    return out


def evaluate(rows,counts):
    expected={f"{g}-{c}-{i}" for g,(_,_,_,_,cases) in DEVICES.items() for c in cases for i in (1,2)}
    check(len(rows)==20 and set(r["id"] for r in rows)==expected,"missing or duplicate run")
    check(len(set(x["original_sha256"] for x in rows))==20,"duplicate receipt")
    records={r["id"]:one(r,counts) for r in rows}
    keys=[f"{g}-{c}" for g in ("L4","A40","A80") for c in DEVICES[g][4]]
    groups={k:[records[k+"-1"],records[k+"-2"]] for k in keys}
    summary={k:pair(v) for k,v in groups.items()}
    comparisons=[]
    for k,j in combinations(keys,2):
        a,b=groups[k][0],groups[j][0]
        if a["case"]==b["case"] or (a["gpu"]==b["gpu"] and {a["case"],b["case"]}=={"Q8M","Q8L"}):
            comparisons.append(dict(left=k,right=j,
                same={key:a[key]==b[key] for key in (*DIGEST_FIELDS,"loss","grad")}))
    contrasts=[("A40-Q8L","L4-Q8L"),("A40-Q8M","A80-Q8M"),("A40-Q8L","A80-Q8L"),
               ("A40-Q8M","A40-Q8L"),("A80-Q8M","A80-Q8L"),("L4-Q8","A40-Q8"),
               ("L4-Q8","A80-Q8"),("A80-Q8L","L4-Q8L"),("A40-Q8","A80-Q8")]
    ratios={k+"/"+j:economic(summary[k],summary[j]) for k,j in contrasts}
    return dict(receipts=len(records),configurations=len(groups),measured_steps=sum(x["steps"] for x in summary.values()),
                timing_observations=8*len(records),measured_timings_s=sum(x["seconds"] for x in summary.values()),
                summaries=summary,comparisons=comparisons,ratios=ratios,
                q8l_break_even_sensitivity=cross_ql(groups))


def tidy(obj):
    if type(obj) is float:
        check(math.isfinite(obj),"non-finite output")
        return round(obj,8)
    if type(obj) is list:return [tidy(x) for x in obj]
    if type(obj) is dict:return {k:tidy(v) for k,v in obj.items()}
    return obj


def result():
    return tidy(evaluate(*read()))


if __name__=="__main__":
    print(json.dumps(result(),sort_keys=True,allow_nan=False,indent=2))

