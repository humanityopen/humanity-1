# Copyright 2026 HumanityAI
# SPDX-License-Identifier: Apache-2.0
"""Check B. Revised HumanityAI semantic replay with a shared, read-only input boundary."""
import math

from inputs import Assessment, require


def inserted(positions):
    # Direct chronological insertion on this snapshot. The fallback keeps the rule usable
    # beyond the former 8,000-element implementation cap without a quadratic flat list.
    if len(positions) <= 8000:
        seq = []
        for i, position in enumerate(positions, 1):
            seq.insert(position - 1, i)
        return tuple(seq)
    blocks = [[]]
    for i, position in enumerate(positions, 1):
        offset = position - 1
        for index, block in enumerate(blocks):
            if offset <= len(block):
                block.insert(offset, i)
                if len(block) > 1024:
                    blocks[index:index + 1] = [block[:512], block[512:]]
                break
            offset -= len(block)
        else:
            require(False, "Position outside open blocks")
    return tuple(value for block in blocks for value in block)


def insert(inp, gold):
    n, *positions = inp
    require(1 <= n <= 500000 and len(positions) == n)
    bad = sum(a < 1 or a > i for i, a in enumerate(positions, 1))
    if bad:
        issue = "not_a_permutation" if sorted(gold) != list(range(1, n + 1)) else ""
        return Assessment("undefined", False, bad, signal=issue)
    return Assessment("one", inserted(positions) == gold)


def xor_reference(n, edges):
    adj = [[] for _ in range(n)]
    for a, b, z in edges:
        adj[a].append((b, z))
        adj[b].append((a, z))
    x = [None] * n
    ties = 0
    for root in range(n):
        if x[root] is not None:
            continue
        comp = [root]
        x[root] = 0
        for a in comp:
            for b, z in adj[a]:
                if x[b] is None:
                    x[b] = x[a] ^ z
                    comp.append(b)
                elif x[a] ^ x[b] != z:
                    return None, 0
        if len(comp) > 1:
            mask = 0
            for b in range(30):
                ones = sum((x[i] >> b) & 1 for i in comp)
                mask |= int(2 * ones > len(comp)) << b
                ties += int(2 * ones == len(comp))
            for i in comp:
                x[i] ^= mask
    return tuple(x), ties


def restricted(inp, gold):
    n, m, *rest = inp
    require(1 <= n <= 200000 and 0 <= m <= 100000 and len(rest) == 3 * m)
    edges = [(a - 1, b - 1, z) for a, b, z in zip(*[iter(rest)] * 3)]
    require(all(0 <= a < n and 0 <= b < n and 0 <= z < 2**30 for a, b, z in edges))
    over = sum(z > 1000000000 for _, _, z in edges)
    opt, ties = xor_reference(n, edges)
    if opt is None:
        return Assessment("none", gold == (-1,), over)
    require(all(opt[a] ^ opt[b] == z for a, b, z in edges))
    if (len(gold) != n or min(gold) < 0 or sum(gold) != sum(opt)
            or any(gold[a] ^ gold[b] != z for a, b, z in edges)):
        return Assessment("many" if ties else "one", False, over)
    return Assessment("many" if ties else "one", True, over, opt != gold)


def cube_pairs(n):
    # With d = x-y and h = x+y, 4*n = d*(3*h*h+d*d). Necessarily 0 < d**3 < n.
    d = 1
    while d * d * d < n:
        q, r = divmod(n, d)
        if r == 0:
            s, u = divmod(4 * q - d * d, 3)
            h = math.isqrt(s)
            if u == 0 and h * h == s and h > d and (h - d) % 2 == 0:
                x, y = (h + d) // 2, (h - d) // 2
                require(y >= 1 and x**3 - y**3 == n)
                yield x, y
        d += 1


def cubes(inp, gold):
    n, = inp
    require(1 <= n <= 10**18)
    pairs = list(cube_pairs(n))
    message = ""
    if len(gold) == 2 and gold[1] < 1 and gold[0]**3 == n + gold[1]**3:
        message = "equation_only"
    if pairs:
        state = "many" if len(pairs) > 1 else "one"
        return Assessment(state, gold in pairs, differs=gold in pairs and pairs[0] != gold,
                          signal=message)
    return Assessment("none", gold == (-1,), signal=message)


def first_wins(n, odd):
    # Count classes from the official game argument, with strictly positive counters.
    if n <= 2:
        return n == 1
    return bool(odd % 2 or (n, odd) == (3, 2))


def game(inp, gold):
    n, *piles = inp
    require(1 <= n <= 200000 and n == len(piles) and all(1 <= a <= 10**9 for a in piles))
    winner = int(not first_wins(n, sum(a % 2 for a in piles)))
    ok = len(gold) == 1 and gold[0] == winner
    return Assessment("one", ok, signal="" if ok else "winner_mismatch")


CHECK = dict(abc392_f=insert, abc396_e=restricted, abc397_d=cubes, arc192_b=game)

