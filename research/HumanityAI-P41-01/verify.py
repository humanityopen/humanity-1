#!/usr/bin/env python3
# Copyright 2026 HumanityAI
# SPDX-License-Identifier: Apache-2.0
"""HumanityAI-P41-01 · recompute published aggregates, never run inference."""
from collections import Counter
import csv
from fractions import Fraction
import hashlib
import io
import json
from math import comb
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
MODELS = ('origin', 'sft', 'dpo', 'rlvr', 'sft2', 'control')
SY = MODELS + ('strict2', 'strip')
P44 = MODELS + ('sort', 'first', 'last', 'extremes', 'nearest', 'rate',
                'mentions', 'grammar', 'copy', 'recompute')
METHODS = {'TR': MODELS + ('sort', 'first', 'copy', 'recompute', 'ignore'),
           'SY0': SY, 'SY1': SY, 'A': P44, 'B': P44}
N = {'TR': 40, 'SY0': 256, 'SY1': 256, 'A': 864, 'B': 1152}
NCARDS = {'A': 36, 'B': 24}
WIDTH = {'A': 3, 'B': 6}
SCHEMA = {
    'patterns': 'bank method n000 n001 n010 n011 n100 n101 n110 n111 ed_it ed_en no_eos',
    'quality': 'method e_unparsed e_no_eos no_rate added unknown fresh_p41 fresh_p41_ed fresh_all fresh_all_ed',
    'paired': 'bank left right neither right_only left_only both',
    'cards': 'bank left right net_ed cards',
    'delegation': 'bank method parsed marker operands outside executable unchanged ed_complete_cards d0 d1 d2 d3 d4 d5 d6',
    'sy_changes': 'method position neither plain_only tagged_only both minus2 minus1 zero plus1 plus2',
    'sy_complete': 'method neither plain_only tagged_only both',
    'leaveout': 'net_ed sources',
    'costs': 'stage scheduled applied changed work_us_1 work_us_2',
    'rewards': 'mixed_per_batch batches r0 r1 r2 r3 r4',
}
CORE = {'verify.py', 'test_verify.py', 'README.md', 'README.en.md', 'NOTICE.md',
        'LICENSES/CC-BY-4.0.txt', 'LICENSES/Apache-2.0.txt', 'results.json'}
FILES = CORE | {f'data/{name}.csv' for name in SCHEMA}

def require(condition, reason):
    if not condition:
        raise ValueError(reason)

def read(name):
    p = ROOT / name
    require(p.resolve() == p and p.is_file() and p.stat().st_size <= 500000, 'file')
    return p.read_bytes()

def check_manifest(content, get):
    names = set()
    for line in content.decode('ascii').splitlines():
        h, name = line.split('  ', 1)
        require(name in FILES and name not in names, 'manifest entry')
        require(hashlib.sha256(get(name)).hexdigest() == h, 'digest')
        names.add(name)
    require(names == FILES, 'manifest coverage')

def parse(name, raw):
    data = csv.reader(io.StringIO(raw.decode('ascii'), newline=''), strict=True)
    columns = SCHEMA[name].split()
    require(next(data, None) == columns, 'CSV header')
    rows = []
    for row in data:
        require(len(row) == len(columns), 'CSV row width')
        out = []
        for field, cell in zip(columns, row):
            if field in ('bank', 'method', 'stage', 'position', 'left', 'right'):
                require(re.fullmatch('[a-zA-Z0-9]{1,14}', cell), 'category')
                out.append(cell)
            else:
                require(re.fullmatch('0|-?[1-9][0-9]{0,8}', cell)
                        and (field == 'net_ed' or not cell.startswith('-')), 'integer count')
                out.append(int(cell))
        rows.append(tuple(out))
    require(rows, 'empty table')
    return rows

def tables():
    return {name: parse(name, read(f'data/{name}.csv')) for name in SCHEMA}

def keyed(rows, width, wanted=None):
    out = {}
    for row in rows:
        key = row[0] if width == 1 else row[:width]
        require(key not in out, 'duplicate cell')
        out[key] = row[width:]
    if wanted is not None:
        require(set(out) == set(wanted), 'table coverage')
    return out

def sign(wins, losses):
    """Two-sided exact sign test on discordant units, no normal approximation."""
    n = wins + losses
    if n == 0:
        return None
    tail = sum(comb(n, k) for k in range(min(wins, losses) + 1))
    return min(Fraction(1), Fraction(2 * tail, 2 ** n))

def fmt(q):
    return None if q is None else str(q)

def summarize(rows):
    expected = {(bank, method) for bank, names in METHODS.items() for method in names}
    values = keyed(rows, 2, expected)
    out = {bank: {} for bank in N}
    for (bank, method), vals in values.items():
        bins = vals[:8]  # The most significant bit is E, the middle bit C and the last bit D.
        it, en, no_end = vals[8:]
        require(sum(bins) == N[bank], 'pattern denominator')
        counts = {name: sum(n for k, n in enumerate(bins) if k & mask == mask)
                  for name, mask in [('E', 4), ('C', 2), ('D', 1), ('ED', 5), ('ECD', 7)]}
        require(it + en == counts['ED'] and max(it, en) <= N[bank] // 2, 'language margins')
        require(no_end <= 3*N[bank] - sum(counts[k] for k in 'ECD'), 'end marker')
        out[bank][method] = dict(counts, ed_it=it, ed_en=en, no_eos=no_end)
    return out

def pairs_to_check(bank):
    core = {('rlvr', 'control'), ('sft', 'origin'), ('dpo', 'sft2')}
    if bank in ('SY0', 'SY1'):
        return core | {('control', 'sft')}
    core |= {('rlvr', 'dpo'), ('control', 'sft2')}
    if bank == 'TR':
        return core | {('dpo', 'sft'), ('control', 'sft'), ('sort', 'rlvr')}
    return core | {(m, 'sort') for m in MODELS}

def match(cells, left, right, n):
    zero, loss, win, both = cells
    require(sum(cells) == n and win + both == left and loss + both == right, 'paired margins')
    return {'wins': win, 'losses': loss, 'net': win - loss, 'both': both, 'neither': zero}

def partition(hist, count, size, record):
    """Cross-check net wins, including cancellations within the same cluster."""
    require(sum(hist.values()) == count and all(-size <= k <= size for k in hist), 'group size')
    w = sum(n for k, n in hist.items() if k > 0)
    l = sum(n for k, n in hist.items() if k < 0)
    pos = sum(k*n for k, n in hist.items() if k > 0)
    neg = sum(-k*n for k, n in hist.items() if k < 0)
    swaps = record['wins'] - pos
    require(swaps == record['losses'] - neg and 0 <= swaps <=
            sum(n*((size - abs(k))//2) for k, n in hist.items()), 'group contingency')
    return {'improved': w, 'worse': l, 'tied': count-w-l}

def comparisons(tab, scores):
    expected = {(b, l, r) for b in N for l, r in pairs_to_check(b)}
    pairs = keyed(tab['paired'], 3, expected)
    grouped = {k: {} for k in pairs if k[0] in NCARDS}
    for (b, l, r, delta), (freq,) in keyed(tab['cards'], 4).items():
        require((b,l,r) in grouped and freq > 0, 'card comparison')
        grouped[b,l,r][delta] = freq
    out = {b: {} for b in N}
    for (b, l, r), cells in pairs.items():
        x, y = scores[b][l], scores[b][r]
        rec = match(cells, x['ED'], y['ED'], N[b])
        rec['delta_it'] = x['ed_it'] - y['ed_it']
        rec['delta_en'] = x['ed_en'] - y['ed_en']
        require(sum(max(0, rec[k]) for k in ('delta_it','delta_en')) <= rec['wins']
                and sum(max(0, -rec[k]) for k in ('delta_it','delta_en')) <= rec['losses'],
                'language differences')
        if b in NCARDS:
            u = partition(grouped[b,l,r], NCARDS[b], N[b]//NCARDS[b], rec)
            rec['cards'] = dict(u, sign_p=fmt(sign(u['improved'], u['worse'])))
        elif b == 'TR':
            rec['document_sign_p'] = fmt(sign(rec['wins'], rec['losses']))
        out[b][l+'-'+r] = rec
    return out

def decisions(tab, scores, paired):
    q = keyed(tab['quality'], 1, MODELS)
    audit = {}
    subset_sizes = set()
    for m, (bad, short, absent, added, unknown, fresh, a, fresh_all, b) in q.items():
        t = scores['TR'][m]
        require(short <= min(t['no_eos'], bad) and bad <= 40 - t['E'], 'E validity')
        require(absent == 24 and added + unknown <= absent and unknown <= bad
                and bad - unknown <= 40-absent and added+bad <= 40-t['E'], 'missing percentage')
        require(fresh == 19 and fresh_all == 14 and b <= fresh_all
                and 0 <= a-b <= fresh-fresh_all and 0 <= t['ED']-a <= 40-fresh,
                'nested overlap subsets')
        subset_sizes.add((fresh, fresh_all))
        audit[m] = {'observed_additions': added, 'upper_bound': added+unknown,
                    'unparsed_E': bad, 'unfinished_E': short, 'fresh_p41_ed': a, 'fresh_all_ed': b}
    require(len(subset_sizes) == 1, 'coverage across models')
    n_p41, n_all = subset_sizes.pop()
    hist = {k:n for k,(n,) in keyed(tab['leaveout'], 1).items()}
    test = paired['TR']['rlvr-control']
    require(sum(hist.values()) == 6 and all(n and -test['losses'] <= k <= test['wins']
            for k, n in hist.items()) and sum(k*n for k,n in hist.items()) == 5*test['net'],
            'leave-one-group-out identity')
    f, ref = audit['rlvr'], audit['control']
    p = sign(test['wins'], test['losses'])
    gate = dict(sample=N['TR'] >= 32 and N['TR']//2 >= 8,
                net_4=test['net'] >= 4, sign_005=p is not None and p <= Fraction(1,20),
                languages=min(test['delta_it'], test['delta_en']) >= 0,
                additions=f['observed_additions'] <= ref['observed_additions'],
                parse=f['unparsed_E'] <= ref['unparsed_E'], end=f['unfinished_E'] <= ref['unfinished_E'])
    s = paired['TR']['sft-origin']
    promising = dict(threshold_70=10*scores['TR']['sft']['ED'] >= 7*N['TR'],
                     gain_10_points=10*s['net'] >= N['TR'], languages=min(s['delta_it'], s['delta_en']) >= 0)
    return dict(rlvr_vs_control=gate, advance_rlvr=all(gate.values()), sft_vs_origin=promising,
                promising_sft=all(promising.values()), diagnostics=audit,
                removal_range=[min(hist), max(hist)], repeated_pairs=40-n_p41,
                repeated_pairs_extended=40-n_all)

def sensitivity(tab, scores):
    changes = keyed(tab['sy_changes'], 2, {(m, pos) for m in SY for pos in ('front', 'back')})
    complete = keyed(tab['sy_complete'], 1, SY)
    out = {}
    for method in SY:
        positions = {}
        paired = [0]*4
        for pos in ('front', 'back'):
            row = changes[method,pos]
            cells = row[:4]
            hist = dict(zip(range(-2,3), row[4:]))
            rec = match(cells, cells[2]+cells[3], cells[1]+cells[3], 128)
            groups = partition(hist, 64, 2, rec)
            positions[pos] = dict(rec, plain=cells[1]+cells[3], tagged=cells[2]+cells[3], scenarios=groups)
            paired = [x+y for x,y in zip(paired, cells)]
        rec = match(paired, scores['SY1'][method]['ED'], scores['SY0'][method]['ED'], 256)
        neither, plain, tagged, full = complete[method]
        require(neither + plain + tagged + full == 128 and 2*full <= rec['both'], 'all 12')
        for bank, n in [('SY0', plain+full), ('SY1', tagged+full)]:
            triple = scores[bank][method]['ECD']
            require(2*n <= triple <= 128+n, 'both languages')
        out[method] = dict(positions, total=rec, all_plain=plain+full,
                           all_tagged=tagged+full, all_twelve=full)
    return out

def delegation(tab, scores):
    rows = keyed(tab['delegation'], 2, {(b,m) for b in NCARDS for m in MODELS})
    out = {b: {} for b in NCARDS}
    for (b, m), v in rows.items():
        parsed, marker, operands, outside, executable, unchanged, complete = v[:7]
        hist = v[7:]
        n, width = N[b], WIDTH[b]
        success, both = scores[b][m]['D'], scores[b][m]['ED']
        require(sum(hist) == n//width and not any(hist[width+1:])
                and sum(k*freq for k,freq in enumerate(hist)) == success, 'D family histogram')
        require(success <= executable <= marker <= parsed <= n and success <= operands
                and outside + operands <= parsed, 'D margins')
        require(unchanged <= sum(hist[:2]), 'one response cannot solve two targets')
        require(complete*8 <= hist[width] and complete*(n//NCARDS[b]) <= both, 'complete cards')
        out[b][m] = dict(marker=marker, executable=executable, correct=success,
                         foreign_operand=outside, unchanged=unchanged, families=sum(hist),
                         all_D=hist[width], all_ED_cards=complete)
    return out

def training(tab):
    q = keyed(tab['rewards'], 1)
    batches = mixed = positive = active = 0
    by_return = Counter()
    for k, (count, *hist) in q.items():
        require(0 <= k <= 16 and count > 0 and sum(hist) == count*16
                and sum(hist[1:-1]) == k*count, 'reward histogram')
        batches += count
        mixed += k*count
        active += count if k else 0
        positive += sum(i*value for i, value in enumerate(hist))
        by_return.update(dict(enumerate(hist)))
    costs = keyed(tab['costs'], 1, MODELS[1:])
    work, lines = {}, {}
    scheduled = dict(sft=576, dpo=96, rlvr=48, sft2=96, control=48)
    require(batches == scheduled['rlvr'], 'reward batches')
    for stage, (slots, applied, changed, a, b) in costs.items():
        require(slots == scheduled[stage] and applied == (active if stage in ('rlvr','control') else slots)
                and 0 < changed <= 31730176 and min(a,b) > 0, 'training accounting')
        work[stage] = Fraction(a+b, 2_000_000)
        lines[stage] = dict(applied=applied, changed=changed, mean_seconds=fmt(work[stage]))
    early = work['sft']
    trial, reference = work['dpo'] + work['rlvr'], work['sft2'] + work['control']
    return dict(stages=lines, applied_per_path=costs['sft'][1]+costs['dpo'][1]+costs['rlvr'][1],
                prompts=16*batches, returns=64*batches, exact_returns=positive, mixed_prompts=mixed,
                prompts_by_exact_count=[by_return[k] for k in range(5)], active_batches=active,
                extra_work_ratio=fmt(trial/reference), total_work_ratio=fmt((early+trial)/(early+reference)))

def compute(tab):
    scores = summarize(tab['patterns'])
    paired = comparisons(tab, scores)
    return dict(study='HumanityAI-P41-01', scope='aggregate arithmetic only',
                denominators=N, scores=scores, paired_ed=paired, tr=decisions(tab, scores, paired),
                sy=sensitivity(tab, scores), delegation=delegation(tab, scores), training=training(tab))

def encode(results):
    return (json.dumps(results, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')

def audit():
    check_manifest(read('SHA256SUMS'), read)
    got = encode(compute(tables()))
    require(got == read('results.json'), 'aggregates differ from results.json')
    return got

def main(args):
    require(args in ([], ['--json']), 'usage: verify.py [--json]')
    raw = audit()
    if args:
        sys.stdout.buffer.write(raw)
    else:
        print('OK · aggregate arithmetic and file digests agree. No model or private examples were used.')

if __name__ == '__main__':
    try:
        main(sys.argv[1:])
    except Exception as error:
        sys.exit('Verification stopped · ' + (str(error) if type(error) is ValueError else 'invalid package'))
