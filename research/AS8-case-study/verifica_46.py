# SPDX-License-Identifier: Apache-2.0
"""Rebuild all 46 losses from frozen public AS8-02 decisions using only Python."""
import csv, hashlib, io, itertools, json
from pathlib import Path
if not __debug__:
    raise SystemExit("Run Python without optimization flags")
HERE = Path(__file__).resolve().parent
R = range(8)
def sha(b):
    return hashlib.sha256(b).hexdigest()
def matrix(seed):
    cells = []
    for _ in range(64):
        seed = (1664525 * seed + 1013904223) % 2**32
        cells.append(1 + (seed // 256) % 97)
    return [cells[8*i:8*(i+1)] for i in R]
def calculate():
    raw = (HERE.parent / "AS8" / "validation" / "AS8-02" / "predictions.jsonl").read_bytes()
    assert sha(raw) == "1cb27031dd7ae3ae678f0bbc4e957834a1a4a91c222b37405b1ef23ff8fab564"
    pred = list(map(json.loads, raw.splitlines()))
    assert len(pred) == len({x["counter"] for x in pred}) == 1352
    rows = []
    for p in pred:
        a = matrix(p["seed"])
        def cost(v):
            return sum(c[j] for c, j in zip(a, v, strict=True))
        g, l = [p["decisions"][s+"_best_swaps"] for s in ("greedy", "learned")]
        assert sorted(g) == sorted(l) == list(R)
        gc, lc = cost(g), cost(l)
        if lc <= gc:
            continue
        minima = [1000] * 9
        best, count = 1000, 0
        for perm in itertools.permutations(R):
            d = sum(j != k for j,k in zip(l,perm,strict=True))
            c = cost(perm)
            minima[d] = min(c,minima[d])
            if c < best:
                best, count = c, 1
            elif c == best:
                count += 1
        rows.append([p["counter"],p["seed"],gc,lc,lc-gc,minima[2],minima[3],min(lc,minima[3]),best,count])
    return rows

if __name__ == "__main__":
    data = (HERE / "AS8_02_46.csv").read_bytes()
    assert sha(data) == "01d2b9ea3d105d60417b363e175d337c0b230667e2ab8d9bd09292822d722561"
    table = list(csv.reader(io.StringIO(data.decode("utf8"))))
    actual = calculate()
    assert len(actual) == 46 and actual == [list(map(int, row)) for row in table[1:]]
    print(json.dumps({"worse":len(actual),"strict_gain_two":sum(x[5]<x[3] for x in actual),
        "strict_gain_three":sum(x[7]<x[3] for x in actual),"optimal_three":sum(x[7]==x[8] for x in actual),
        "stays_worse_than_greedy":sum(x[7]>x[2] for x in actual)},sort_keys=True))

