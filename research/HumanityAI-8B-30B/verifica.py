# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 HumanityAI
"""Ricalcolo offline di statistiche aggregate. Nessuna libreria esterna o inferenza."""
import collections, hashlib, itertools, json, math, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SHA='b586a146d58250db64681d17e96b8764f73410c8bc28340cd1c9471f15ef1d5d'

def check(ok,why='incoerenza'):
    if not ok: raise ValueError(why)
def square(m,n):
    check(len(m)==n and all(len(row)==n for row in m))
    check(all(type(q) is int and q>=0 for row in m for q in row))
def rounded(x):return round(float(x),9)
def total(m):return sum(map(sum,m))
def correct(m):return sum(x[i] for i,x in enumerate(m))
def dist(delta):
    ways={0:1}
    for d in delta:
        if not d:continue
        next_=collections.Counter()
        for value,k in ways.items():
            next_[value+d]+=k;next_[value-d]+=k
        ways=next_
    return ways
def sign_p(delta):
    target=abs(sum(delta));w=dist(delta)
    return sum(k for v,k in w.items() if abs(v)>=target)/sum(w.values())
def mcnemar(g,l):
    n=g+l
    return min(1.,sum(math.comb(n,i) for i in range(min(g,l)+1))/2**n*2)
def holm(ps):
    keys=sorted(ps,key=lambda k:ps[k]);level=0.;out={}
    for i,k in enumerate(keys):
        level=min(1.,max(level,(len(keys)-i)*ps[k]))
        out[k]=rounded(level)
    return out
def contrast(data,a=None,b=None):
    tab=data['tabella'];square(tab,2)
    n=total(tab);check(n>0)
    x,g=tab[0];l,t=tab[1]
    if a is not None:check(a==l+t)
    if b is not None:check(b==g+t)
    info={}
    for key,blocks in data['blocchi'].items():
        z=[v for _,v in blocks]
        check(sum(m for m,v in blocks)==n and sum(z)==g-l and all(0<m<n and abs(v)<=m for m,v in blocks))
        check(sum(abs(v) for v in z)<=g+l)
        loo=[100*(g-l-v)/(n-m) for m,v in blocks]
        info[key]=dict(n_blocchi=len(z),non_nulli=sum(v!=0 for v in z),
                       p_segni=rounded(sign_p(z)),omettendo_un_blocco_pp=[rounded(min(loo)),rounded(max(loo))])
    return dict(n=n,prima=t+l,dopo=t+g,guadagni=g,perdite=l,entrambe=t,nessuna=x,
         saldo_pp=rounded(100*(g-l)/n),p_righe=rounded(mcnemar(g,l)),blocchi=info)
def multiplicity(stats):
    out={}
    for name in ['righe',*next(iter(stats.values()))['blocchi']]:
        out[name]=holm({k: (v['p_righe'] if name=='righe' else v['blocchi'][name]['p_segni']) for k,v in stats.items()})
    return out
def cm4(data,n):
    square(data,4);check(all(sum(row)==n//4 for row in data))
    return correct(data)
def parity(d):
    # Le due righe valide di ciascun distrattore hanno sempre lo stesso
    # simbolo. Gli apporti sono pari. Non serve riconoscere la chiave.
    out={}
    for split,row in d.items():
        n=row['n'];g=row['quartetti'];mix=row['coppie_uguali_o_miste']
        check(row['stesso_multinsieme']==g and row['distrattori_doppi']==2*g and n==4*g)
        check(mix[0]+mix[1]==mix[2]+mix[3]==mix[4]==mix[5]==g)
        cm=[[0]*4 for _ in range(4)]
        classes=[0,0,1,1,2,3]
        for j,s in enumerate(('++','+0','--','-0','00','+-')):
            results=set()
            for u,v in itertools.product('+-0',repeat=2):
                valid=s+u*2+v*2
                a,b=valid.count('+')%2,valid.count('-')%2
                results.add({(0,0):2,(1,0):0,(0,1):1,(1,1):3}[a,b])
            check(len(results)==1)
            cm[classes[j]][results.pop()]+=mix[j]
        check(cm==row['matrice'])
        # Un quartetto perfetto richiede contemporaneamente le due coppie miste.
        check(sum((k%4>=2 and (k//2)%4>=2) for k in range(g))==row['perfetti'])
        out[split]=dict(n=n,esatte=cm4(cm,n),percento=rounded(correct(cm)*100/n),perfetti=row['perfetti'])
    return out

def harm_bounds(info,left,right):
    # Tutti i conteggi compatibili per classe, dati le marginali e il totale delle perdite.
    l=info['perdite']
    n=info['n']//4
    x=[max(0,a-b) for a,b in zip(left,right)]
    y=[min(a,n-b) for a,b in zip(left,right)]
    check(sum(x)<=l<=sum(y))
    def attainable(indices):
        other=set(range(4))-set(indices)
        minimum=max(sum(x[i] for i in indices),l-sum(y[i] for i in other))
        maximum=min(sum(y[i] for i in indices),l-sum(x[i] for i in other))
        change=sum(right[i]-left[i] for i in indices)
        return [[minimum,maximum],[minimum+change,maximum+change]]
    return dict(per_classe=[attainable([i]) for i in range(4)],segno=attainable([0,1]),assenza_conflitto=attainable([2,3]))
def group_bound_primary(info,observed_p):
    """Limiti sui conteggi di quartetti, senza ricostruire risultati di singoli casi.
    Per ogni quartetto il saldo è in [-3,3] poiché nessun modello fa 4/4.
    Una soluzione ammissibile deve dare il valore esatto del test dei segni
    riportato. La procedura produce limiti esterni, ignorando altri vincoli.
    """
    g=info['guadagni'];l=info['perdite'];check(g+l<=36)
    target=abs(g-l);cap=g+l
    possible=set()
    for c in range(cap//3+1):
        for b in range((cap-3*c)//2+1):
            for a in range((cap-3*c-2*b)%2,cap-3*c-2*b+1,2):
                mag=a+2*b+3*c
                if mag<target or a+b+c>48:continue
                dist_=dist([1]*a+[2]*b+[3]*c)
                p=sum(n for x,n in dist_.items() if abs(x)>=target)/sum(dist_.values())
                if p!=observed_p:continue
                pos=(mag+g-l)//2
                for c1 in range(c+1):
                    for b1 in range(b+1):
                        a1=pos-2*b1-3*c1
                        if not 0<=a1<=a:continue
                        win=a1+b1+c1;loss=a+b+c-win
                        possible.add((win,loss,48-win-loss))
    check(possible,'nessuna soluzione al controllo di compatibilita')
    return [[min(seq),max(seq)] for seq in zip(*possible)]
def native_pair(z,src,dst):
    pair=contrast(z,src['stati'][0],dst['stati'][0])
    cm=z['transizioni'];square(cm,4)
    check(list(map(sum,cm))==src['stati'] and list(map(sum,zip(*cm)))==dst['stati'])
    check(pair['entrambe']==cm[0][0])
    before,after=src['stati'],dst['stati']
    delta=after[0]-before[0];n=pair['n']
    pair['perdite_errore_formato_taglio']=cm[0][1:]
    pair['guadagni_da_errore_formato_taglio']=[r[0] for r in cm[1:]]
    pair['estremi_con_risposte_trattenute_pp']=[rounded(100*x/n) for x in (delta-before[2],delta+after[2])]
    pair['utilita_errore_meno_uno']=delta-(after[1]-before[1])
    return pair


def compute(data):
    check(set(data)=={'edizione','quartine','pilota','tre_fasi','nativo','generazione'})
    out={}
    q=data['quartine'];v=q['varianti']
    check(q['n']==120 and q['repliche']==2)
    for name,row in v.items():
        check(len(row['ordini'])==2)
        for x in row['ordini']:
            check(sum(x['scelte'])==120 and 0<=x['token_esatto']<=x['token_lettera']<=120)
            square(x['astensione'],2);check(list(map(sum,x['astensione']))==[6,6])
        check(0<=row['giuste_due']<=row['opzione_fissa']<=120-row['lettera_fissa'])
    kinds=['prima','rotazione','entrambe']
    qs={x:{} for x in kinds}
    for key,pair in q['confronti'].items():
        b,a=key.split('_vs_')
        for i,k in enumerate(kinds):
            def metric(tag):return v[tag]['giuste_due'] if i==2 else v[tag]['ordini'][i]['esatte']
            qs[k][key]=contrast(pair[k],metric(a),metric(b))
    out['quartine']=qs
    out['holm_quartine_prima']=multiplicity(qs['prima'])
    native=data['nativo'];v=native['varianti']
    check(native['cap']==4096 and native['n']==10 and native['repliche']==2)
    for x in v.values():
        check(sum(x['stati'])==10 and x['passi']<=4096 and len(x['secondi'])==2)
        check(x['passi']<=x['token_out']<=10*x['passi'] and total(x['astensione'])==3)
    out['nativo']={}
    for key,pair in native['confronti'].items():
        b,a=key.split('_vs_')
        out['nativo'][key]=native_pair(pair,v[a],v[b])
    out['holm_nativo']=multiplicity(out['nativo'])
    gen=data['generazione'];v=gen['varianti']
    for k,node in v.items():
        check([sum(col) for col in zip(*node['per_tipo'])]==[node['n'],node['esatte'],node['tollerante'],node['tagli']])
    out['generazione']={}
    for key,pair in gen['confronti'].items():
        b,a=key.split('_vs_')
        x=contrast(pair['stretta']);y=contrast(pair['sensibilita'])
        cm=pair['transizioni'];square(cm,3)
        check(x['n']==total(cm)==y['n']==min(v[a]['n'],v[b]['n']))
        check(x['prima']==sum(cm[0]) and x['dopo']==sum(r[0] for r in cm) and x['entrambe']==cm[0][0])
        out['generazione'][key]=dict(stretta=x,sensibilita=y)
    p=data['pilota'];v=p['varianti']
    check(p['n']==96 and p['repliche']==2)
    out['pilota_conteggio']=cm4(p['conteggio'],96)
    out['pilota']={}
    for key,pair in p['confronti'].items():
        b,a=key.split('_vs_')
        out['pilota'][key]=contrast(pair,cm4(v[a]['matrice'],96),cm4(v[b]['matrice'],96))
    f=data['tre_fasi'];v=f['varianti']
    check(f['n']==192 and f['repliche']==2 and f['quartetti']==48 and f['parametri']==175988736)
    check(all(u['perfetti']==0 and u['esatte']==sum(u['classi']) for u in v.values()))
    out['parita']=parity(f['parita'])
    updates=f['aggiornamenti']
    check(sum(u['attivi'] for u in updates.values())==36)
    check(all(a['tentativi']==a['attivi'] and a['esempi']==8*a['attivi']
          and 0<a['coefficienti_bf16_cambiati']<=f['parametri'] for a in updates.values()))
    check(sum(f['gruppi_rl'][:3])==48 and 0<f['gruppi_rl'][3]<48*16)
    out['tre_fasi']={}
    for key,pair in f['confronti'].items():
        b,a=key.split('_vs_')
        z=contrast(pair,v[a]['esatte'],v[b]['esatte'])
        check(z['blocchi']['testo']['p_segni']==rounded(pair['p_testi_ricevuta']))
        check(z['n']==192)
        z['limiti_perdite_poi_guadagni']=harm_bounds(z,v[a]['classi'],v[b]['classi'])
        if key=='rlvr_vs_control':
            z['limiti_quartetti_meglio_peggio_pari']=group_bound_primary(z,pair['p_quartetti_ricevuta'])
            it=v[b]['it']-v[a]['it'];en=z['dopo']-z['prima']-it
            z['effetto_it_en']=[it,en]
            z['criteri']=[z['saldo_pp']>=5,pair['ic95_ricevuta'][0]>0,min(it,en)>=0,
                          v[b]['perfetti']>v[a]['perfetti'],sum(v[b]['classi'][:2])>sum(v[a]['classi'][:2])]
            check(all(z['criteri'])==f['soglia_superata'])
        out['tre_fasi'][key]=z
    return out

def selftest():
    for values in ([],[0]*9,[1,1,1,1],[-1,2,-3,3,1],[1,-1,2,2,2]):
        observed=abs(sum(values))
        direct=sum(abs(sum(v*s for v,s in zip(values,seq)))>=observed for seq in itertools.product([-1,1],repeat=len(values)))
        check(sign_p(values)==direct/2**len(values))
    for i in range(9):
        for j in range(9):check(mcnemar(i,j)==sign_p([1]*i+[-1]*j))
    check(holm({'u':.01,'v':.02,'w':.021})=={'u':.03,'v':.04,'w':.04})
    check(contrast({'tabella':[[1,0],[0,2]],'blocchi':{'t':[[1,0],[2,0]]}})['p_righe']==1)
    try:contrast({'tabella':[[1,0],[0,2]],'blocchi':{'t':[[1,0],[2,1]]}})
    except ValueError:pass
    else:raise ValueError('incongruenza non rilevata')

def main():
    selftest()
    raw=(ROOT/'statistiche.json').read_bytes()
    check(hashlib.sha256(raw).hexdigest()==SHA,'impronta statistiche')
    analysis=compute(json.loads(raw))
    result=(json.dumps(analysis,sort_keys=True,allow_nan=False,indent=2)+'\n').encode()
    if sys.argv[1:]==['--json']:
        sys.stdout.buffer.write(result)
        return
    check(len(sys.argv)==1,'usare senza opzioni o con --json')
    check((ROOT/'ricalcolo.json').read_bytes()==result,'ricalcolo discordante')
    print('OK  |  statistiche, controlli, ricalcolo')
    print('SHA-256',hashlib.sha256(result).hexdigest())
    print('Tre fasi e controllo su 192 casi, 48 quartetti')
    contrast_=analysis['tre_fasi']['rlvr_vs_control']
    print(contrast_['dopo'],'contro',contrast_['prima'],'|',contrast_['guadagni'],'guadagni e',contrast_['perdite'],'perdite')
    print('Regola di parità',analysis['parita']['test']['esatte'])
if __name__=='__main__':main()
