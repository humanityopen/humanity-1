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


