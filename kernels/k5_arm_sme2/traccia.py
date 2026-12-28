"""Static check for write4.S: 512-bit streaming vectors, indices in units of 16 float32."""
from pathlib import Path
import re
code=Path(__file__).with_name('write4.S').read_text()
s=[l.strip() for l in code.splitlines() if l.strip() and not l.strip().startswith(('.', '//','_'))]
i=s.index('Lbatch32:');j=s.index('b.ne Lbatch32')
steps=int(next(l.split('#')[1] for l in s if l.startswith('mov w6')))
s=s[:i]+s[i+1:j]*steps+s[j+1:]
ptr=[0]*7
regs={};seq=[[] for _ in range(4)];dst={}
ptr[3]=16*128//16
for l in s:
 if l.startswith(('ptrue','zero','subs','ret')):continue
 if l.startswith('mov w6'):continue
 args=list(map(int,re.findall(r'-?\d+',l.split(' ',1)[1])))
 if l.startswith('add '):
  p,b,v=args
  assert v%64==0
  ptr[p]=ptr[b]+v//64
 elif l.startswith('ld1w '):
  r,t,p,b,d=args
  assert b in (0,1) and t==r+1 and p==8
  idx=ptr[b]+d
  assert 0<=idx and idx+1<4096 and idx%2==0
  regs[r]=(b,idx);regs[t]=(b,idx+1)
 elif l.startswith('fmopa '):
  a,p,q,x,y=args
  k=len(seq[a])
  assert regs[x]==(0,2*k+a//2) and regs[y]==(1,2*k+a%2)
  seq[a].append(k)
 elif l.startswith('mov w12'): off=args[-1]
 elif l.startswith('mova '):
  z,end,a,_,lo,hi=args
  assert (lo,hi)==(0,3) and end==z+3
  for k in range(4):regs[z+k]=(a,off+k)
 elif l.startswith('st1w '):
  z,end,p,b,d=args
  assert end==z+3 and p==8
  for k in range(4):
   a,c=regs[z+k]; pos=ptr[b]+d+k
   assert pos==128*(a//2)+16*(a%2)+c and pos not in dst and 0<=c<16
   dst[pos]=a,c
 else:raise ValueError(l)
assert len(dst)==64 and all(len(a)==2048 for a in seq)
print('OK. 4 x 2048 FMOPA ordinate, indirizzi di carico nei limiti, 64 vettori di uscita corretti e distinti per blocco 32x32.')
