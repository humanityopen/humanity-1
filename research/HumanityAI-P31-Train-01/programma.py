if not __debug__:raise SystemExit(4)
PINMETA='ef992e174a4591c67e3bf748d836219e7485719b5f336584a936e1673e78cbce'
PLAN31='c0dcd16a637828d1e2fb63b594c4936001645309c341f34ccfbba9b28822d39a'
PILOT31='2740832b68591614cfd3b6cabc23ff8ea4526d74276f175e961cbf35f91b95ba'
INITIAL31='83be6ecbffd82ec689e6fc9b085bb44252b06cd9fba5b23dad8f5b35ab221daf'
"""Sole condizioni Colab P31. Niente download nel programma, nessun invio di risultati remoto."""
from pathlib import Path
import math,sys,os,time,hashlib,random,json,struct,itertools,contextlib,gc,gzip,re
if not __debug__:raise SystemExit('debug required')
os.umask(0o077)
os.environ.update(CUBLAS_WORKSPACE_CONFIG=':4096:8',TOKENIZERS_PARALLELISM='false',HF_HUB_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',HF_HUB_DISABLE_IMPLICIT_TOKEN='1')
import torch as t
import torch.nn.functional as F
import safetensors
from safetensors.torch import save_file,load_file
def reject31(event,args):
 if event in ('socket.connect','socket.getaddrinfo','socket.sendto','socket.bind'):raise PermissionError('offline')
sys.addaudithook(reject31)
assert Path.cwd().resolve()==Path('/content') and not Path('/content/drive/MyDrive').is_dir()
assert t.__version__=='2.14.1+cu130' and t.version.cuda=='13.0' and safetensors.__version__=='0.8.0'
assert t.cuda.device_count()==1 and t.cuda.get_device_capability()==(8,9) and t.cuda.get_device_name()=='NVIDIA L4'
assert t.cuda.is_bf16_supported(including_emulation=False)
t.cuda.set_device(0)
dev=t.device('cuda:0')
t.use_deterministic_algorithms(True);t.backends.cuda.matmul.allow_tf32=False
t.backends.cudnn.benchmark=False;t.backends.cudnn.deterministic=True
t.backends.cuda.enable_cudnn_sdp(False);t.backends.cuda.enable_flash_sdp(False);t.backends.cuda.enable_mem_efficient_sdp(False);t.backends.cuda.enable_math_sdp(True)
t.set_float32_matmul_precision('highest')
SEED=30122315
def reset31():
 random.seed(SEED);t.manual_seed(SEED)
def now31():
 t.cuda.synchronize();return time.monotonic()
def event31(ev,**extra):print('HUMANITY-P31',stable(dict(event=ev,**extra)),flush=True)
def pinfile31(path):
 assert path.is_file() and path.resolve()==path
 with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save31(path,blob):
 assert path.resolve()==path
 with path.open('xb') as f:f.write(blob)
 assert pinfile31(path)==H(blob)
def moment31(state):
 h=hashlib.sha256()
 for key,value in sorted(state.items()):
  x=value.detach().to('cpu').contiguous()
  assert x.dtype==t.float32 and t.isfinite(x).all()
  h.update(stable([key,list(x.shape)]).encode())
  h.update(x.numpy().tobytes())
 return h.hexdigest()
def copy31(model):
 return {k:x.detach().to(device='cpu',dtype=t.float32,copy=True).contiguous() for k,x in model.state_dict().items()}
def init31():
 reset31()
 net=Model31().to(dev)
 assert all(p.requires_grad and p.dtype==t.float32 for p in net.parameters())
 return net
def auto31():return t.autocast('cuda',dtype=t.bfloat16)
def adam31(net,lr,wd):
 return t.optim.AdamW(net.parameters(),lr=lr,betas=(.9,.95),eps=1e-8,weight_decay=wd,foreach=False,fused=True)
def pre31(net,opt,lr,x,y,inspect=False):
 for group in opt.param_groups:group['lr']=lr
 opt.zero_grad(set_to_none=True)
 with auto31():
  out=net(x)
  assert out.dtype==t.bfloat16
  loss=F.cross_entropy(out.reshape(-1,VOCAB),y.reshape(-1))
 loss.backward()
 norm=nn.utils.clip_grad_norm_(list(net.parameters()),1.0,foreach=False,error_if_nonfinite=True)
 if inspect:
  assert all(p.grad is not None and t.count_nonzero(p.grad).item()>0 for p in net.parameters())
 opt.step()
 v=loss.item();k=norm.item()
 assert math.isfinite(v) and math.isfinite(k) and k>0
 return [v,k]
def lr31(i,n):
 ramp=min(128,max(8,n//16))
 if i<ramp:return 4.0e-4*(i+1)/ramp
 return 4.0e-5+(.5+.5*math.cos(math.pi*(i-ramp)/max(1,n-ramp-1)))*3.6e-4
def xy31(packed):
 tokens=t.frombuffer(packed,dtype=t.uint16).to(device=dev,dtype=t.long)
 return tokens[:-1].reshape(-1,128),tokens[1:].reshape(-1,128)
def order31(n,epoch):
 return t.randperm(n,generator=t.Generator(device='cpu').manual_seed(SEED+100+epoch)).to(dev)
def rows31(x,y,ids):
 return x.index_select(0,ids),y.index_select(0,ids)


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


"""HumanityAI P31 · testi sperimentali originali. Dati di prova separati dal generatore di addestramento."""
import random,math
NAMES=('ALBA','BRIO','CIMA','DUNA','ELIO','FARO','GALA','IRIS','LAGO','MELA','NEVE','ORO','PINO','RUBY','SOLE','TIMO','UVA','VELA','ZETA','MARE','QUARZO','LATTE','PORTO','RAMO')
TEMPLATES={
 'it':(
  '{name}: {n} su {d} ({p}%).',
  'Su {d} prove di {name}, {n} riuscite. Quota {p}%.',
  '{name} ha {n} esiti utili. Totale {d}, quota {p}%.',
  'Registro {name}. Quota {p}%, successi {n}, totale {d}.',
  'Gruppo {name}: prove {d}, quota {p}%, riuscite {n}.',
  'Quota del {p}% per {name}, con {n} su {d}.',
  '{name} | utili {n} | quota {p}% | prove {d}.',
  '{name}: {d} prove, {n} riuscite ({p}%).',
 ),
 'en':(
  '{name}: {n} out of {d} ({p}%).',
  'Of {d} trials in {name}, {n} passed. Rate {p}%.',
  '{name} has {n} valid items. Total {d}, rate {p}%.',
  'Record {name}. Rate {p}%, passed {n}, total {d}.',
  'Group {name}: trials {d}, rate {p}%, passed {n}.',
  'Rate of {p}% for {name}, with {n} of {d}.',
  '{name} | passed {n} | rate {p}% | trials {d}.',
  '{name}: {d} trials, {n} passed ({p}%).',
 )}
ASK={'it':('Estrai {name}.','Riprendi {name}.','Dati di {name}?','Copia {name}.'),
     'en':('Extract {name}.','Select {name}.','Data for {name}?','Copy {name}.')}
TAGS={'it':('Nota','Misure','Prospetto','Archivio','Verifica','Riepilogo','Osservazioni','Bollettino'),
      'en':('Note','Measures','Table','Archive','Check','Summary','Readings','Bulletin')}
def rounded(n,d):return (n*2000+d)//(2*d)
def shown(p):return str(p//10)+'.'+str(p%10)
def formatted(triple):
 n,d,p=triple
 return f'{n}/{d}={p}%'
def verdict(triple):
 n,d,p=triple
 if '?' in triple:return 'absent'
 return 'consistent' if shown(rounded(int(n),int(d)))==p else 'conflict'
def group31():
 ds=list(range(100,1000));random.Random(30100301).shuffle(ds)
 return dict(pre=ds[:560],sft=ds[560:690],dpo=ds[690:754],vr=ds[754:804],dev=ds[804:820])
BINS=group31()
def draw31(g,part,mode=None):
 d=g.choice(BINS[part]);n=g.randint(4,d-4)
 orig=rounded(n,d);p=orig
 if mode is None:mode=g.randrange(5)
 if mode in (2,3) or mode==4 and g.getrandbits(1):
  delta=g.choice([1,2,5,10,20,50,100,200])
  choices=[k for k in (p+delta,p-delta) if 0<k<1000]
  p=g.choice(choices)
 fields=[str(n),str(d),shown(p)]
 if mode==4:fields[g.randrange(3)]='?'
 return tuple(fields)
def report31(lang,name,triple,style):
 n,d,p=triple
 return TEMPLATES[lang][style].format(name=name,n=n,d=d,p=p)
def scene(g,part,lang,single=False):
 aa,bb=g.sample(NAMES,2)
 tag=g.choice(TAGS[lang]);x=draw31(g,part);y=draw31(g,part)
 while y==x:y=draw31(g,part)
 a,b=g.randrange(8),g.randrange(8)
 one=report31(lang,aa,x,a);two=report31(lang,bb,y,b)
 chosen=g.getrandbits(1) if not single else 0
 name=[aa,bb][chosen]
 main,other=(x,y) if not chosen else (y,x)
 packet=f'{tag} {g.randrange(10,100)}. '+one+(' '+two if not single else '')
 return packet,name,main,other
def stories():
 g=random.Random(30100304)
 reasons={'it':{'consistent':'Calcolo coerente.','conflict':'Incongruenza nei numeri.','absent':'Verifica incompleta.'},'en':{'consistent':'Consistent calculation.','conflict':'The figures conflict.','absent':'Cannot verify this record.'}}
 while True:
  lang='it' if not g.getrandbits(1) else 'en'
  packet,name,x,other=scene(g,'pre',lang,single=g.randrange(3)==0)
  style=g.randrange(6)
  tail=['',name+' = '+formatted(x),name+': '+reasons[lang][verdict(x)],'['+name+'] '+formatted(x),name+' '+formatted(x)+' '+reasons[lang][verdict(x)],formatted(x)+' ('+name+')'][style]
  yield packet+(' '+tail if tail else '')
def broken(g,x,other):
 ans=formatted(x)
 alt=formatted(other)
 if len(alt)==len(ans) and g.randrange(2):return alt
 i=g.choice([k for k,c in enumerate(ans) if c.isdigit()])
 c=str((int(ans[i])+g.randrange(1,10))%10)
 y=ans[:i]+c+ans[i+1:]
 assert y!=ans and len(y)==len(ans)
 return y
def label_stream(part):
 g=random.Random({'sft':30100305,'dpo':30100306,'vr':30100307,'dev':30100308}[part])
 used=set()
 for j in range(10**7):
  lang='it' if j%2==0 else 'en'
  packet,name,x,other=scene(g,part,lang,single=part=='sft' and j<1024)
  q=packet+' '+g.choice(ASK[lang]).format(name=name)
  if q in used:continue
  used.add(q)
  yield (q,formatted(x),broken(g,x,other) if part=='dpo' else '')


"""Code di dati di sola ricerca P31. Sempre la stessa scansione, senza file privati."""
from pathlib import Path
import array,itertools,struct,sys,os
def word_stream():
 return itertools.islice(stories(),4096)
def lexicon31():
 obj=train_tokenizer(word_stream())
 if H(stable(obj).encode())!='31e948a3679581112a78c7e0ab582fef54fc164a243b799952ec4169c88c54ef':raise ValueError('lexicon')
 return obj
def labels31(tok,stage,n):
 b=list(itertools.islice(label_stream(stage),n))
 data=[];langs=[0,0];mx=0
 for q,a,bad in b:
  p=tok.prompt(q);pos=tok.encode(a)+[EOS];neg=tok.encode(bad)+[EOS] if bad else []
  width=len(p)+max(len(pos),len(neg))
  assert len(pos)<=19 and len(p)<=108 and width<=128 and tok.decode(p[1:-1])==q and tok.render(pos)==a
  if neg:assert len(neg)==len(pos) and tok.render(neg)==bad and pos!=neg
  assert p[0]==BOS and p[-1]==ANSWER and not any(v in (PAD,ANSWER,BOS,EOS) for v in p[1:-1])
  mx=max(mx,width)
  data.append((p,pos,neg))
 assert len(set(q for q,a,bad in b))==n
 return data,dict(count=n,maximum=mx,sha=H(stable(b).encode()),token_sha=H(stable(data).encode()))
def original31(tok,n):
 if sys.byteorder!='little' or array.array('H').itemsize!=2:raise ValueError('little endian only')
 assert n>0 and n%128==0 and n<=2**26
 buf=array.array('H');hist=hashlib.sha256();seen=set()
 for line in stories():
  seq=tok.encode(line)
  assert len(seq)<128 and tok.decode(seq)==line
  item=line.encode();hist.update(struct.pack('<I',len(item)));hist.update(item)
  marker=hashlib.sha256(item).digest()
  if marker in seen:continue
  seen.add(marker)
  buf.append(BOS);buf.extend(seq);buf.append(EOS)
  if len(buf)>=n+1:break
 del buf[n+1:]
 return buf,dict(positions=n,pieces_touched=len(seen),text_stream=hist.hexdigest(),encoded=H(buf.tobytes()),width=128,rows=n//128)
def make31(n,sizes):
 voc=lexicon31();tok=Codec31(voc)
 packed,opis=original31(tok,n)
 splits={};labels={}
 for part in ('sft','dpo','vr','dev'):
  splits[part],labels[part]=labels31(tok,part,sizes[part])
 qs=[tuple(row[0]) for b in splits.values() for row in b]
 assert len(qs)==len(set(qs))==sum(sizes.values())
 meta=dict(lexicon=H(stable(voc).encode()),text=opis,splits=labels)
 return voc,packed,splits,meta

"""Revisione DPO prima del training. Permutazione delle sole risposte valide di addestramento."""
import re,collections
_first31=label_stream
def r31_negatives(rows):
 by_shape=collections.defaultdict(list)
 for i,(q,ans,unused) in enumerate(rows):
  shape=re.sub(r'[0-9]','D',ans)
  # Ordinare prima per totale, poi per numeratore, infine per percentuale.
  # Quando il totale è nascosto il secondo campo governa la somiglianza.
  n,d,p=re.fullmatch(r'([^/]+)/([^=]+)=([^%]+)%',ans).groups()
  by_shape[shape].append((d,n,p,i))
 out=[None]*len(rows)
 for shape,chosen in sorted(by_shape.items()):
  order=[i for d,n,p,i in sorted(chosen)]
  size=len(order);assert size>=2
  pairs=[];rest=order[:]
  # Coppie reciproche. Per le classi dispari resta un solo ciclo di tre.
  # Evita che il numero più piccolo sia sistematicamente il prescelto.
  while len(rest)>3:
   n=len(rest)
   for k in range(n-1):
    i,j=rest[k:k+2]
    if rows[i][1]==rows[j][1]:continue
    tail=rest[:k]+rest[k+2:]
    if max(collections.Counter(rows[t][1] for t in tail).values())<=(n-2)//2:break
   else:raise ValueError('nessuna coppia reciproca')
   pairs.extend(((i,j),(j,i)));rest=tail
  assert len(rest) in (2,3) and len({rows[t][1] for t in rest})==len(rest)
  pairs.extend(zip(rest,rest[1:]+rest[:1]))
  for i,j in pairs:
   q,a,_=rows[i];bad=rows[j][1]
   assert a!=bad and len(a)==len(bad)
   out[i]=(q,a,bad)
 assert collections.Counter(a for q,a,b in out)==collections.Counter(b for q,a,b in out)
 return out
def label_stream(part):
 if part!='dpo':
  yield from _first31(part)
  return
 yield from r31_negatives(list(itertools.islice(_first31('dpo'),2048)))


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


"""P31. Fasi supervisionate e apprendimento per preferenze. Non contiene test."""
def rate31(step,n,top):
 warm=max(2,n//16)
 assert 0<=step<n
 if step<warm:return top*(step+1)/warm
 return top*(.1+.45*(1+math.cos(math.pi*(step-warm)/max(1,n-warm-1))))
def pad31(rows):
 # Nessuna attenzione al futuro. Tutti i prefissi partono dalla colonna zero.
 assert rows and all(0<len(x)<=128 for x in rows)
 return t.tensor([list(x)+[PAD]*(128-len(x)) for x in rows],dtype=t.long,device=dev)
def supervise31(rows):
 # p include il simbolo ANSWER. La predizione del primo token usa l'ultima
 # posizione di p. Non si maschera un eventuale PAD generato dalla policy.
 ids=pad31([p+a for p,a in rows])
 start=t.tensor([len(p)-1 for p,a in rows],device=dev)
 width=t.tensor([len(a) for p,a in rows],device=dev)
 assert all(p[0]==BOS and p[-1]==ANSWER and 1<=len(a)<=19 and EOS not in a[:-1] for p,a in rows)
 r=t.arange(128,device=dev)[None,:]-start[:,None]
 mask=(r>=0)&(r<width[:,None])
 return ids,ids.roll(-1,dims=1),mask
def action31(distribution,ys):
 return distribution.gather(-1,ys.unsqueeze(-1)).squeeze(-1)
def sums31(net,batch):
 x,y,m=batch
 with auto31():out=net(x)
 return (action31(F.log_softmax(out.float(),dim=-1),y)*m).sum(dim=-1)
def tokenloss31(net,batch):
 x,y,m=batch
 with auto31():out=net(x)
 return F.cross_entropy(out.float().flatten(0,1),y.masked_fill(~m,-100).flatten())
@t.no_grad()
def dev31(net,devrows):
 net.eval()
 nll=0.;n=0;ok=0;whole=0
 for i in range(0,len(devrows),64):
  x,y,m=supervise31([(p,a) for p,a,b in devrows[i:i+64]])
  with auto31():out=net(x)
  val=F.cross_entropy(out.float().flatten(0,1),y.masked_fill(~m,-100).flatten(),reduction='sum')
  n+=int(m.sum());nll+=val.item()
  good=out.argmax(-1)==y
  ok+=int((good&m).sum());whole+=int((good|~m).all(-1).sum())
 net.train()
 assert n>0 and math.isfinite(nll)
 return dict(tokens=n,correct=ok,teacher_all=whole,examples=len(devrows),nll=nll/n)
def update31(opt,net,loss,eta):
 for group in opt.param_groups:group['lr']=eta
 assert net.training and loss.requires_grad and loss.numel()==1
 loss.backward()
 norm=nn.utils.clip_grad_norm_(list(net.parameters()),1.0,foreach=False,error_if_nonfinite=True)
 assert all(v.grad is not None for v in net.parameters())
 v=loss.item();k=norm.item()
 assert math.isfinite(v) and math.isfinite(k) and k>=0
 opt.step();opt.zero_grad(set_to_none=True)
 return [v,k,eta]
def restore31(record,folder,label,frozen=False):
 f=folder/(label+'.safetensors');info=record['stages'][label]
 assert pinfile31(f)==info['sha']
 state=load_file(str(f),device='cpu')
 assert moment31(state)==info['moment']
 net=Model31()
 net.load_state_dict(state,strict=True);net.to(dev)
 if frozen:net.requires_grad_(False).eval()
 return net
def chunks31(rows,width,epochs,seed):
 assert len(rows)%width==0
 for epoch in range(epochs):
  idx=list(range(len(rows)));random.Random(SEED+seed+epoch).shuffle(idx)
  for off in range(0,len(idx),width):
   chosen=idx[off:off+width]
   yield chosen,[rows[i] for i in chosen]
def fit31(net,part,rows,rep,reference=None,mask=None):
 sizes={'sft':(128,3,200,.00015),'dpo':(64,2,300,.000008),'sft2':(64,2,300,.000008),'control':(16,1,400,.000002)}
 width,epochs,seed,peak=sizes[part];steps=len(rows)*epochs//width
 assert (reference is not None)==(part=='dpo') and (mask is not None)==(part=='control')
 assert mask is None or (len(mask)==steps and set(mask)<={True,False})
 trace=[];indexes=[]
 net.train().zero_grad(set_to_none=True)
 opt=adam31(net,peak,.01)
 for i,(idx,triples) in enumerate(chunks31(rows,width,epochs,seed)):
  indexes.append(idx)
  if mask is not None and not mask[i]:
   trace.append(None);continue
  chosen=[(p,a) for p,a,b in triples]
  extra=[]
  if reference is None:
   loss=tokenloss31(net,supervise31(chosen))
  else:
   bundle=supervise31(chosen+[(p,b) for p,a,b in triples])
   with t.no_grad():
    good,bad=sums31(reference,bundle).chunk(2)
   u,v=sums31(net,bundle).chunk(2)
   z=(u-v)-(good-bad)
   if not i:assert t.equal(u,good) and t.equal(v,bad)
   loss=-F.logsigmoid(.2*z).mean()
   extra=[int((z>0).sum()),int((u>v).sum()),float(z.detach().mean())]
  row=update31(opt,net,loss,rate31(i,steps,peak))+extra
  trace.append(row)
  if (i+1)%64==0:event31('adjust',rep=rep,stage=part,step=i+1,loss=row[0])
 return dict(trace=trace,order=H(stable(indexes).encode()),scheduled=steps,updates=sum(row is not None for row in trace))
FORM31=re.compile(r'([1-9][0-9]{0,2}|\?)/([1-9][0-9]{0,2}|\?)=((?:[1-9][0-9]?|0)\.[0-9]|\?)%')
def points31(tok,ids,target):
 assert EOS not in ids[:-1] and len(ids)<=19
 actual=tok.render(ids);want=tok.render(target)
 ok=FORM31.fullmatch(want);assert ok is not None
 hit=FORM31.fullmatch(actual or '')
 if hit is None:return 0
 return 9*int(actual==want)+3*sum(u==v for u,v in zip(hit.groups(),ok.groups()))
@t.no_grad()
def sample31(net,prompts,rg):
 import bisect
 n=len(prompts);assert n==64
 ids=pad31(prompts)
 at=t.tensor([len(p)-1 for p in prompts],device=dev)
 ar=t.arange(n,device=dev)
 actions=[[] for _ in prompts];data=[]
 for step in range(19):
  with auto31():out=net(ids)[ar,at]
  assert t.isfinite(out).all()
  data.append(out.clone())
  # CDF costruita nella stessa precisione e ordine, un sorteggio per riga.
  cdf=F.softmax(out.to('cpu',dtype=t.float64),dim=-1).cumsum(dim=1).tolist()
  nxt=[]
  for j,dist in enumerate(cdf):
   r=rg.random()
   if EOS in actions[j]:nxt.append(PAD);continue
   assert abs(dist[-1]-1)<1e-10
   dist[-1]=1.
   v=bisect.bisect_right(dist,r)
   assert 0<=v<VOCAB
   actions[j].append(v);nxt.append(v)
  at+=1;ids[ar,at]=t.tensor(nxt,device=dev)
  if all(EOS in y for y in actions):break
 return actions,t.stack(data,dim=1)
def reinforce31(net,ref,rows,tok,rep):
 assert len(rows)==512
 net.train().zero_grad(set_to_none=True)
 opt=adam31(net,.000002,.01)
 trace=[];mask=[];indexes=[];samples=[];rg=random.Random(SEED+500)
 for i,(idx,triples) in enumerate(chunks31(rows,16,1,400)):
  indexes.append(idx)
  ps=[p for p,a,b in triples for _ in range(4)]
  actions,original=sample31(net,ps,rg)
  groups=[]
  for j,(p,a,b) in enumerate(triples):
   groups.append([points31(tok,q,a) for q in actions[4*j:4*j+4]])
  mixed=sum(len(set(g))>1 for g in groups)
  mask.append(mixed>0)
  samples.append(dict(ids=idx,responses=actions,rewards=groups,mixed=mixed))
  if not mixed:
   trace.append(None);continue
  # LOO: il riferimento per una risposta è la media delle altre tre.
  scores=t.tensor(groups,dtype=t.float32,device=dev)
  adv=(4*scores-scores.sum(dim=1,keepdim=True)).reshape(-1)/54.
  assert abs(float(adv.sum()))<1e-4
  x,y,m=supervise31(list(zip(ps,actions)))
  with t.no_grad(),auto31():lp0=ref(x)[m].float().log_softmax(-1)
  with auto31():out=net(x)[m]
  # Parità di tutti i logits utilizzati nel campionamento rispetto al
  # ricalcolo con backprop. Il padding e il futuro non li influenzano.
  m0=t.arange(original.shape[1],device=dev)[None,:]<t.tensor([len(a) for a in actions],device=dev)[:,None]
  assert t.equal(out.detach(),original[m0])
  lp=out.float().log_softmax(-1)
  sample_ll=action31(lp,y[m])
  per_token_adv=adv[:,None].expand_as(m)[m]
  obj=-(sample_ll*per_token_adv).sum()/64
  kl=(lp.exp()*(lp-lp0)).sum()/64
  assert float(kl.detach())>=-1.e-5
  if not any(mask[:-1]):assert t.equal(lp.detach(),lp0)
  loss=obj+.04*kl
  trace.append(update31(opt,net,loss,rate31(i,32,.000002))+[float(obj.detach()),float(kl.detach()),mixed])
  if (i+1)%8==0:event31('adjust',rep=rep,stage='rlvr',step=i+1,mixed=mixed)
 assert len(samples)==len(mask)==32
 return dict(trace=trace,order=H(stable(indexes).encode()),scheduled=32,updates=sum(mask),samples=samples),mask


"""P31. Ogni registro contiene tutte le perdite e tutti i token campionati in RLVR."""
PARENTS={'init':None,'pre':'init','sft':'pre','dpo':'sft','rlvr':'dpo','sft2':'sft','control':'sft2'}
def save_stage31(net,folder,rep,state,label,info,devrows,clock,last):
 started=now31()
 assert label not in state['stages']
 f=folder/(label+'.safetensors');meta=folder/(label+'.json')
 current=copy31(net)
 moment=moment31(current)
 stats=dev31(net,devrows)
 parent=PARENTS[label]
 if parent is not None:
  assert (info['updates']==0)==(state['stages'][parent]['moment']==moment)
 else:
  assert moment==INITIAL31 and info['updates']==0
 if rep==1:
  assert not f.exists() and not f.is_symlink() and f.resolve()==f
  save_file(current,str(f))
 else:assert f.is_file() and f.resolve()==f
 sha=pinfile31(f)
 cached=load_file(str(f),device='cpu')
 assert len(current)==len(cached)==62
 assert set(current)==set(cached) and all(t.equal(cached[k],x) for k,x in current.items())
 assert moment31(cached)==moment
 record=dict(file=f.name,bytes=f.stat().st_size,sha=sha,moment=moment,dev=stats,parent=parent,**info)
 b=(stable(record)+'\n').encode()
 if rep==1:save31(meta,b)
 else:assert pinfile31(meta)==H(b) and meta.read_bytes()==b
 state['stages'][label]=record
 stamp=now31()
 clock['stages'][label]=dict(work=started-last,write_compare=stamp-started,peak=t.cuda.max_memory_allocated())
 event31('stage',rep=rep,stage=label,updates=info['updates'],sha=sha,moment=moment,dev_teacher=stats['teacher_all'],work=round(started-last,3))
 return stamp
def full31(folder,rep,pin):
 assert rep in (1,2) and folder.is_dir() and folder.resolve()==folder and pinfile31(folder/'programma.py')==pin
 start=now31()
 assert t.cuda.mem_get_info(0)[0]>21*1024**3
 t.cuda.reset_peak_memory_stats()
 event31('begin',rep=rep,steps=4096,seed=SEED,pin=pin)
 voc,buf,shards,meta=make31(2**25,dict(sft=16384,dpo=2048,vr=512,dev=256))
 assert H((stable(meta)+'\n').encode())==PINMETA
 tok=Codec31(voc)
 clock=dict(rep=rep,stages={})
 state=dict(version='HumanityAI-P31-01',job=folder.name,source=pin,pilot=PILOT31,plan=PLAN31,metadata=PINMETA,seed=SEED,inputs=meta,hardware=t.cuda.get_device_name(),torch=t.__version__,cuda=t.version.cuda,arch=PARAMETERS,stages={})
 x,y=xy31(buf);assert x.shape==y.shape==(262144,128)
 net=init31()
 def stage(label,info,last):
  return save_stage31(net,folder,rep,state,label,info,shards['dev'],clock,last)
 with t.no_grad(),auto31():
  e=x[:4].clone()
  a=net(e);e[:,64:]=(e[:,64:]+19)%512;b=net(e)
  assert t.equal(a[:,:64],b[:,:64]) and not t.equal(a[:,64:],b[:,64:])
 last=stage('init',dict(updates=0,scheduled=0,trace=[]),start)
 event31('input',rep=rep,metadata=PINMETA,positions=meta['text']['positions'],documents=meta['text']['pieces_touched'])
 net.train()
 opt=adam31(net,4.e-4,.1)
 trace=[];orders=[]
 for epoch in range(2):
  perm=order31(len(x),epoch)
  ids_cpu=perm.cpu()
  assert t.equal(t.sort(ids_cpu).values,t.arange(len(x)))
  orders.append(H(ids_cpu.numpy().tobytes()))
  for j,ids in enumerate(perm.split(128)):
   assert ids.shape==(128,)
   k=epoch*2048+j
   eta=lr31(k,4096)
   first,second=rows31(x,y,ids)
   val=pre31(net,opt,eta,first,second,k==0)
   trace.append(val+[eta])
   if (k+1)%256==0 or k==0:
    event31('pre',rep=rep,step=k+1,loss=val[0],mean=sum(r[0] for r in trace[-256:])/min(256,k+1),elapsed=round(now31()-last,3))
  end_state=moment31(copy31(net))
  receipt=(stable(dict(stage='epoch',epoch=epoch+1,order=orders[-1],trace=H(stable(trace).encode()),moment=end_state))+'\n').encode()
  f=folder/('epoca_'+str(epoch+1)+'.json')
  if rep==1:save31(f,receipt)
  else:assert pinfile31(f)==H(receipt)
  event31('epoch',rep=rep,epoch=epoch+1,moment=end_state)
 assert len(set(orders))==2 and len(trace)==4096 and min(item[1] for item in trace)>0
 del opt,x,y,buf
 net.zero_grad(set_to_none=True)
 last=stage('pre',dict(order=orders,trace=trace,scheduled=4096,updates=4096),last)
 last=stage('sft',fit31(net,'sft',shards['sft'],rep),last)
 ref=restore31(state,folder,'sft',True)
 last=stage('dpo',fit31(net,'dpo',shards['dpo'],rep,ref),last)
 del ref
 ref=restore31(state,folder,'dpo',True)
 info,mask=reinforce31(net,ref,shards['vr'],tok,rep)
 last=stage('rlvr',info,last)
 del ref,net
 net=restore31(state,folder,'sft')
 last=stage('sft2',fit31(net,'sft2',shards['dpo'],rep),last)
 last=stage('control',fit31(net,'control',shards['vr'],rep,mask=mask),last)
 stages=state['stages'];assert list(stages)==list(PARENTS)
 for u,v in [('dpo','sft2'),('rlvr','control')]:
  assert stages[u]['order']==stages[v]['order']
  assert [x is not None for x in stages[u]['trace']]==[x is not None for x in stages[v]['trace']]
 block=(stable(state)+'\n').encode()
 save31(folder/('registro_'+str(rep)+'.json'),block)
 clock['total']=now31()-start
 clock['peak']=t.cuda.max_memory_allocated()
 clock['reserved']=t.cuda.max_memory_reserved()
 save31(folder/('tempo_'+str(rep)+'.json'),(stable(clock)+'\n').encode())
 event31('finish',rep=rep,record=H(block),size=len(block),peak=clock['peak'],seconds=round(clock['total'],3))
if __name__=='__main__':full31(Path(__file__).parent,int(sys.argv[1]),sys.argv[2])


