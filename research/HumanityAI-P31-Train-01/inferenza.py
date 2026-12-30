if not __debug__:raise SystemExit(4)
KNOWN={'init.safetensors': '24a790b2facd7b98c19b7242cff5144a8cf905c279d0cb716960a143fc0b518d', 'pre.safetensors': 'cc9d13349a09cb2ef03b762053b7733da331c86c8deb81e57689f5f53197a605', 'sft.safetensors': '1bf9bff8ff414d8973ba798d3ffbf3e72bb3e571383c139452d3b1c14defc977', 'dpo.safetensors': '761918783804cb0fb7c80fae76d9565870d645804f2ea54342c001c518ad3951', 'rlvr.safetensors': '962f1c61ffe7490bd837fea6ebd253c1ffd2d11cea0462a95028e48294e26911', 'sft2.safetensors': '41c23f0e15592660143dcb661dccdad7a9877703614364c6c5b42a7c441e58df', 'control.safetensors': '0a1e8c76cc8764d090d873729f2d5bee806a49948277116c57f6b2c928f0819c'}
CODEBOOK={'answer': 258, 'bos': 257, 'eos': 259, 'kind': 'humanity-p31-byte-bpe-v1', 'merges': [[116, 101], [116, 97], [111, 261], [114, 105], [97, 115], [114, 111], [97, 108], [117, 262], [97, 260], [115, 101], [99, 111], [116, 105], [112, 264], [269, 100], [272, 273], [76, 65], [118, 101], [108, 101], [116, 263], [266, 115], [278, 279], [112, 265], [281, 276], [105, 260], [115, 117], [101, 115], [113, 267], [82, 268], [111, 102], [81, 267], [114, 268], [99, 283], [115, 291], [117, 292], [263, 293], [65, 82], [108, 105], [82, 101], [270, 110], [117, 271], [299, 296], [262, 277], [86, 69], [73, 77], [79, 82], [82, 73], [117, 112], [262, 108], [105, 115], [105, 110], [111, 110], [101, 114], [83, 117], [102, 105], [101, 263], [114, 100], [270, 315], [116, 104], [114, 285], [117, 318], [104, 101], [108, 111], [65, 114], [99, 104], [322, 323], [324, 105], [101, 110], [117, 108], [271, 110], [68, 85], [78, 65], [329, 330], [84, 301], [104, 97], [105, 271], [285, 334], [67, 303], [336, 65], [80, 304], [84, 79], [338, 339], [66, 89], [82, 85], [342, 341], [65, 76], [66, 65], [344, 345], [69, 302], [78, 347], [76, 69], [79, 349], [83, 350], [65, 275], [71, 352], [73, 305], [354, 83], [71, 265], [85, 86], [116, 307], [297, 316], [356, 306], [357, 65], [69, 76], [73, 79], [362, 363], [111, 117], [365, 116], [71, 79], [275, 367], [81, 85], [90, 79], [295, 370], [369, 371], [79, 102], [100, 105], [102, 111], [105, 317], [119, 376], [375, 114], [77, 295], [100, 101], [112, 311], [379, 69], [380, 108], [71, 114], [84, 69], [84, 385], [112, 111], [275, 386], [306, 387], [384, 389], [66, 305], [391, 79], [302, 275], [99, 99], [103, 308], [115, 105], [116, 265], [116, 301], [284, 394], [285, 396], [297, 395], [399, 400], [401, 397], [84, 307], [104, 264], [105, 100], [109, 115], [114, 101], [118, 266], [283, 407], [409, 406], [84, 303], [412, 79], [69, 84], [90, 414], [415, 65], [304, 79], [69, 275], [77, 418], [65, 77], [82, 420], [421, 79], [86, 314], [99, 97], [313, 424], [423, 425], [73, 78], [80, 427], [428, 79], [70, 295], [430, 79], [105, 111], [118, 432], [325, 433], [84, 320], [99, 116], [102, 296], [103, 319], [298, 437], [313, 438], [439, 436], [67, 310], [97, 271], [99, 266], [99, 327], [110, 116], [115, 308], [260, 446], [442, 447], [443, 310], [444, 445], [449, 448], [451, 450], [67, 266], [270, 311], [270, 321], [326, 260], [454, 456], [455, 457], [82, 105], [101, 112], [103, 111], [105, 321], [460, 461], [463, 462], [464, 465], [77, 101], [264, 319], [467, 468], [77, 105], [284, 408], [470, 471], [67, 320], [99, 107], [473, 474], [73, 110], [101, 105], [103, 114], [109, 314], [110, 117], [110, 477], [117, 326], [122, 97], [298, 478], [476, 484], [480, 479], [482, 483], [485, 487], [84, 97], [98, 277], [489, 490], [97, 114], [109, 109], [312, 493], [492, 121], [494, 495], [325, 276], [79, 115], [97, 122], [105, 310], [114, 118], [269, 501], [498, 502], [499, 500], [503, 504], [505, 105], [66, 111], [108, 277], [116, 328], [507, 508], [509, 111]], 'pad': 256}
"""HumanityAI P31 · tokenizer byte fallback con 252 fusioni lessicali, senza vocabolari di terzi."""
import hashlib, json, re, collections
PAD,BOS,ANSWER,EOS = 256,257,258,259
SIZE = 512
LEX=re.compile(r'[^\W\d_]+|[\W\d_]+',re.UNICODE)
def stable(obj):return json.dumps(obj,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False)
def H(blob):return hashlib.sha256(blob).hexdigest()
def merge(seq,pair,index):
 out=[];i=0
 while i < len(seq):
  if i+1<len(seq) and seq[i]==pair[0] and seq[i+1]==pair[1]:
   out.append(index);i+=2
  else:out.append(seq[i]);i+=1
 return tuple(out)
def train_tokenizer(lines):
 counter=collections.Counter()
 for row in lines:
  counter.update(tuple(word.encode()) for word in LEX.findall(row) if word.isalpha())
 codes=[];tokens={i:bytes([i]) for i in range(256)};seen=set(tokens.values())
 for k in range(260,SIZE):
  freq=collections.Counter()
  for seq,n in counter.items():
   for p in zip(seq,seq[1:]):freq[p]+=n
  top=next((p for p in sorted(freq,key=lambda p:(-freq[p],p)) if tokens[p[0]]+tokens[p[1]] not in seen),None)
  if top is None:raise ValueError('insufficient distinct merges')
  a,b=top;tokens[k]=tokens[a]+tokens[b];seen.add(tokens[k])
  codes.append([a,b])
  new=collections.Counter()
  for seq,n in counter.items():new[merge(seq,top,k)]+=n
  counter=new
 return dict(kind='humanity-p31-byte-bpe-v1',merges=codes,pad=PAD,bos=BOS,answer=ANSWER,eos=EOS)
class Codec31:
 def __init__(self,obj):
  if obj['kind']!='humanity-p31-byte-bpe-v1' or len(obj['merges'])!=252 or [obj[k] for k in ('pad','bos','answer','eos')]!=[256,257,258,259]:raise ValueError('contract')
  self.pairs={}
  self.vocab={i:bytes([i]) for i in range(256)}
  for i,(l,r) in enumerate(obj['merges'],260):
   if (l,r) in self.pairs:raise ValueError('duplicate')
   self.vocab[i]=self.vocab[l]+self.vocab[r]
   self.pairs[l,r]=i
  if len(set(self.vocab.values()))!=508:raise ValueError('not distinct')
  self.memo={}
 def units(self,word):
  if word not in self.memo:
   seq=tuple(word.encode())
   while len(seq)>1:
    best=min((self.pairs.get(p,SIZE),p) for p in zip(seq,seq[1:]))
    if best[0]==SIZE:break
    seq=merge(seq,best[1],best[0])
   self.memo[word]=seq
  return self.memo[word]
 def encode(self,text):
  assert isinstance(text,str)
  z=[]
  for word in LEX.findall(text):
   if word.isalpha():z.extend(self.units(word))
   else:z.extend(word.encode())
  return z
 def decode(self,ids):
  return b''.join(self.vocab[i] for i in ids).decode()
 def prompt(self,text):
  return [BOS]+self.encode(text)+[ANSWER]
 def render(self,ids):
  if EOS not in ids:return None
  try:return self.decode(ids[:ids.index(EOS)])
  except (KeyError,UnicodeDecodeError):return None


"""HumanityAI P31 · decoder autonomo 31.730.176 pesi. PyTorch, nessun hub o servizio."""
import math
import torch as t
import torch.nn as nn
import torch.nn.functional as F
D,HEADS,KV,DEPTH,FF,CONTEXT,VOCAB=512,8,4,10,1536,128,512
PARAMETERS=31730176
class Scale31(nn.Module):
 def __init__(self):
  super().__init__()
  self.scale=nn.Parameter(t.ones(D))
 def forward(self,x):
  y=x.float()
  return (self.scale*(y*t.rsqrt(y.square().mean(-1,keepdim=True)+1e-5))).to(x.dtype)
def rotate31(x,c,s):
 a,b=x.chunk(2,-1)
 return t.cat((a*c-b*s,a*s+b*c),dim=-1)
class Block31(nn.Module):
 def __init__(self):
  super().__init__()
  self.na=Scale31()
  self.nf=Scale31()
  self.qkv=nn.Linear(D,2*D,bias=False)
  self.proj=nn.Linear(D,D,bias=False)
  self.gate_up=nn.Linear(D,2*FF,bias=False)
  self.down=nn.Linear(FF,D,bias=False)
 def forward(self,x,c,s):
  b,w,_=x.shape
  q,k,v=self.qkv(self.na(x)).split((D,D//2,D//2),-1)
  q=rotate31(q.view(b,w,HEADS,64).transpose(1,2),c,s)
  k=rotate31(k.view(b,w,KV,64).transpose(1,2),c,s)
  v=v.view(b,w,KV,64).transpose(1,2)
  attn=F.scaled_dot_product_attention(q,k.repeat_interleave(2,dim=1),v.repeat_interleave(2,dim=1),dropout_p=0.,is_causal=True)
  x=x+self.proj(attn.transpose(1,2).reshape(b,w,D))
  a,z=self.gate_up(self.nf(x)).chunk(2,-1)
  return x+self.down(F.silu(a)*z)
class Model31(nn.Module):
 def __init__(self):
  super().__init__()
  self.tokens=nn.Embedding(VOCAB,D)
  self.blocks=nn.ModuleList(Block31() for _ in range(DEPTH))
  self.norm=Scale31()
  ang=t.arange(CONTEXT).float()[:,None]*(10000.**(-t.arange(32).float()/32))[None,:]
  self.register_buffer('c',ang.cos()[None,None,:,:],persistent=False)
  self.register_buffer('s',ang.sin()[None,None,:,:],persistent=False)
  with t.no_grad():
   for name,v in self.named_parameters():
    if v.ndim>=2:
     scale=.02/math.sqrt(2*DEPTH) if name.endswith(('.proj.weight','.down.weight')) else .02
     nn.init.normal_(v,0.,scale)
  if sum(v.numel() for v in self.parameters())!=PARAMETERS:raise ValueError('architecture')
 def forward(self,ids,positions=None):
  if ids.ndim!=2 or ids.size(1)>CONTEXT or ids.size(1)<1:raise ValueError('context')
  x=self.tokens(ids)
  if x.is_cuda and t.is_autocast_enabled('cuda'):x=x.to(t.get_autocast_dtype('cuda'))
  c=self.c[:,:,:ids.size(1)].to(x.dtype);s=self.s[:,:,:ids.size(1)].to(x.dtype)
  for layer in self.blocks:x=layer(x,c,s)
  if positions is not None:x=x[t.arange(ids.size(0),device=ids.device),positions]
  return F.linear(self.norm(x),self.tokens.weight)


"""Controllo aritmetico separato dalla rete, arrotondamento a metà verso l'alto."""
import re
def valuta_percentuale(testo,terminato=True):
 if not terminato:return {'esito':'risposta troncata'}
 tokens=re.fullmatch(r'(0|[1-9][0-9]{0,2}|\?)/([1-9][0-9]{0,2}|\?)=((?:[1-9][0-9]?|0|100)\.[0-9]|\?)%',testo)
 if not tokens:return {'esito':'formato non riconosciuto'}
 n,d,pr=tokens.groups()
 if '?' in (n,d,pr):return {'esito':'dati incompleti'}
 a,b,printed=int(n),int(d),int(pr.replace('.',''))
 if a>b or printed>1000:return {'esito':'valori fuori intervallo'}
 # 1000 = percento moltiplicato per 10. Mai approssimare prima dell'arrotondamento.
 v=(2*1000*a+b)//(2*b)
 return dict(esito='coerente' if v==printed else 'incongruenza',calcolato=f'{v//10}.{v%10}%',dichiarato=pr+'%',scarto_decimi=printed-v)


"""Lettore di riferimento. Solo schede autorizzate, nessun accesso alla rete. Legge un solo checkpoint esplicito."""
from pathlib import Path
import sys,os,hashlib,json,argparse
if not __debug__:raise SystemExit(4)
os.umask(0o077)
os.environ.update(CUBLAS_WORKSPACE_CONFIG=':4096:8',HF_HUB_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',HF_HUB_DISABLE_IMPLICIT_TOKEN='1')
if sys.platform=='darwin':raise SystemExit('Questo pacchetto è riservato al runtime Linux isolato.')
def offline(event,args):
 if event in ('socket.connect','socket.getaddrinfo','socket.sendto','socket.bind'):raise PermissionError('offline')
def artifact(path,expected):
 assert path.is_file() and path.resolve()==path and path.stat().st_size<=127000000
 with path.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==expected
def run():
 p=argparse.ArgumentParser(description='P31 · Trascrizione di brevi schede con percentuali. Uso sperimentale.')
 p.add_argument('--pesi',required=True,type=Path,help='Uno dei sette file .safetensors verificati.')
 p.add_argument('--ingressi',required=True,type=Path,help='JSONL con id e q. Niente dati sensibili.')
 p.add_argument('--uscita',required=True,type=Path,help='Nuovo file JSONL. Conserva risposte grezze e operazioni separate.')
 opts=p.parse_args()
 root=Path(__file__).parent.resolve()
 weights=opts.pesi.absolute()
 prompts=opts.ingressi.absolute()
 output=opts.uscita.absolute()
 assert not output.exists() and output.resolve()==output and not output.is_symlink()
 assert weights.name in KNOWN and prompts.is_file() and prompts.resolve()==prompts and prompts.stat().st_size<=500000
 artifact(weights,KNOWN[weights.name])
 assert t.__version__=='2.14.1+cu130' and t.version.cuda=='13.0'
 assert t.cuda.device_count()==1 and t.cuda.get_device_name()=='NVIDIA L4' and t.cuda.get_device_capability()==(8,9)
 t.cuda.set_device(0);t.use_deterministic_algorithms(True);t.set_float32_matmul_precision('highest')
 t.backends.cudnn.benchmark=False;t.backends.cudnn.deterministic=True;t.backends.cuda.matmul.allow_tf32=False
 t.backends.cuda.enable_cudnn_sdp(False);t.backends.cuda.enable_flash_sdp(False);t.backends.cuda.enable_mem_efficient_sdp(False);t.backends.cuda.enable_math_sdp(True)
 import safetensors
 from safetensors.torch import load_file
 assert safetensors.__version__=='0.8.0'
 sys.addaudithook(offline)
 assert H(stable(CODEBOOK).encode())=='31e948a3679581112a78c7e0ab582fef54fc164a243b799952ec4169c88c54ef'
 tok=Codec31(CODEBOOK)
 rows=[json.loads(line) for line in prompts.read_bytes().splitlines()]
 assert 1<=len(rows)<=1024
 assert all(set(r)=={'id','q'} and type(r['id']) is str and 0<len(r['id'])<=128 and type(r['q']) is str and r['q'].strip() for r in rows)
 assert len(set(r['id'] for r in rows))==len(rows)
 seq=[tok.prompt(r['q']) for r in rows]
 if max(map(len,seq))>108:raise ValueError('Richiesta oltre i 108 token. Nessun troncamento automatico.')
 assert all(tok.decode(s[1:-1])==r['q'] for s,r in zip(seq,rows))
 t.manual_seed(30122315)
 state=load_file(str(weights),device='cpu')
 assert len(state)==62 and all(z.dtype==t.float32 and t.isfinite(z).all() for z in state.values())
 model=Model31();model.load_state_dict(state,strict=True);model.to('cuda').eval()
 result=[]
 with t.inference_mode():
  for start in range(0,len(seq),64):
   actual=seq[start:start+64];group=actual+[actual[-1]]*(64-len(actual))
   x=t.tensor([p+[PAD]*(128-len(p)) for p in group],device='cuda',dtype=t.long)
   at=t.tensor([len(p)-1 for p in group],device='cuda')
   batch=t.arange(64,device='cuda')
   found=[[] for _ in group]
   for j in range(19):
    with t.autocast('cuda',dtype=t.bfloat16):logits=model(x,at)
    assert logits.shape==(64,512) and t.isfinite(logits).all()
    z=logits.argmax(-1);at+=1;x[batch,at]=z
    for target,word in zip(found,z.tolist()):
     if EOS not in target:target.append(word)
    if all(EOS in z for z in found):break
   for req,ids in zip(rows[start:start+len(actual)],found):
    eos=ids[-1]==EOS
    content=ids[:-1] if eos else ids
    invalid=any(i in (PAD,ANSWER,BOS) for i in content)
    text=b''.join(tok.vocab[i] for i in content if i not in (PAD,ANSWER,BOS)).decode('utf-8',errors='replace')
    invalid=invalid or '\ufffd' in text
    calc={'esito':'token non valido'} if invalid else valuta_percentuale(text,eos)
    result.append(dict(id=req['id'],risposta=text,eos=eos,ids=ids,invalidi=invalid,controllo_sull_estratto=calc))
 assert len(result)==len(rows)
 blob=(''.join(stable(r)+'\n' for r in result)).encode()
 with output.open('xb') as fd:fd.write(blob)
 artifact(output,H(blob))
 print('P31-CLI',weights.stem,len(rows),H(blob),flush=True)
if __name__=='__main__':run()


