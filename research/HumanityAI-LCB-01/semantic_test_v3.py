# Copyright 2026 HumanityAI
# SPDX-License-Identifier: Apache-2.0
"""HumanityAI semantic replay tests. Enumerate small mathematical objects in memory."""
import collections
import functools
import itertools
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import independent as a
import semantic_replay_v3 as b
from inputs import require


@functools.lru_cache(maxsize=400000)
def minimax(piles, used):
    for i, size in enumerate(piles):
        if not size:
            continue
        visited = used | (1 << i)
        if visited == (1 << len(piles)) - 1:
            return True
        child = piles[:i] + (size - 1,) + piles[i + 1:]
        if not minimax(child, visited):
            return True
    return False


def suite():
    totals = collections.Counter()
    for n in range(1, 8):
        for order in itertools.permutations(range(1, n + 1)):
            # Recover insertion ranks by counting preceding smaller entries.
            pos = [0] * n
            for j, v in enumerate(order):
                pos[v - 1] = 1 + sum(k < v for k in order[:j])
            require(a.place(pos) == b.inserted(pos) == order)
            totals["permutations"] += 1
    for n in range(1, 7):
        for values in itertools.combinations_with_replacement(range(1, 5), n):
            require(a.starts_win(values) == b.first_wins(n, sum(t % 2 for t in values))
                    == minimax(values, 0))
            totals["games"] += 1
    minimax.cache_clear()
    for n in range(1, 5):
        sets = itertools.combinations(range(n), 2)
        edges = [(i, j, z) for i, j in sets for z in range(4)]
        edges.extend((i, i, z) for i in range(n) for z in (0, 1))
        for k in range(4):
            for es in itertools.combinations(edges, k):
                legal = [x for x in itertools.product(range(4), repeat=n)
                         if all((x[i] ^ x[j]) == z for i, j, z in es)]
                result = a.optimum(n, es)
                opt, ties = b.xor_reference(n, es)
                require((opt is None) == (result is None) == (not legal))
                if legal:
                    cost = min(map(sum, legal))
                    best = [x for x in legal if sum(x) == cost]
                    require(result == (cost, ties, opt))
                    require(len(best) == 1 << ties and opt == min(best))
                totals["graphs"] += 1
    limit = 20000
    ref = collections.defaultdict(set)
    x = 2
    while x**3 - (x - 1)**3 <= limit:
        for y in range(1, x):
            n = x**3 - y**3
            if n <= limit:
                ref[n].add((x, y))
        x += 1
    for n in range(1, limit + 1):
        require(set(a.solutions(n)) == set(b.cube_pairs(n)) == ref[n])
        totals["integer_differences"] += 1
    return dict(totals)


if __name__ == "__main__":
    print(json.dumps(suite(), sort_keys=True))

