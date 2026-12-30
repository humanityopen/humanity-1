"""HumanityAI P31 · Apache-2.0. No PyTorch, network, GPU access or weight loading."""
from pathlib import Path
import argparse, ast, hashlib, itertools, json, os, re, sys
if not __debug__:
    raise SystemExit("Assertions must be enabled")
ROOT = Path(__file__).resolve().parent
TRAIN = "1bb4aa74316f02af942dd8a607f63da47373bafac2a3ab420a4512a0cd794922"
TRACE = "a74b005b03d69d0806235ced630fa7b46df638b03c7076833ea7d785475e7ba9"
CASE = "h2_n31_02c"

def read(p):
    assert p.is_file() and p.resolve()==p and not p.is_symlink(), p.name
    return p.read_bytes()

def sha(data):
    return hashlib.sha256(data).hexdigest()

def checksum(p):
    assert p.is_file() and p.resolve()==p and not p.is_symlink()
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def stable(x):
    return json.dumps(x, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()

def tree():
    pins = {}
    for entry in read(ROOT/"SHA256SUMS").decode("ascii").splitlines():
        want,name = entry.split("  ",1)
        assert re.fullmatch("[0-9a-f]{64}", want) and name not in pins
        assert name != 'SHA256SUMS' and re.fullmatch("[a-zA-Z0-9_./-]{1,93}",name)
        assert not name.startswith("/") and ".." not in name
        assert checksum(ROOT/name)==want, name
        pins[name] = want
    assert {p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*') if p.is_file()}==set(pins)|{"SHA256SUMS"}
    src=read(ROOT/"programma.py")
    assert pins["programma.py"]==TRAIN and sha(src)==TRAIN
    for name in pins:
        if name.endswith('.py'):
            compile(read(ROOT/name),name,'exec')
    data=read(ROOT/"dati.py")
    assert src.count(data)==1
    expected=json.loads(read(ROOT/"expected.json"))
    assert expected["sha256_record"]==TRACE and expected["job"]==CASE
    assert expected["sha256_source"]==TRAIN and expected["seed"]==30122315 and expected["parameters"]==31730176
    assert expected["sha256_meta"]==pins["contract.json"]
    assert {k:(r["parent"],r["updates"],r["scheduled"]) for k,r in expected["steps"].items()}=={
        "init":(None,0,0), "pre":("init",4096,4096), "sft":("pre",384,384),
        "dpo":("sft",64,64), "rlvr":("dpo",6,32), "sft2":("sft",64,64), "control":("sft2",6,32)}
    vals={}
    for stmt in ast.parse(read(ROOT/"inferenza.py")).body:
        if isinstance(stmt,ast.Assign) and isinstance(stmt.targets[0],ast.Name) and stmt.targets[0].id in ("CODEBOOK","KNOWN"):
            vals[stmt.targets[0].id]=ast.literal_eval(stmt.value)
    assert stable(vals['CODEBOOK'])+b'\n'==read(ROOT/"vocabolario.json")
    assert vals['KNOWN']=={d['file']:d['sha'] for d in expected['steps'].values()}
    examples=[json.loads(line) for line in read(ROOT/"ingressi.jsonl").splitlines()]
    assert len(examples)==len({row["id"] for row in examples})==12
    assert all(set(row)=={'id','q'} for row in examples)
    for var in ['rlvr','control']:
        demo=[json.loads(line) for line in read(ROOT/("esempio_"+var+".jsonl")).splitlines()]
        assert [d["id"] for d in demo]==[r['id'] for r in examples]
        assert all(isinstance(d['ids'],list) and type(d['eos']) is bool for d in demo)
    print("Source and example integrity OK.",len(pins),"files.")
    return expected

def rebuild():
    if sys.byteorder!='little':
        raise SystemExit("This data check requires little-endian arrays")
    ns={"itertools":itertools}
    body=read(ROOT/"dati.py")
    assert sha(read(ROOT/'programma.py'))==TRAIN and body in read(ROOT/'programma.py')
    exec(compile(body,"dati.py","exec"),ns)
    vocab,stream,shards,meta=ns["make31"](2**25,dict(sft=16384,dpo=2048,vr=512,dev=256))
    assert stable(meta)+b'\n'==read(ROOT/'contract.json')
    assert stable(vocab)+b'\n'==read(ROOT/'vocabolario.json')
    assert len(stream)==2**25+1 and meta['text']['pieces_touched']==502901
    print("Original synthetic training stream regenerated.",len(stream)-1,"input positions.")
    print("SFT / preference / verification / development sizes:", *(len(shards[k]) for k in ('sft','dpo','vr','dev')))

def trained(root,e):
    assert root.name==CASE and root.absolute()==root.resolve() and root.is_dir()
    assert checksum(root/"programma.py")==TRAIN
    records=[read(root/("registro_"+str(r)+".json")) for r in [1,2]]
    assert records[0]==records[1] and sha(records[0])==TRACE
    tr=json.loads(records[0])
    assert tr['source']==TRAIN and tr['job']==CASE and tr['arch']==e['parameters']
    assert tr['seed']==e['seed'] and tr['metadata']==e['sha256_meta']
    for k,row in e["steps"].items():
        chk=tr["stages"][k]
        assert {field:chk[field] for field in row}==row
        p=root/row["file"]
        assert p.stat().st_size==row["bytes"] and checksum(p)==row["sha"], k
    print("Two training traces match the reference. All seven weight checksums match.")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rebuild-data",action="store_true",help="Reconstruct all synthetic training inputs and the vocabulary in memory.")
    p.add_argument("--trained",type=Path,help="Directory from a completed GPU replay")
    args=p.parse_args()
    expected=tree()
    if args.rebuild_data:
        rebuild()
    if args.trained:
        trained(args.trained.absolute(),expected)

