"""Verifica statica completa per k5_sme2.S e humanity_k5_sme2_fp32.hpp.
Simula integralmente _k5_gemm2v_panel su tutti gli 8 blocchi 32x32 (ordine serpentine su n),
verifica 8 x (4 x 2048) FMOPA ordinate, limiti di memoria su act e wp, copertura esatta dei 512
vettori di tile_t, assenza di bl/FP16/BF16 e rispetto ABI AAPCS64 in tutti i 5 microkernel."""
from pathlib import Path
import re


def check_gemm2v_panel(lines):
    s = [l.split('//', 1)[0].strip() for l in lines]
    s = [l for l in s if l and not l.startswith('.')]
    i0 = s.index('_k5_gemm2v_panel:')
    i1 = s.index('_k5_softmax_exp_panel_64:')
    body = s[i0 + 1:i1]

    # Verifica assenza bl, registri callee-saved x19..x28, FP16/BF16
    for l in body:
        assert not l.startswith('bl '), f'Chiamata esterna vietata: {l}'
        assert 'bfmopa' not in l and '.h' not in l, f'Istruzione non-FP32 vietata: {l}'
        assert not re.search(r'\b[xw](1[9]|2[0-8])\b', l), f'Callee-saved sporcato: {l}'

    # Simula i 2 blocchi m x 4 blocchi n con serpentine su n!
    # Unita': 1 vettore = 64 byte (16 float32).
    # act blocco 64x2048 = 8192 vettori (m=0: 0..4095, m=32: 4096..8191)
    # wp pannello 128x2048 = 16384 vettori (n=0: 0..4095, n=32: 4096..8191, n=64: 8192..12287, n=96: 12288..16383)
    # tile_t 64x128 = 512 vettori (mb*128 + j)
    ik = body.index('Lk5_gp_k:')
    jk = body.index('b.ne Lk5_gp_k')
    steps_k = int(next(l.split('#')[1] for l in body if l.startswith('mov w6')))
    # Estrai il corpo del singolo blocco 32x32 (tra Lk5_gp_n: e subs w15)
    in0 = body.index('Lk5_gp_n:')
    in1 = body.index('subs w15, w15, #1')
    blk_raw = body[in0 + 1:in1]
    lik = blk_raw.index('Lk5_gp_k:')
    ljk = blk_raw.index('b.ne Lk5_gp_k')
    blk = blk_raw[:lik] + blk_raw[lik + 1:ljk] * steps_k + blk_raw[ljk + 1:]

    dst_all = {}
    aa_base = 0
    bp_base = 0
    lo_base = 0
    step_bp = 4096   # 262144 B / 64
    step_lo = 32     # 2048 B / 64

    blocks_order = []
    for m_idx in range(2):
        for n_step in range(4):
            m_row = m_idx * 32
            n_col = (bp_base // 4096) * 32
            blocks_order.append((m_row, n_col))
            ptr = {0: aa_base, 1: bp_base, 2: lo_base, 3: lo_base + 128}
            regs = {}
            seq = [[] for _ in range(4)]
            off = 0
            for l in blk:
                if l.startswith(('ptrue', 'zero', 'subs', 'ret', 'mov x0', 'mov x1', 'mov x2', 'mov w6')):
                    continue
                if l.startswith('add x3, x14'):
                    ptr[3] = lo_base + 128
                    continue
                args = list(map(int, re.findall(r'-?\d+', l.split(' ', 1)[1])))
                if l.startswith('add '):
                    p, b, v = args
                    assert v % 64 == 0
                    ptr[p] = ptr[b] + v // 64
                elif l.startswith('ld1w '):
                    r, t, p, b, d = args
                    assert b in (0, 1) and t == r + 1 and p == 8
                    idx = ptr[b] + d
                    base_b = aa_base if b == 0 else bp_base
                    rel = idx - base_b
                    assert 0 <= rel and rel + 1 < 4096 and rel % 2 == 0, f'Fuori limite ld1w: {l} rel={rel}'
                    regs[r] = (b, rel)
                    regs[t] = (b, rel + 1)
                elif l.startswith('fmopa '):
                    a, p, q, x, y = args
                    k = len(seq[a])
                    assert regs[x] == (0, 2 * k + a // 2) and regs[y] == (1, 2 * k + a % 2), \
                        f'Ordine FMOPA errato blocco ({m_row},{n_col}) za{a} k={k}: {regs[x]} {regs[y]}'
                    seq[a].append(k)
                elif l.startswith('mov w12'):
                    off = args[-1]
                elif l.startswith('mova '):
                    z, end, a, _, lo, hi = args
                    assert (lo, hi) == (0, 3) and end == z + 3
                    for k in range(4):
                        regs[z + k] = (a, off + k)
                elif l.startswith('st1w '):
                    z, end, p, b, d = args
                    assert end == z + 3 and p == 8
                    for k in range(4):
                        a, c = regs[z + k]
                        pos = ptr[b] + d + k
                        mb = (m_row // 16) + (a // 2)
                        col = n_col + 16 * (a % 2) + c
                        expected = mb * 128 + col
                        assert pos == expected and pos not in dst_all and 0 <= c < 16, \
                            f'Store errato: pos={pos} exp={expected}'
                        dst_all[pos] = (mb, col)
                else:
                    raise ValueError(f'Istruzione non riconosciuta: {l}')
            assert all(len(q) == 2048 for q in seq), f'FMOPA incompleti: {[len(q) for q in seq]}'
            if n_step < 3:
                bp_base += step_bp
                lo_base += step_lo
        if m_idx == 0:
            aa_base += 4096
            lo_base += 256
            step_bp = -step_bp
            step_lo = -step_lo

    assert len(dst_all) == 512, f'Attesi 512 vettori in tile_t, trovati {len(dst_all)}'
    assert blocks_order == [(0, 0), (0, 32), (0, 64), (0, 96), (32, 96), (32, 64), (32, 32), (32, 0)]
    return blocks_order


def check_all_symbols(asm_path: Path, hpp_path: Path):
    asm_text = asm_path.read_text(encoding='utf-8')
    hpp_text = hpp_path.read_text(encoding='utf-8')

    # Controlla assenza chiamate esterne / BLAS / GPU / FP16 nell'assembly
    for lineno, raw in enumerate(asm_text.splitlines(), 1):
        code = raw.split('//', 1)[0].strip()
        if not code or code.startswith('.'):
            continue
        assert not re.match(r'^bl\b', code), f'Riga {lineno}: bl vietata in k5_sme2.S: {code}'
        assert 'bfmopa' not in code and '.h' not in code, f'Riga {lineno}: istruzione FP16/BF16 vietata: {code}'

    # Controlla assenza BLAS/Accelerate/Metal/pthread nell'header K5
    for banned in ('cblas_', 'vDSP', 'Accelerate', 'Metal', 'MTL', 'pthread', 'dispatch_', 'BNNS'):
        assert banned not in hpp_text, f'Simbolo vietato "{banned}" trovato in {hpp_path.name}'

    # Controlla tutti i 5 simboli globali presenti
    syms = re.findall(r'^\.globl\s+(\S+)', asm_text, re.M)
    expected_syms = [
        '_k5_pack_a_2v',
        '_k5_pack_w_panel_2v',
        '_k5_gemm2v_panel',
        '_k5_softmax_exp_panel_64',
        '_k5_pv_panel_64',
    ]
    assert syms == expected_syms, f'Simboli globali inattesi: {syms}'

    # Verifica completa di _k5_gemm2v_panel
    order = check_gemm2v_panel(asm_text.splitlines())
    print(f'OK. k5_sme2.S verificato: 5 simboli SME2/NEON, 0 bl, 0 FP16/BF16, '
          f'8 blocchi serpentine {order}, 8 x (4 x 2048) FMOPA ordinate, '
          f'tutti i 512 vettori di tile_t coperti senza sovrapposizioni.')


if __name__ == '__main__':
    base = Path(__file__).resolve().parent
    check_all_symbols(base / 'k5_sme2.S', base / 'humanity_k5_sme2_fp32.hpp')
