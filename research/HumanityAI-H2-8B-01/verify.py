#!/usr/bin/env python3
# Copyright 2026 HumanityAI
# SPDX-License-Identifier: Apache-2.0
"""HumanityAI H2-8B-01. Offline paired counts from anonymous indicators."""
import csv
import hashlib
import io
import itertools
import json
import math
from pathlib import Path
import random
import re
import sys
from collections import Counter, defaultdict

ROOT = Path(__file__).resolve().parent
LST = ('qwen', 'k1', 'sft', 'dpo', 'rlvr', 'sft2', 'control')
RST = ('base', 'sft', 'dpo', 'rlvr', 'rlhf', 'sft2', 'sft3', 'control')
LCMP = (('rlvr','control'), ('k1','qwen'), ('sft','k1'), ('dpo','sft'),
        ('rlvr','dpo'), ('dpo','sft2'), ('control','sft2'),
        ('control','k1'), ('rlvr','k1'), ('rlvr','qwen'))
RCMP = (('rlhf','control'), ('rlhf','base'), ('rlhf','rlvr'), ('rlvr','sft3'),
        ('dpo','sft2'), ('rlvr','dpo'), ('dpo','sft'), ('sft2','sft'),
        ('sft3','sft2'), ('control','sft3'), ('control','base'), ('sft','base'),
        ('rlvr','base'), ('sft3','base'), ('rlhf','sft'), ('control','sft'))
LSCHEMA = 'split block task style lang variant stage ok cut invalid tokens ties bad_format trim right undue wrong void_known abstain invented void_missing reversed'
RSCHEMA = 'item family lang level kind stage ok cut bad_format undue invented missed abstain empty match_cut tokens seq_class'
NSCHEMA = 'block site field lang op change arm stage ok cut bad_format undue invented missing_digit wrong_lang wrong_number empty match_cut copied other alternative pair_same norm_class exact_class'
RULES = ['r%02d' % i for i in range(1,14)]
CSCHEMA = 'block arm ' + ' '.join(RULES)
FILES = {'LICENSES/Apache-2.0.txt','LICENSES/CC-BY-4.0.txt','README.md','README.en.md',
         'NOTICE.md','verify.py','results.json','data/l22.csv','data/r30.csv',
         'data/noaa.csv','data/controls.csv'}

def need(ok, what):
    if not ok:
        raise ValueError(what)

def checked_package():
    checks = ROOT / 'SHA256SUMS'
    need(checks.is_file() and not checks.is_symlink(),'SHA256SUMS')
    files = {}
    for line in checks.read_text(encoding='ascii').splitlines():
        sig, sep, name = line.partition('  ')
        need(sep and name in FILES and name not in files and re.fullmatch('[a-f0-9]{64}',sig), 'Manifest')
        f = ROOT / name
        need(f.is_file() and f.resolve()==f, 'File ' + name)
        files[name] = f.read_bytes()
        need(hashlib.sha256(files[name]).hexdigest()==sig, 'SHA256 ' + name)
    need(files.keys()==FILES, 'Inventory')
    return files

def table(blob, schema, size, labels, fields):
    source = csv.reader(io.StringIO(blob.decode('ascii'),newline=''), strict=True)
    names = schema.split()
    need(next(source,None)==names,'Header')
    out = []
    for row in source:
        need(len(row)==len(names),'Columns')
        d = {}
        for name,value in zip(names,row):
            if name in labels:
                need(value in labels[name], 'Category ' + name)
                d[name] = value
            else:
                need(re.fullmatch('0|[1-9][0-9]{0,2}',value), 'Integer ' + name)
                d[name] = int(value)
                lo,hi = fields.get(name,(0,1))
                need(lo<=d[name]<=hi,'Range ' + name)
        out.append(d)
    need(len(out)==size,'Rows')
    return out

def group(rows, key):
    groups = defaultdict(list)
    for row in rows:
        k = key(row) if callable(key) else row[key]
        groups[k].append(row)
    return dict(groups)

def check_panel(rows, stages, key, variables):
    for sub in group(rows, key).values():
        need(tuple(r['stage'] for r in sub)==stages, 'Repeated or absent stage')
        need(len({tuple(d[k] for k in variables) for d in sub})==1, 'Metadata')
        for d in sub:
            need(not d['cut'] or not d['ok'], 'No EOS')
        for name in ('seq_class','norm_class','exact_class'):
            if name in sub[0]:
                known = {}
                for row in sub:
                    label = row[name]
                    need(known.setdefault(label,len(known)+1)==label,'Local equivalence')

def total(rows, columns):
    return dict(n=len(rows), **{k:sum(r[k] for r in rows) for k in columns})

def bits(rows, key):
    return {i:int(all(r['ok'] for r in g)) for i,g in group(rows,key).items()}

def compare(x,y,keys=None):
    need(x.keys()==y.keys(),'Paired IDs')
    ids = list(x if keys is None else keys)
    need(len(ids)>0 and len(set(ids))==len(ids),'Contrast')
    w = sum(x[i]>y[i] for i in ids)
    l = sum(x[i]<y[i] for i in ids)
    same_ok = sum(x[i]==y[i]==1 for i in ids)
    return dict(n=len(ids),won=w,lost=l,both_ok=same_ok,both_wrong=len(ids)-w-l-same_ok,
                net=w-l,pp=round(100*(w-l)/len(ids),8))

def paired_sign(t):
    m = t['won']+t['lost']
    extreme = sum(math.comb(m,i) for i in range(min(t['won'],t['lost'])+1))
    return min(1.,2*extreme/(1<<m))

def sign_blocks(seq):
    # All sign flips. Zero differences still contribute two configurations.
    seq = list(seq)
    dist = Counter({0:1})
    for d in seq:
        new = Counter()
        for v,c in dist.items():
            new[v+d]+=c
            new[v-d]+=c
        dist = new
    n = 1<<len(seq)
    extreme = sum(v for s,v in dist.items() if abs(s)>=abs(sum(seq)))
    need(sum(dist.values())==n,'Sign distribution')
    return dict(blocks=len(seq),nonzero=sum(d!=0 for d in seq),
                permutations=n,extreme=extreme,p=extreme/n)

def contrast_map(x,y,segments):
    return {str(k):compare(x,y,ids) for k,ids in segments.items()}

def l22_boot(x,y):
    # Alternating read/sum blocks, 32 draws per stratum, 1-based archive labels.
    delta = [x[b]-y[b] for b in range(1,65)]
    rng = random.Random(222912)
    samples = sorted(sum(delta[2*rng.getrandbits(5)+j%2] for j in range(64)) for _ in range(16384))
    return [100*samples[i]/64 for i in (409,15974)]

def l22(blob):
    fields = {k:(0,2) for k in ('right','undue','wrong','void_known')}
    fields.update(block=(1,64),style=(1,12),tokens=(1,12),ties=(0,12))
    rows = table(blob,LSCHEMA,2912,dict(stage=LST,lang=('it','en'),
        split=('core','twins','easy','echo'),task=('read','sum','easy','copy')),fields)
    key = lambda t:(t['split'],t['block'],t['lang'],t['variant'])
    check_panel(rows,LST,key,('task','style'))
    cols = LSCHEMA.split()[7:]
    groups = {}; singles = {}; stages = {}
    for stage,frame in group(rows,'stage').items():
        groups[stage]={}; singles[stage]={}; stages[stage]={}
        for sp in ('core','twins','easy','echo'):
            v = [d for d in frame if d['split']==sp]
            blocks = group(v,'block')
            need(set(blocks)==set(range(1,65 if sp=='core' else 17)),'L22 blocks')
            for n,subset in blocks.items():
                target = set(itertools.product(('it','en'),range(1 if sp=='echo' else 2)))
                need({(d['lang'],d['variant']) for d in subset}==target and len(subset)==len(target),'Quartet')
                need(len({(d['task'],d['style']) for d in subset})==1,'Task')
            for d in v:
                need(d['ties']<=d['tokens'] and (not d['cut'] or d['tokens']==12),'L22 budget')
                if sp=='core':
                    need(d['style']==1+(d['block']-1)//8 and d['task']==('read' if d['block']%2 else 'sum'),'Strata')
                if sp=='echo':
                    need(d['task']=='copy' and not any(d[k] for k in cols[5:]),'Copy')
                    continue
                missing = 1 if sp=='twins' else d['variant']
                need(d['right']+d['wrong']+d['undue']+d['void_known']==2-missing,'Known')
                need(d['abstain']+d['invented']+d['void_missing']==missing,'Unknown')
                need(d['void_known']+d['void_missing']==2*d['bad_format'],'Format')
                need(d['ok']==int(d['right']+d['abstain']==2),'Exact')
            perfect = bits(v,'block')
            groups[stage][sp]=perfect
            singles[stage][sp]={key(d):d['ok'] for d in v}
            stats = total(v,cols)
            stats.update(blocks=len(perfect),perfect=sum(perfect.values()))
            if sp!='echo':
                stats.update(known=sum(stats[z] for z in ('right','wrong','undue','void_known')),
                             missing=sum(stats[z] for z in ('abstain','invented','void_missing')))
            tab = {}
            for axis in ('lang','task','style','variant'):
                by = {}
                for k,sub in group(v,axis).items():
                    record=total(sub,('ok','cut','bad_format','undue','invented'))
                    if axis in ('task','style'):
                        p=bits(sub,'block')
                        record.update(blocks=len(p),perfect=sum(p.values()))
                    by[str(k)]=record
                tab[axis]=by
            stages[stage][sp]=dict(total=stats,**tab)
    comparisons = {}
    for a,b in LCMP:
        current = {}
        for sp,x in groups[a].items():
            m = compare(x,groups[b][sp])
            m['p_two_sided'] = paired_sign(m)
            current[sp]=dict(blocks=m,items=compare(singles[a][sp],singles[b][sp]))
        comparisons[a+'_vs_'+b]=current
    x,y = groups['rlvr']['core'],groups['control']['core']
    test = comparisons['rlvr_vs_control']['core']['blocks']
    test['bootstrap95_pp']=l22_boot(x,y)
    task = contrast_map(x,y,{'read':range(1,65,2),'sum':range(2,65,2)})
    omit = contrast_map(x,y,{j:[k for k in x if (k-1)//8+1!=j] for j in range(1,9)})
    for result in list(task.values())+list(omit.values()):
        result['p_two_sided']=paired_sign(result)
    a,b=stages['rlvr'],stages['control']
    checks = dict(
        gain_six=test['net']>=6,
        sign=test['p_two_sided']<=.05,
        lower_bound=test['bootstrap95_pp'][0]>0,
        languages=all(a['core']['lang'][l]['ok']>=b['core']['lang'][l]['ok'] for l in ('it','en')),
        no_more_errors=all(a['core']['total'][z]<=b['core']['total'][z] for z in ('undue','invented','bad_format')),
        controls=all(a[s]['total']['perfect']>=b[s]['total']['perfect'] for s in ('twins','easy','echo')),
        beats_start=sum(x.values())>sum(groups['k1']['core'].values()),
        beats_extractor=sum(x.values())>32,
        addition_gain=task['sum']['net']>0,
        reading_preserved=task['read']['net']>=0)
    return dict(stages=stages,comparisons=comparisons,primary_by_task=task,
                omit_one_style=omit,checks=checks,passed=all(checks.values()))


def r30_boot(groups):
    # Ordered samples with replacement. Family sizes differ.
    values = []
    for sample in itertools.product(groups,repeat=6):
        diff,size = zip(*sample)
        values.append(100*sum(diff)/sum(size))
    values.sort()
    need(len(values)==46656,'Bootstrap size')
    lo,hi = [math.ceil(len(values)*p/1000)-1 for p in (25,975)]
    return dict(draws=len(values),pp95=[values[lo],values[hi]],nonpositive=sum(x<=0 for x in values),
                zero=values.count(0))

def r30(blob):
    labels = dict(family=('read','words','count','relation','math','absence'),
                  lang=('it','en'),level=('near','shift'),
                  kind=('visible','missing','derived'),stage=RST)
    rows = table(blob,RSCHEMA,1280,labels,dict(item=(1,160),tokens=(1,48),seq_class=(1,8)))
    check_panel(rows,RST,'item',('family','lang','level','kind'))
    cell = lambda d:'/'.join(d[k] for k in ('family','lang','level'))
    for t in rows:
        need((not t['cut'] or t['tokens']==48) and (not t['match_cut'] or t['cut']),'R30 budget')
        need((t['kind']=='derived')==(t['family'] in ('count','math')),'R30 type')
        need(t['kind']!='missing' or t['family']=='absence','R30 missing')
        need(t['ok']+t['invented']<=1 and not (t['ok'] and t['undue']),'R30 error')
        need(not t['invented'] or (t['missed'] and not t['cut']),'R30 invention')
        if t['kind']=='missing':
            need(t['ok']==t['abstain'] and t['missed']+t['abstain']==1 and not t['undue'],'R30 abstention')
        else:
            need(not any(t[k] for k in ('abstain','missed','invented')), 'R30 known')
    cols = RSCHEMA.split()[6:-1]
    stages = {}; counts = {}; flags = {}
    for st,part in group(rows,'stage').items():
        by_id = {z['item']:z for z in part}
        need(set(by_id)==set(range(1,161)) and len(part)==160,'R30 cases')
        flags[st] = by_id
        counts[st] = {k:r['ok'] for k,r in by_id.items()}
        stage = {'total':total(part,cols)}
        for name,f in (('family','family'),('lang','lang'),('level','level'),('kind','kind'),('cells',cell)):
            stage[name] = {k:total(v,cols) for k,v in group(part,f).items()}
        need(sorted(t['n'] for t in stage['cells'].values())==[6]*16+[8]*8,'R30 cells')
        need([stage['kind'][k]['n'] for k in ('visible','missing','derived')]==[96,16,48],'R30 exposure')
        stages[st]=stage
    comparisons={}
    def status(t):
        if t['ok']:return 'correct'
        if t['cut']:return 'cut'
        if t['bad_format']:return 'format'
        return 'content'
    for a,b in RCMP:
        x,y = counts[a],counts[b]
        current = {'items':compare(x,y)}
        u,v = flags[a],flags[b]
        for name,f in (('family','family'),('lang','lang'),('level','level'),('kind','kind'),('cells',cell)):
            sub = {label:[r['item'] for r in rr] for label,rr in group(u.values(),f).items()}
            current[name] = contrast_map(x,y,sub)
        for name in ('family','cells'):
            current['flip_'+name]=sign_blocks(d['net'] for d in current[name].values())
        current['bootstrap']=r30_boot([(d['net'],d['n']) for d in current['family'].values()])
        current['same_sequence']=sum(u[k]['seq_class']==v[k]['seq_class'] for k in x)
        current['transitions_ref_to_candidate']=dict(Counter(status(v[k])+'_'+status(u[k]) for k in x))
        current['format_partition']={}
        for i,j in itertools.product((0,1),repeat=2):
            subset=[k for k in x if (u[k]['bad_format'],v[k]['bad_format'])==(i,j)]
            current['format_partition'][str(i)+str(j)]=compare(x,y,subset) if subset else {'n':0}
        comparisons[a+'_vs_'+b]=current
    criteria={}
    for b in ('control','base'):
        cmp = comparisons['rlhf_vs_'+b]
        criteria[b] = dict(net_positive=cmp['items']['net']>0,lower_positive=cmp['bootstrap']['pp95'][0]>0,
            it_floor=cmp['lang']['it']['net']>=-2,en_floor=cmp['lang']['en']['net']>=-2,
            no_extra_inventions=stages['rlhf']['total']['invented']<=stages[b]['total']['invented'],
            transfer=cmp['level']['shift']['net']>=0)
    primary=all(all(k.values()) for k in criteria.values())
    step=comparisons['rlhf_vs_rlvr']['items']['net']>0
    return dict(stages=stages,comparisons=comparisons,checks=criteria,numeric_primary=primary,
                rlhf_step_positive=step,conservative_numeric_pass=primary and step,
                technical_eligibility_recomputed=False)

def noaa(blob,controls):
    labels=dict(stage=RST,lang=('it','en'),op=('sum','gap'),change=('hide','swap'),arm=('original','variant'))
    rows=table(blob,NSCHEMA,768,labels,
               dict(block=(1,48),site=(1,6),field=(1,4),norm_class=(1,8),exact_class=(1,8),alternative=(0,2)))
    rules=table(controls,CSCHEMA,96,dict(arm=labels['arm']),dict(block=(1,48)))
    key=lambda t:(t['block'],t['arm'])
    check_panel(rows,RST,key,('site','field','lang','op','change'))
    cases=set(itertools.product(range(1,49),labels['arm']))
    need(set(map(key,rows))==set(map(key,rules))==cases,'External IDs')
    for r in rows:
        missing=int(r['change']=='hide' and r['arm']=='variant')
        r['missing']=missing
        r['numeric']=1-missing
        r['abstain']=missing*r['ok']
        r['calculated']=r['numeric']*r['ok']
        r['pair_changed']=1-r['pair_same']
        need((r['field']<=2)==(r['op']=='sum'),'Feature')
        need(not r['match_cut'] or r['cut'],'EOS')
        need(not r['undue'] or (not missing and not r['ok']),'Undue')
        need(not r['invented'] or (missing and r['missing_digit'] and not r['ok']),'Invention')
        need(not r['missing_digit'] or missing,'Missing')
        need(not r['wrong_number'] or (not missing and not r['ok']),'Number')
        need(r['copied']+r['other']<=r['wrong_number'],'Error type')
    cols=NSCHEMA.split()[8:-3]+['missing','numeric','abstain','calculated']
    def summary(part):
        units=group(part,'block')
        t=total(part,cols)
        groups=bits(part,'block')
        for pair in units.values():
            need(len(pair)==2 and len({d['arm'] for d in pair})==2,'Pair')
            need(len({tuple(d[k] for k in ('site','field','op','lang','change','pair_same')) for d in pair})==1,'Metadata')
        t['pairs']=len(groups)
        t['perfect']=sum(groups.values())
        t['one_correct']=t['ok']-2*t['perfect']
        t['both_wrong']=t['pairs']-t['perfect']-t['one_correct']
        t['pair_same']=sum(pair[0]['pair_same'] for pair in units.values())
        t['original_only']=sum(r['ok'] for r in part if r['arm']=='original')-t['perfect']
        t['variant_only']=t['one_correct']-t['original_only']
        return t
    policy={}
    for name in RULES:
        blocks=group(rules,'block')
        policy[name]=dict(ok=sum(t[name] for t in rules),
                          perfect=sum(all(t[name] for t in sub) for sub in blocks.values()))
    limits={k:max(v[k] for v in policy.values()) for k in ('ok','perfect')}
    stages={};paired={};single={};meta={}
    for s,part in group(rows,'stage').items():
        meta[s]={key(t):t for t in part}
        paired[s]=bits(part,'block')
        single[s]={key(t):t['ok'] for t in part}
        t=summary(part)
        need((t['n'],t['pairs'],t['numeric'],t['missing'])==(96,48,72,24),'External design')
        st=dict(total=t,beats_both=all(t[k]>v for k,v in limits.items()))
        for f in ('lang','change','site','field','op'):
            st[f]={str(k):summary(g) for k,g in group(part,f).items()}
        cross=lambda t:'/'.join(t[k] for k in ('lang','change','arm'))
        st['lang_change_arm']={key0:total(g,cols) for key0,g in group(part,cross).items()}
        need(len(st['lang_change_arm'])==8 and {t['n'] for t in st['lang_change_arm'].values()}=={12},'External strata')
        need(len(st['site'])==6 and {t['pairs'] for t in st['site'].values()}=={8},'Sites')
        stages[s]=st
    comparisons={}
    for a,b in RCMP:
        x,y=paired[a],paired[b]
        current=dict(pairs=compare(x,y),items=compare(single[a],single[b]))
        u,v=meta[a],meta[b]
        for name in ('norm_class','exact_class'):
            current['same_'+name]=sum(u[i][name]==v[i][name] for i in u)
        for f in ('lang','change','site','field','op'):
            split={k:sorted({q['block'] for q in t}) for k,t in group(u.values(),f).items()}
            current[f]=contrast_map(x,y,split)
            if f=='site':
                current['omit_one_site']=contrast_map(x,y,{k:sorted(set(x)-set(z)) for k,z in split.items()})
        current['flip_sites']=sign_blocks(t['net'] for t in current['site'].values())
        current['flip_pairs']=sign_blocks(x[k]-y[k] for k in x)
        comparisons[a+'_vs_'+b]=current
    return dict(stages=stages,comparisons=comparisons,controls=policy,limits=limits)

def calculate(files):
    return {'L22':l22(files['data/l22.csv']), 'R30':r30(files['data/r30.csv']),
            'NOAA':noaa(files['data/noaa.csv'],files['data/controls.csv'])}

def encode(result):
    return (json.dumps(result,sort_keys=True,allow_nan=False,indent=2)+'\n').encode('ascii')

def show(result):
    print('HumanityAI H2-8B-01 | OK | 4,960')
    print('L22            /256   /64    IT/128 EN/128    cut   invented/128')
    for name in LST:
        record=result['L22']['stages'][name]['core']
        t=record['total']
        print(f"{name:12} {t['ok']:6} {t['perfect']:5} {record['lang']['it']['ok']:9} {record['lang']['en']['ok']:6} {t['cut']:6} {t['invented']:12}")
    print('R30            /160   cut   bad_format   IT/80 EN/80  invented/16')
    for name in RST:
        record=result['R30']['stages'][name]
        t=record['total']
        print(f"{name:12} {t['ok']:6} {t['cut']:5} {t['bad_format']:12} {record['lang']['it']['ok']:7} {record['lang']['en']['ok']:5} {t['invented']:10}")
    print('NOAA            /96   /48   hide/24  swap/24   math/72  undue/72')
    for name in RST:
        record=result['NOAA']['stages'][name]
        t=record['total']
        print(f"{name:12} {t['ok']:6} {t['perfect']:5} {record['change']['hide']['perfect']:9} {record['change']['swap']['perfect']:8} {t['calculated']:9} {t['undue']:8}")
    print('Candidate - control     won   lost      pp       95% bootstrap (pp)')
    l=result['L22']['comparisons']['rlvr_vs_control']['core']['blocks']
    r=result['R30']['comparisons']['rlhf_vs_control']
    n=result['NOAA']['comparisons']['rlhf_vs_control']
    for label,t,interval in [('L22  RLVR',l,l['bootstrap95_pp']),('R30  RLHF',r['items'],r['bootstrap']['pp95']),('NOAA RLHF',n['pairs'],None)]:
        bounds='   '.join(f'{i:+.4f}' for i in interval) if interval else '   --'
        print(f"{label:21} {t['won']:5} {t['lost']:6} {t['pp']:+8.4f}    {bounds}")
    print('L22 p =',l['p_two_sided'],'| R30 p (6) =',r['flip_family']['p'],'| NOAA p (48) =',n['flip_pairs']['p'])
    print('L22 pass:',result['L22']['passed'],'| R30 numeric pass:',result['R30']['conservative_numeric_pass'],
          '| NOAA above both limits:',result['NOAA']['stages']['rlhf']['beats_both'])
    print('Verified counts only. Solo conteggi verificati.  --json')

def main():
    need(sys.argv[1:] in ([],['--json']),'python3 -IBS verify.py [--json]')
    files=checked_package()
    result=calculate(files)
    body=encode(result)
    need(body==files['results.json'],'Recalculation mismatch')
    if sys.argv[1:]:
        sys.stdout.buffer.write(body)
    else:
        show(result)
if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,KeyError,csv.Error) as err:
        sys.exit('ERROR / ERRORE: '+str(err))

