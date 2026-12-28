"""Audit dei tempi appaiati e della precisione per la gara ufficiale HumanityAI K5 vs Codex CX vs K4.
Progettato per essere pulito sotto `python3 -W error::ResourceWarning`."""
from pathlib import Path
import csv
import math
import statistics as st
import sys
from collections import Counter
from itertools import permutations

CASES = ['41027-1', '1227-1', '8844-1', '41027-0', '41027-10', '0--1']
KEYS = ['k4', 'cx', 'k5']


def read_case(folder: Path, case: str):
    csv_path = folder / f'{case}.csv'
    txt_path = folder / f'{case}.txt'
    with csv_path.open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    with txt_path.open(encoding='utf-8') as f:
        log = f.read().splitlines()

    assert len(rows) == 90, f'{csv_path}: attese 90 righe, trovate {len(rows)}'
    assert 'bits cx differences=0' in log, f'{txt_path}: manca bits cx differences=0'
    assert 'bits k5 differences=0' in log, f'{txt_path}: manca bits k5 differences=0'

    d = {k: [] for k in KEYS}
    orders = Counter()
    for r in range(30):
        group = rows[3 * r:3 * r + 3]
        orders[tuple(x['kernel'] for x in group)] += 1
        for p, x in enumerate(group):
            assert (int(x['round']), int(x['position'])) == (r, p)
            assert f"{x['seed']}-{x['scale']}" == case
            t = float(x['ms'])
            assert math.isfinite(t) and t > 0
            d[x['kernel']].append(t)
    assert orders == Counter({p: 5 for p in permutations(KEYS)}), f'{csv_path}: permutazioni non bilanciate'

    err = {}
    for k in KEYS:
        v = d[k]
        q = st.quantiles(v, n=100, method='inclusive')
        line = next(l for l in log if f' {k} median=' in l)
        fields = dict(z.split('=') for z in line.split()[3:])
        for label, val in [('median', st.median(v)), ('IQR', q[74] - q[24]), ('p95', q[94]), ('min', min(v))]:
            assert abs(float(fields[label]) - val) < 1e-6, f'{txt_path} {k} {label} mismatch'
        err[k] = float(fields['maxerr'])
        assert int(fields['pass']) == int(err[k] <= 2.86e-5 and st.median(v) < 29.867)

    assert err['k5'] == err['cx'] == err['k4'] and 0.0 <= err['k5'] <= 2.86e-5
    return d, err['k5']


def report(folders):
    print('Serie:', *[d.name for d in folders])
    print('caso         K4 ms    CX ms    K5 ms  vsCX%  vsK4%   p95 CX   p95 K5  win(K5/CX)  delta(CX-K5)        err FP64')
    tot_n = 0
    win_cx_cases = 0
    win_k4_cases = 0
    win_cx_rounds = 0
    win_k4_rounds = 0
    p95 = lambda v: st.quantiles(v, n=100, method='inclusive')[94]
    for case in CASES:
        vk4, vcx, vk5 = [], [], []
        err_val = None
        for folder in folders:
            data, e = read_case(folder, case)
            vk4.extend(data['k4'])
            vcx.extend(data['cx'])
            vk5.extend(data['k5'])
            err_val = e
        mk4, mcx, mk5 = st.median(vk4), st.median(vcx), st.median(vk5)
        diff_cx = [c - k for c, k in zip(vcx, vk5)]
        diff_k4 = [b - k for b, k in zip(vk4, vk5)]
        w_cx = sum(x > 0 for x in diff_cx)
        w_k4 = sum(x > 0 for x in diff_k4)
        g_cx = 100.0 * (1.0 - mk5 / mcx)
        g_k4 = 100.0 * (1.0 - mk5 / mk4)
        print(f'{case:10} {mk4:8.4f} {mcx:8.4f} {mk5:8.4f} {g_cx:+6.2f} {g_k4:+6.2f} '
              f'{p95(vcx):8.4f} {p95(vk5):8.4f}  {w_cx:4}/{len(vk5):<4}  {st.median(diff_cx):+11.5f}  {err_val:14.8g}')
        win_cx_cases += int(mk5 < mcx and mk5 < 29.867)
        win_k4_cases += int(mk5 < mk4 and mk5 < 29.867)
        win_cx_rounds += w_cx
        win_k4_rounds += w_k4
        tot_n += len(vk5)
    print(f'Casi vinti K5 vs CX: {win_cx_cases}/6 | Round vinti K5 vs CX: {win_cx_rounds}/{tot_n} ({100.0 * win_cx_rounds / tot_n:.2f}%)')
    print(f'Casi vinti K5 vs K4: {win_k4_cases}/6 | Round vinti K5 vs K4: {win_k4_rounds}/{tot_n} ({100.0 * win_k4_rounds / tot_n:.2f}%)')
    print()


if __name__ == '__main__':
    folders = [Path(a) for a in sys.argv[1:]]
    if not folders:
        raise SystemExit('Uso: python3 -W error::ResourceWarning verifica_k5.py cartella_gara [altre_cartelle]')
    for d in folders:
        report([d])
    if len(folders) > 1:
        report(folders)
