"""AS8-01 | Optional PyTorch reconstruction. Only --fit starts training.
Copyright 2026 HumanityAI. SPDX-License-Identifier: Apache-2.0
Uses the original numerical kernels, with a new offline command interface.
"""
import argparse
import hashlib
import itertools as it
import json
import os
from pathlib import Path
import sys
os.environ['CUBLAS_WORKSPACE_CONFIG'] = ':4096:8'
sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit import ROOT, decode, encode, lines, observations, read_weights, sha, verified
from reference import check

if not __debug__:
    raise SystemExit("Run without -O so the original numerical checks remain active.")

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)
torch.backends.cuda.matmul.allow_tf32 = False
torch.backends.cudnn.benchmark = False
torch.backends.cudnn.allow_tf32 = False
torch.backends.cudnn.deterministic = True
SEED = 103729
EPOCHS = 32
BATCH = 128
SPLIT = decode(verified(ROOT, 'model/seeds.json'))
META = observations(ROOT)['split']


def regenerate(key):
    seeds=np.asarray(SPLIT[key],dtype=np.int64)
    state=seeds
    columns=[]
    for _ in range(64):
        state=(1664525*state+1013904223)&4294967295
        columns.append(1+((state>>8)%97))
    matrix=np.stack(columns,axis=1).reshape(-1,8,8)
    assert sha(matrix.astype('<i4').tobytes())==META[key]['inputs']
    return matrix


def reference(c):
    # Dynamic programming over subsets. Values are integers. First available choice wins ties.
    m=len(c);irows=np.arange(m)
    value=np.zeros((256,m),dtype=np.int64)
    parent=np.zeros((256,m),dtype=np.int64)
    for mask in range(1,256):
        i=8-mask.bit_count()
        cols=[j for j in range(8) if mask&(1<<j)]
        trials=np.stack([c[:,i,j]+value[mask^(1<<j)] for j in cols],axis=1)
        ix=trials.argmin(1)
        parent[mask]=np.asarray(cols)[ix]
        value[mask]=trials[irows,ix]
    masks=np.full(m,255,dtype=np.int64)
    solution=[]
    for r in range(8):
        col=parent[masks,irows]
        solution.append(col)
        masks^=1<<col
    return np.stack(solution,1),value[255]


def features(c):
    f=c.astype(np.float32)/97
    r=f.min(2,keepdims=True)
    s=f.min(1,keepdims=True)
    row=f.mean(2,keepdims=True)
    col=f.mean(1,keepdims=True)
    c2=np.partition(f,1,axis=2)[:,:,1:2]
    r2=np.partition(f,1,axis=1)[:,1:2,:]
    return np.stack([f,f-r,f-s,f-row,f-col,f-c2,f-r2,f-r-s],axis=3)


class Policy(nn.Module):
    def __init__(self):
        super().__init__()
        self.inp=nn.Linear(8,48)
        self.stack=nn.ModuleList([nn.Sequential(nn.Linear(144,64),nn.SiLU(),nn.Linear(64,48)) for _ in range(3)])
        self.out=nn.Linear(48,1)
    def forward(self,x):
        h=F.silu(self.inp(x))
        for layer in self.stack:
            row=h.mean(2,keepdim=True).expand_as(h)
            col=h.mean(1,keepdim=True).expand_as(h)
            h=h+layer(torch.cat((h,row,col),dim=-1))
        return self.out(h).squeeze(-1)


def train(dev,x,y,tx,epochs):
    net=Policy()
    # Initialise the same CPU weights for every accelerator and every repeat.
    net.load_state_dict(initial)
    net.to(dev)
    opt=torch.optim.AdamW(net.parameters(),lr=0.002,weight_decay=.002,foreach=False,fused=False)
    rng=np.random.default_rng(SEED)
    X=torch.from_numpy(x).to(dev)
    T=torch.from_numpy(y).to(dev)
    history=[]
    net.train()
    for ep in range(epochs):
        prm=rng.permutation(len(x))
        losses=[]
        for start in range(0,len(prm),BATCH):
            idx=torch.from_numpy(prm[start:start+BATCH]).to(dev)
            opt.zero_grad(set_to_none=True)
            out=net(X[idx]);gold=T[idx]
            row=F.cross_entropy(out.reshape(-1,8),gold.reshape(-1))
            col=F.cross_entropy(out.transpose(1,2).reshape(-1,8),gold.argsort(1).reshape(-1))
            loss=.5*(row+col)
            loss.backward()
            opt.step()
            losses.append(loss.detach())
        history.append(float(torch.stack(losses).mean().item()))
    net.eval()
    with torch.inference_mode():
        pred=torch.cat([net(torch.from_numpy(tx[i:i+BATCH]).to(dev)).cpu() for i in range(0,len(tx),BATCH)]).numpy()
    assert np.isfinite(pred).all() and np.isfinite(history).all()
    weights={k:v.detach().cpu().contiguous().numpy().copy()for k,v in net.state_dict().items()}
    digest=sha(b''.join(k.encode()+weights[k].astype('<f4').tobytes()for k in sorted(weights)))
    return pred,weights,dict(history=history,weight_sha256=digest,score_sha256=sha(pred.astype('<f4').tobytes()),steps=epochs*((len(X)+BATCH-1)//BATCH))


def greedy(c,s):
    res=np.empty((len(c),8),dtype=np.int64)
    available=np.ones((len(c),8),dtype=bool)
    for row in range(8):
        j=np.where(available,s[:,row,:],-np.inf).argmax(1)
        res[:,row]=j;available[np.arange(len(c)),j]=False
    return res


def improve(cost,p):
    p=p.copy()
    for ix,c in enumerate(cost):
        while True:
            d,i,j=min((int(c[i,p[ix,j]]+c[j,p[ix,i]]-c[i,p[ix,i]]-c[j,p[ix,j]]),i,j)for i,j in it.combinations(range(8),2))
            if d>=0:break
            p[ix,i],p[ix,j]=p[ix,j],p[ix,i]
    return p


def metrics(c,idx,opt):
    assert (np.sort(idx,axis=1)==np.arange(8)).all()
    loss=np.take_along_axis(c,idx[:,:,None],axis=2).squeeze(-1).sum(1)-opt
    assert (loss>=0).all()
    return dict(n=len(c),optima=int((loss==0).sum()),gap_sum=int(loss.sum()),worst_gap=int(loss.max()),mean_gap=float(loss.mean()))


def load_archived():
    layout, values, _ = read_weights(ROOT)
    offset = 0
    restored = {}
    for key, shape in layout:
        n = int(np.prod(shape))
        buf = np.frombuffer(values, dtype='<f4', count=n, offset=offset).reshape(shape)
        restored[key] = torch.from_numpy(buf.astype(np.float32, copy=True))
        offset += 4 * n
    model = Policy()
    model.load_state_dict(restored, strict=True)
    return model.eval()


def verify_cpu():
    model = load_archived()
    c = regenerate('test')
    tx = features(c)
    with torch.inference_mode():
        pred = torch.cat([model(torch.from_numpy(tx[i:i+BATCH]))
                          for i in range(0, len(tx), BATCH)]).numpy()
    check(np.isfinite(pred).all(), 'non-finite scores')
    p = greedy(c, pred)
    archive = lines(ROOT, 'results/predictions.jsonl')
    same = sum(r['first'] == r['second'] == v for r, v in zip(archive, p.tolist(), strict=True))
    _, opt = reference(c)
    print(json.dumps(dict(choice_matches=same, rows=len(c), learned=metrics(c,p,opt),
                          learned_swaps=metrics(c,improve(c,p),opt)), indent=2, sort_keys=True))
    check(same == len(c), 'local choices differ from archive')


def fit_again(dest, device):
    global initial
    check(device != 'cuda' or torch.cuda.is_available(), 'CUDA device unavailable')
    dest = dest.resolve()
    check(not dest.is_relative_to(ROOT), 'choose a new directory outside the package')
    dest.mkdir(exist_ok=False)
    train_cost, test_cost = regenerate('training'), regenerate('test')
    y, _ = reference(train_cost)
    check(sha(y.astype('u1').tobytes()) == META['training']['labels'], 'training labels')
    tx, x = features(test_cost), features(train_cost)
    torch.manual_seed(SEED)
    initial = Policy().state_dict()
    copies = [train(device, x, y, tx, EPOCHS) for _ in range(2)]
    archived = lines(ROOT, 'results/predictions.jsonl')
    target, opt = reference(test_cost)
    check(sha(target.astype('u1').tobytes()) == META['test']['labels'], 'test labels')
    out = []
    for idx, (pred, weights, info) in enumerate(copies, 1):
        p = greedy(test_cost, pred)
        layout = [[key, list(weights[key].shape)] for key in sorted(weights)]
        data = b''.join(weights[key].astype('<f4').tobytes() for key in sorted(weights))
        check(layout == read_weights(ROOT)[0], 'layout mismatch')
        agree = sum(r['first'] == v for r,v in zip(archived,p.tolist(),strict=True))
        with (dest / f'fit_{idx}.f32').open('xb') as f:
            f.write(data)
        with (dest / f'fit_{idx}.scores.f32').open('xb') as f:
            f.write(pred.astype('<f4').tobytes())
        out.append(dict(**info, stored_choices_matched=agree, raw_weight_sha256=sha(data),
                        stored_weights_matched=data == read_weights(ROOT)[1],
                        learned=metrics(test_cost,p,opt), learned_swaps=metrics(test_cost,improve(test_cost,p),opt)))
    report = dict(equal_runs=out[0] == out[1], fits=out, seed=SEED, device=device,
                  torch=str(torch.__version__), numpy=str(np.__version__))
    with (dest / 'fits.json').open('xb') as f:
        f.write(encode(report))
    print(json.dumps(report, indent=2, sort_keys=True))
    check(report['equal_runs'], 'repeated fits differ, inspect both outputs')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fit', type=Path, help='new output directory outside this package')
    parser.add_argument('--device', choices=('cpu','cuda'))
    args = parser.parse_args()
    if args.fit is None and args.device is None:
        verify_cpu()
    elif args.fit is not None and args.device is not None:
        fit_again(args.fit, args.device)
    else:
        parser.error('specify --fit and --device together or neither')
