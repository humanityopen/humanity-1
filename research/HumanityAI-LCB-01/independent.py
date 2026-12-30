# Copyright 2026 HumanityAI
# SPDX-License-Identifier: Apache-2.0
"""Check A. Empty slots, weighted components, integer discriminants and a parity invariant."""
import math
from collections import defaultdict

from inputs import Assessment, require


def place(positions):
    # Initially each Fenwick interval contains as many open slots as its length.
    n = len(positions)
    bit = [i & -i for i in range(n + 1)]
    order = [0] * n
    for value in range(n, 0, -1):
        left = 0
        rank = positions[value - 1]
        step = 1 << (n.bit_length() - 1)
        while step:
            candidate = left + step
            if candidate <= n and bit[candidate] < rank:
                rank -= bit[candidate]
                left = candidate
            step //= 2
        require(left < n and order[left] == 0 and rank == 1)
        order[left] = value
        slot = left + 1
        while slot <= n:
            bit[slot] -= 1
            slot += slot & -slot
    return tuple(order)


def insert(values, answer):
    n = values[0]
    p = values[1:]
    require(1 <= n <= 500000 and len(p) == n)
    bad = sum(not 1 <= pos <= index for index, pos in enumerate(p, 1))
    if bad:
        valid_permutation = set(answer) == set(range(1, n + 1)) and len(answer) == n
        return Assessment("undefined", False, bad,
                          signal="" if valid_permutation else "not_a_permutation")
    return Assessment("one", place(p) == answer)


class Forest:
    def __init__(self, n):
        self.parent = list(range(n))
        self.mass = [1] * n
        self.delta = [0] * n

    def find(self, x):
        # Path halving preserves the XOR difference to the new parent.
        parent, delta = self.parent, self.delta
        value = 0
        while x != parent[x]:
            old = parent[x]
            delta[x] ^= delta[old]
            parent[x] = parent[old]
            value ^= delta[x]
            x = parent[x]
        return x, value

    def link(self, i, j, weight):
        root_i, li = self.find(i)
        root_j, lj = self.find(j)
        gap = weight ^ li ^ lj
        if root_i == root_j:
            return gap == 0
        if self.mass[root_i] > self.mass[root_j]:
            root_i, root_j = root_j, root_i
        self.delta[root_i] = gap
        self.parent[root_i] = root_j
        self.mass[root_j] += self.mass[root_i]
        return True


def optimum(n, edges):
    forest = Forest(n)
    for i, j, weight in edges:
        if not forest.link(i, j, weight):
            return None
    roots = [0] * n
    offsets = [0] * n
    groups = defaultdict(list)
    for i in range(n):
        node, offset = forest.find(i)
        roots[i] = node
        offsets[i] = offset
        if forest.mass[node] > 1:
            groups[node].append(offset)
    masks = {}
    bound = free = 0
    for node, vals in groups.items():
        size = len(vals)
        mask = 0
        for b in range(max(vals).bit_length()):
            bit = 1 << b
            ones = sum(1 for v in vals if v & bit)
            bound += bit * min(ones, size - ones)
            # A tied bit is free. Choose zero at the earliest vertex of this component.
            if 2 * ones == size:
                free += 1
            if 2 * ones > size or (2 * ones == size and vals[0] & bit):
                mask |= bit
        masks[node] = mask
    choice = tuple(v ^ masks.get(roots[i], 0) for i, v in enumerate(offsets))
    require(sum(choice) == bound)
    require(all((choice[i] ^ choice[j]) == z for i, j, z in edges))
    return bound, free, choice


def restricted(values, answer):
    n, m = values[:2]
    require(1 <= n <= 200000 and 0 <= m <= 100000 and len(values) == 2 + 3 * m)
    edges = []
    bad = 0
    for k in range(2, len(values), 3):
        x, y, z = values[k:k + 3]
        require(1 <= x <= n and 1 <= y <= n and 0 <= z < 1 << 30)
        bad += z > 10**9
        edges.append((x - 1, y - 1, z))
    result = optimum(n, edges)
    if result is None:
        return Assessment("none", answer == (-1,), bad)
    bound, free, witness = result
    ok = (len(answer) == n and min(answer) >= 0 and sum(answer) == bound
          and all((answer[i] ^ answer[j]) == z for i, j, z in edges))
    if ok:
        require(answer >= witness)
    return Assessment("many" if free else "one", ok, bad, ok and witness != answer)


def solutions(n):
    lo, hi = 0, 1000001
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if mid**3 <= n:
            lo = mid
        else:
            hi = mid
    require(lo**3 <= n < (lo + 1)**3)
    for gap in range(1, lo + 1):
        if n % gap:
            continue
        disc = 12 * (n // gap) - 3 * gap**2
        root = math.isqrt(disc)
        if root**2 != disc or root <= 3 * gap or (root - 3 * gap) % 6:
            continue
        y = (root - 3 * gap) // 6
        x = y + gap
        require(x > y >= 1 and x**3 - y**3 == n)
        yield x, y


def cubes(values, answer):
    require(len(values) == 1 and 1 <= values[0] <= 10**18)
    n = values[0]
    options = list(solutions(n))
    if not options:
        ok = answer == (-1,)
    else:
        ok = (len(answer) == 2 and answer[0] > answer[1] > 0
              and answer[0]**3 - answer[1]**3 == n)
        require(ok == (answer in options))
    signal = ""
    if not ok and len(answer) == 2 and min(answer) <= 0 and answer[0]**3 - answer[1]**3 == n:
        signal = "equation_only"
    state = "none" if not options else "one" if len(options) == 1 else "many"
    return Assessment(state, ok, differs=bool(ok and options and options[0] != answer), signal=signal)


def starts_win(a):
    if len(a) <= 2:
        return len(a) == 1
    if len(a) == 3:
        return any(v & 1 for v in a)
    return sum(a) % 2 == 1


def game(values, answer):
    n, a = values[0], values[1:]
    require(1 <= n <= 200000 and len(a) == n and min(a) >= 1 and max(a) <= 10**9)
    ok = answer == (0 if starts_win(a) else 1,)
    return Assessment("one", ok, signal="" if ok else "winner_mismatch")


CHECK = {"abc392_f": insert, "abc396_e": restricted, "abc397_d": cubes, "arc192_b": game}

