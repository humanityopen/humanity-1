"""HumanityAI | AS8-01 | Integer reference methods. SPDX-License-Identifier: Apache-2.0"""
from hashlib import sha256
from itertools import combinations

N = 8
R = range(N)
PAIRS = tuple(combinations(R, 2))
UINT32 = (1 << 32) - 1


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def family(seed, index):
    check(type(seed) is int and 0 <= seed <= UINT32, "invalid seed")
    check(type(index) is int and 0 <= index < 32, "invalid index")
    return seed ^ ((2_654_435_769 * (index + 1)) & UINT32)


def partition(group):
    digest = sha256(b"assegnazioni-8x8-v1" + group.to_bytes(4, "big")).digest()
    return "test" if int.from_bytes(digest[:8], "big") % 5 == 0 else "train"


def matrix(seed):
    """Regenerate each cell as an affine function of the initial state."""
    multiplier, shift = 1, 0
    cells = []
    for _ in range(N * N):
        multiplier = multiplier * 1_664_525 % (1 << 32)
        shift = (shift * 1_664_525 + 1_013_904_223) % (1 << 32)
        state = (multiplier * seed + shift) % (1 << 32)
        cells.append(1 + (state // 256) % 97)
    return [cells[i:i+N] for i in range(0, N*N, N)]


def valid_matrix(a):
    check(type(a) is list and len(a) == N, "expected eight rows")
    for row in a:
        check(type(row) is list and len(row) == N, "expected eight columns")
        check(all(type(x) is int and 1 <= x <= 97 for x in row), "invalid cost")


def cost(a, p):
    check(type(p) in (list, tuple) and len(p) == N, "expected eight choices")
    check(all(type(j) is int for j in p) and sorted(p) == list(R), "invalid permutation")
    return sum(a[i][p[i]] for i in R)


# From a set of already used columns, add one free column in the next row.
TRANSITIONS = tuple(
    tuple((j, mask | (1 << j)) for j in R if not mask & (1 << j))
    for mask in range(1 << N)
)


def exact(a):
    """Forward subset DP. Count all minimizers and keep the smallest base-8 word."""
    valid_matrix(a)
    inf = N * 97 + 1
    best, count, word = [inf] * 256, [0] * 256, [0] * 256
    best[0], count[0] = 0, 1
    for used in range(255):
        row = a[used.bit_count()]
        for col, nxt in TRANSITIONS[used]:
            val = best[used] + row[col]
            code = 8 * word[used] + col
            if val < best[nxt]:
                best[nxt], count[nxt], word[nxt] = val, count[used], code
            elif val == best[nxt]:
                count[nxt] += count[used]
                word[nxt] = min(word[nxt], code)
    p = [(word[255] >> (3 * (7 - i))) & 7 for i in R]
    check(cost(a, p) == best[255] and 1 <= count[255] <= 40320, "DP check failed")
    return best[255], p, count[255]


def hungarian(a):
    """Independent exact certificate on the lexicographically augmented objective."""
    valid_matrix(a)
    scale = N ** N
    c = [[scale * a[i][j] + j * 8 ** (7 - i) for j in R] for i in R]
    u, v, row, prev = ([0] * 9 for _ in range(4))
    for i in range(1, 9):
        row[0] = i
        j = 0
        used = [False] * 9
        slack = [10 ** 15] * 9
        while row[j]:
            used[j] = True
            r = row[j]
            free = [k for k in range(1, 9) if not used[k]]
            for k in free:
                delta = c[r - 1][k - 1] - u[r] - v[k]
                if delta < slack[k]:
                    slack[k], prev[k] = delta, j
            amount, k = min((slack[t], t) for t in free)
            check(amount >= 0, "negative dual increment")
            for t in range(9):
                if used[t]:
                    u[row[t]] += amount
                    v[t] -= amount
                else:
                    slack[t] -= amount
            j = k
        while j:
            row[j] = row[prev[j]]
            j = prev[j]
    p = [-1] * 8
    for j in range(1, 9):
        p[row[j] - 1] = j - 1
    value = cost(a, p)
    primal = sum(c[i][p[i]] for i in R)
    check(all(u[i+1] + v[j+1] <= c[i][j] for i in R for j in R), "dual feasibility")
    check(all(u[i+1] + v[p[i]+1] == c[i][p[i]] for i in R), "complementary slackness")
    check(primal == sum(u[1:]) + sum(v[1:]) and primal // scale == value,
          "dual and primal costs disagree")
    return value, p


def greedy(a):
    p = []
    for row in a:
        p.append(min((row[j], j) for j in R if j not in p)[1])
    return p


def regret(a):
    """Audit-only control. Allocate the row most hurt by losing its cheapest option."""
    p = [-1] * N
    free = list(R)
    for _ in R:
        options = []
        for i in R:
            if p[i] != -1:
                continue
            ranked = sorted((a[i][j], j) for j in free)
            damage = ranked[1][0] - ranked[0][0] if len(free) > 1 else 0
            options.append((-damage, i, ranked[0][1]))
        _, i, j = min(options)
        p[i] = j
        free.remove(j)
    return p


def swaps(a, initial):
    """Rescore every exchanged permutation, avoiding the fit script's delta formula."""
    p = list(initial)
    current = cost(a, p)
    moves = 0
    while True:
        candidates = []
        for i, j in PAIRS:
            q = p.copy()
            q[i], q[j] = q[j], q[i]
            score = sum(a[r][q[r]] for r in R)
            candidates.append((score, i, j, q))
        winner, _, _, q = min(candidates)
        if winner >= current:
            return p, moves
        p = q
        current = winner
        moves += 1

