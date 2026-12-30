#!/usr/bin/env python3
# Copyright 2026 HumanityAI
# SPDX-License-Identifier: Apache-2.0
"""HumanityAI-P31-01. Offline recount from binary outcome flags. Python 3.9+."""

import hashlib
import itertools
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
import re
import sys


HERE = Path(__file__).resolve().parent
REFERENCE = '3a0ef112101d63984a6937af9d1c8fbda95046d6603f160aba29371e253c1e06'
METADATA = '6a9b4b18f31329d6601fbeac559081813801aabd972006d2ce454977f6bdee4d'
DETAILS = '059e49e10bf58c48b876161521ddd4d2aa885f9006007f0f9926c4d2ae8477e0'
INDICATORS = 'ff4a451fe501784eb56adcbe28ec2dee20d9e4103e6e57ae416d47ea090f9395'
MODELS = ('rlvr', 'control', 'dpo', 'sft2', 'sft', 'pre', 'init', 'sft_no_pre')
SYN = MODELS + ('etichette', 'primi', 'primi_con_intestazione')
TR = MODELS + ('ruoli', 'primi', 'ricalcola')
PROBE = ('hard', 'easy', 'matched', 'sft', 'primo', 'lettore')
STUDIES = {'p31': (SYN, 1024, 4), 'p31tr': (TR, 32, 1), 'p36': (PROBE, 1024, 8)}
CONTRASTS = ('rlvr_minus_control', 'dpo_minus_sft2', 'rlvr_minus_dpo',
             'sft_minus_pre', 'dpo_minus_sft', 'sft2_minus_sft',
             'control_minus_sft2', 'pre_minus_init', 'sft_minus_sft_no_pre')
FIELDS = ('n', 'd', 'p')
FLAGS = ('ok', 'no_end', 'bad_form', 'invented')
FIELD_FLAGS = tuple(f + '_' + k for f in FIELDS for k in ('missing', 'hit', 'undue', 'other'))
BLOCK = ('method', 'item', 'scenario', 'it', 'new_style', 'other') + FLAGS + FIELD_FLAGS
HEADERS = {'p31': BLOCK + ('rlvr_changed',),
           'p31tr': ('method', 'item', 'it', 'missing', 'inconsistent') + FLAGS,
           'p36': BLOCK + ('large',),
           'scenarios': ('study', 'method', 'scenario', 'perfect')}
TABLES = {'data/' + k + '.csv' for k in HEADERS}
FILES = TABLES | {'LICENSES/Apache-2.0.txt', 'LICENSES/CC-BY-4.0.txt',
                  'NOTICE.md', 'README.en.md', 'README.md', 'verify.py',
                  'metadata.json', 'results.json', 'details.json', 'SHA256SUMS'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
            + '\n').encode('utf-8')


def read(name):
    file = HERE / name
    require(file.resolve() == file and file.is_file() and 0 < file.stat().st_size <= 4_000_000,
            'Invalid file / File non valido: ' + name)
    return file.read_bytes()


def load():
    index = read('SHA256SUMS').decode('ascii').splitlines()
    names = sorted(FILES - {'SHA256SUMS'})
    require(len(index) == len(names), 'Manifest length / Dimensione indice')
    blobs = {}
    for key, line in zip(names, index):
        require(re.fullmatch(r'[0-9a-f]{64}  ' + re.escape(key), line),
                'Unexpected manifest / Indice difforme')
        blobs[key] = read(key)
        require(sha(blobs[key]) == line[:64], 'SHA256 ' + key)
    return blobs


def rows(data, study, total):
    """The release uses a closed, unquoted ASCII subset of CSV."""
    fields = HEADERS[study]
    require(data.endswith(b'\n') and data.count(b'\n') == total + 1 and
            re.fullmatch(rb'[a-z0-9_,\n]+', data), study + ': CSV')
    lines = data.decode('ascii').splitlines()
    require(lines[0] == ','.join(fields), study + ': header')
    for line in lines[1:]:
        values = line.split(',')
        require(len(values) == len(fields), study + ': width')
        out = {}
        for key, val in zip(fields, values):
            if key in ('method', 'study'):
                out[key] = val
            elif key in ('item', 'scenario'):
                require(re.fullmatch('[1-9][0-9]{0,3}', val), study + ': index')
                out[key] = int(val)
            else:
                require(val in ('0', '1'), study + ': non-binary indicator')
                out[key] = int(val)
        yield out


def readable(r):
    return int(not (r['no_end'] or r['bad_form']))


def num(seq, key):
    return sum(r[key] for r in seq)


def validate_item(study, row):
    valid = readable(row)
    require(row['ok'] + row['invented'] <= valid, study + ': outcome inconsistent')
    if study == 'p31tr':
        require(row['missing'] + row['inconsistent'] <= 1 and row['invented'] <= row['missing'],
                'p31tr: presence')
        return
    if study == 'p31':
        require(not row['rlvr_changed'] or row['method'] == 'rlvr', 'p31: change flag')
    require(row['ok'] + row['other'] <= valid, study + ': whole answer')
    missing = 0
    hits = 0
    for f in FIELDS:
        m, hit, undue, other = (row[f + '_' + a] for a in ('missing', 'hit', 'undue', 'other'))
        require(hit + undue + other <= valid * (1 - m), study + ': field partition')
        hits += hit
        missing += m
    require(missing <= 1 and row['invented'] <= missing, study + ': missing field')
    require(row['ok'] == int(valid and hits + missing - row['invented'] == 3),
            study + ': full match vs fields')
    row['missing'] = missing


def validated(files, study):
    methods, size, width = STUDIES[study]
    seq = {key: [] for key in methods}
    idx = rows(files['data/' + study + '.csv'], study, size * len(methods))
    for method in methods:
        for i in range(1, size + 1):
            r = next(idx)
            require((r['method'], r['item']) == (method, i), study + ': order or duplicate')
            validate_item(study, r)
            seq[method].append(r)
    first = seq[methods[0]]
    attrs = ('it', 'missing', 'inconsistent') if study == 'p31tr' else (
        'scenario', 'it', 'new_style', 'n_missing', 'd_missing', 'p_missing')
    if study == 'p36':
        attrs += ('large',)
    for k in methods[1:]:
        require(all(all(l[a] == r[a] for a in attrs) for l, r in zip(first, seq[k])),
                study + ': methods not paired')
    if study == 'p31tr':
        return seq
    blocks = defaultdict(list)
    for r in first:
        blocks[r['scenario']].append(r)
    require(set(blocks) == set(range(1, size // width + 1)), study + ': scenario coverage')
    for block in blocks.values():
        require(len(block) == width and num(block, 'it') * 2 == width and
                num(block, 'new_style') in (0, width), study + ': design')
        if study == 'p36':
            require(num(block, 'large') in (0, width), study + ': scale')
    if study == 'p31':
        for a, b in zip(seq['rlvr'], seq['dpo']):
            require(not (a['ok'] and b['ok'] and a['rlvr_changed']), 'p31: incompatible change')
            if not a['rlvr_changed']:
                require(all(a[k] == b[k] for k in FLAGS + FIELD_FLAGS + ('other',)),
                        'p31: divergent outcomes on an unchanged answer')
    return seq


def scenarios(seq, width):
    by_scene = defaultdict(list)
    for r in seq:
        by_scene[r['scenario']].append(r)
    require(all(len(part) == width for part in by_scene.values()), 'scenario width')
    return {s: num(part, 'ok') for s, part in sorted(by_scene.items())}


def scenario_table(studies):
    lines = [','.join(HEADERS['scenarios'])]
    for study in ('p31', 'p36'):
        methods, _, width = STUDIES[study]
        for k in methods:
            for i, count in scenarios(studies[study][k], width).items():
                lines.append(','.join((study, k, str(i), str(int(count == width)))))
    return ('\n'.join(lines) + '\n').encode('ascii')


def field_table(seq):
    # Hidden fields can only be scored as preserved, invented, or unscorable.
    out = {}
    for f in FIELDS:
        hidden = [r for r in seq if r[f + '_missing']]
        seen = [r for r in seq if not r[f + '_missing']]
        right = num(seen, f + '_hit')
        undue = num(seen, f + '_undue')
        wrong = sum(map(readable, seen)) - right - undue
        preserved = sum(map(readable, hidden)) - num(hidden, 'invented')
        out[f] = dict(visible=len(seen), correct=right, undue=undue, wrong=wrong,
                      wrong_other=num(seen, f + '_other'),
                      unscorable=len(seen) - sum(map(readable, seen)), missing=len(hidden),
                      preserved=preserved, invented=num(hidden, 'invented'),
                      missing_unscorable=len(hidden) - sum(map(readable, hidden)))
    out['all'] = {k: sum(row[k] for row in out.values()) for k in out['n']}
    return out


def summarize(seq, study):
    hidden = [r for r in seq if r['missing']]
    readable_missing = sum(map(readable, hidden))
    total = num(seq, 'ok')
    it = sum(r['ok'] for r in seq if r['it'])
    extra = dict(exact=total, it=it, en=total - it, no_eos=num(seq, 'no_end'),
                 wrong_format=num(seq, 'bad_form'), readable=sum(map(readable, seq)),
                 missing_cases=len(hidden), readable_missing=readable_missing,
                 invented=num(hidden, 'invented'), preserved=readable_missing - num(hidden, 'invented'),
                 unscorable_missing=len(hidden) - readable_missing)
    if study == 'p31tr':
        hidden_ok = num(hidden, 'ok')
        public = {key: extra[key] for key in ('exact', 'it', 'en', 'no_eos', 'wrong_format')}
        public.update(complete=total - hidden_ok, incomplete=hidden_ok, observed_inventions=extra['invented'])
        return public, extra
    width = STUDIES[study][2]
    totals = scenarios(seq, width)
    perfect = {s for s, n in totals.items() if n == width}
    new = {r['scenario'] for r in seq if r['new_style']}
    counts = Counter(totals.values())
    fields = field_table(seq)
    extra.update(copied_other_group=num(seq, 'other'), groups=len(perfect),
                 groups_new_style=len(perfect & new), groups_known_style=len(perfect - new))
    if study == 'p31':
        public = {k: v for k, v in extra.items() if k not in ('preserved', 'unscorable_missing', 'readable')}
    else:
        d = fields['d']
        public = dict(exact=total, perfect_groups=len(perfect), visible_totals_exact=d['correct'],
                      visible_totals_unscorable=d['unscorable'], no_end=extra['no_eos'])
        extra['by_digits'] = {str(2 + 2 * a): field_table([r for r in seq if r['large'] == a])['d']
                              for a in (0, 1)}
    extra.update(fields=fields, hits_per_scenario={str(i): counts[i] for i in range(width + 1)},
                 bad_form_with_end=sum(r['bad_form'] and not r['no_end'] for r in seq))
    return public, extra


def sign_counts(won, lost):
    m = won + lost
    denominator = 1 << m
    numerator = min(denominator, 2 * sum(math.comb(m, i) for i in range(min(won, lost) + 1)))
    return numerator, denominator


def compare_flags(a, b, groups=False):
    require(len(a) == len(b), 'unpaired observations')
    freq = Counter(zip(a, b))
    won, lost = freq[1, 0], freq[0, 1]
    result = dict(total=len(a), won=won, lost=lost, net=won - lost,
                  both=freq[1, 1], neither=freq[0, 0])
    if groups:
        n, d = sign_counts(won, lost)
        result['paired_two_sided_sign_p'] = n / d
    return result


def compare(rows_by_stage, stats, study):
    methods, _, width = STUDIES[study]
    exact = {k: [r['ok'] for r in seq] for k, seq in rows_by_stage.items()}
    blocks = {k: [int(c == width) for c in scenarios(seq, width).values()]
              for k, seq in rows_by_stage.items()} if width > 1 else {}
    contrasts = {}
    for a, b in itertools.combinations(methods, 2):
        contrast = dict(items=compare_flags(exact[a], exact[b]))
        for metric in ('it', 'en', 'invented'):
            contrast[metric + '_net'] = stats[a][metric] - stats[b][metric]
        if blocks:
            contrast['groups'] = compare_flags(blocks[a], blocks[b], groups=True)
        contrasts[a + '_minus_' + b] = contrast
    return contrasts


def cleared(pair, minimum):
    g = pair['groups']
    n, d = sign_counts(g['won'], g['lost'])
    return (g['net'] >= minimum and 20 * n <= d and min(pair['it_net'], pair['en_net']) >= 0
            and pair['invented_net'] <= 0)


def published_pairs(all_pairs, names):
    out = {}
    for name in CONTRASTS:
        v = all_pairs[name]
        g = v['groups']
        out[name] = dict(groups_won=g['won'], groups_lost=g['lost'], groups_net=g['net'],
                         total_groups=g['total'], paired_two_sided_sign_p=g['paired_two_sided_sign_p'],
                         answers_net=v['items']['net'], it_net=v['it_net'], en_net=v['en_net'],
                         invented_net=v['invented_net'])
        if name in names:
            out[name]['meets_internal_threshold'] = cleared(v, 8)
    return out


def recount(files):
    """No expected results or scenario flags are needed to calculate the outcomes."""
    metadata = files['metadata.json']
    require(sha(metadata) == METADATA, 'Metadata differ / Metadati diversi')
    site = json.loads(metadata)
    studies = {s: validated(files, s) for s in STUDIES}
    details = {}
    for study, seqs in studies.items():
        methods, _, width = STUDIES[study]
        first = seqs[methods[0]]
        summary, extra = {}, {}
        for key, seq in seqs.items():
            summary[key], extra[key] = summarize(seq, study)
        pairs = compare(seqs, extra, study)
        info = dict(methods=extra, comparisons=pairs)
        if study == 'p31':
            s = site['synthetic']
            s.update(questions=len(first), groups=len(first) // width, models={k: summary[k] for k in MODELS},
                     rules={k: summary[k] for k in methods if k not in MODELS},
                     comparison=published_pairs(pairs, (s['principal'], s['secondary_ablation'])))
            info['rlvr_changed_from_dpo'] = num(seqs['rlvr'], 'rlvr_changed')
        elif study == 'p31tr':
            site['excerpts'].update(questions=len(first), complete=len(first) - num(first, 'missing'),
                                    incomplete=num(first, 'missing'), inconsistent_complete=num(first, 'inconsistent'),
                                    italian=num(first, 'it'), english=len(first) - num(first, 'it'),
                                    models={k: summary[k] for k in MODELS},
                                    rules={k: summary[k] for k in methods if k not in MODELS})
            info['incomplete_by_language'] = {'it': sum(r['it'] and r['missing'] for r in first),
                                              'en': sum(not r['it'] and r['missing'] for r in first)}
        else:
            missing = num(first, 'd_missing')
            site['challenge_P36'].update(items=len(first), groups=len(first) // width,
                                         visible_totals=len(first) - missing, missing_totals=missing,
                                         results=summary)
            repeat = cleared(pairs['hard_minus_easy'], 4)
            prefer = repeat and cleared(pairs['hard_minus_matched'], 4) and pairs['hard_minus_sft']['groups']['net'] > 0
            info['decision'] = dict(replicate=repeat, prefer_hard=prefer)
        details[study] = info
    return site, details, scenario_table(studies)


def verify(files):
    site, details, summary = recount(files)
    require(summary == files['data/scenarios.csv'], 'Scenarios mismatch / Scenari discordanti')
    public, extended = encode(site), encode(details)
    require(public == files['results.json'] and sha(public) == REFERENCE,
            'Public recount mismatch / Ricalcolo pubblico difforme')
    require(extended == files['details.json'] and sha(extended) == DETAILS,
            'Extra counts mismatch / Dettagli discordanti')
    # Bind the original row-level flags too, including permutations with identical counts.
    require(sha(b''.join(files[k] for k in sorted(TABLES))) == INDICATORS,
            'Indicator set mismatch / Indicatori diversi')
    return public, extended


def main(args):
    require(args in ([], ['--json'], ['--details']), 'python3 -IBS verify.py [--json | --details]')
    public, extended = verify(load())
    if args:
        sys.stdout.buffer.write(public if args == ['--json'] else extended)
        return
    doc, stats = json.loads(public), json.loads(extended)
    print(doc['id'], 'OK', sha(public))
    for dim, name, key in [('p31', 'RLVR - control', 'rlvr_minus_control'),
                           ('p31', 'SFT - SFT without pretraining', 'sft_minus_sft_no_pre'),
                           ('p36', 'hard - easy', 'hard_minus_easy')]:
        v = stats[dim]['comparisons'][key]
        g, i = v['groups'], v['items']
        print(dim, name, '| perfect groups won/lost:', g['won'], g['lost'],
              '| p:', g['paired_two_sided_sign_p'], '| answers won/lost:', i['won'], i['lost'])
    print('P31.TR out of', doc['excerpts']['questions'])
    for k in ('rlvr', 'control', 'primi', 'ruoli'):
        v = stats['p31tr']['methods'][k]
        print(k, '| exact:', v['exact'], '| missing fields readable:', v['readable_missing'],
              '| observed inventions:', v['invented'])
    print('P36 | visible totals | exact, unscorable')
    for k, v in doc['challenge_P36']['results'].items():
        print(k, v['visible_totals_exact'], v['visible_totals_unscorable'])


if __name__ == '__main__':
    try:
        main(sys.argv[1:])
    except (ValueError, KeyError, TypeError, OSError, StopIteration, OverflowError) as err:
        print('ERROR / ERRORE:', str(err), file=sys.stderr)
        raise SystemExit(1) from None
