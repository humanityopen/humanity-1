"""AS8-02 | Locked local validation. Run from an intact AS8-01 archive.
Copyright 2026 HumanityAI. SPDX-License-Identifier: Apache-2.0
Default output is a fresh report after checking frozen inputs and predictions.
"""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
FOLDER = "validation/AS8-02/"
LOCKED = [
    "code/audit.py", "code/orders.py", "code/reference.py", "code/replay.py",
    "model/layout.json", "model/seeds.json", "model/weights.f32",
    FOLDER + "PROTOCOL.md", FOLDER + "validate.py",
]
SIZE = 1352


def digest(b):
    return hashlib.sha256(b).hexdigest()


def require(value, reason):
    if not value:
        raise ValueError(reason)


def manifest(names):
    return "".join(digest((BASE / name).read_bytes()) + "  " + name + "\n"
                   for name in sorted(names)).encode("ascii")


def validate_lock():
    require(manifest(LOCKED) == (HERE / "LOCK.sha256").read_bytes(), "protocol drift")


def direct(seed):
    cells = []
    for _ in range(64):
        seed = (1664525 * seed + 1013904223) & 4294967295
        cells.append(1 + ((seed >> 8) % 97))
    return bytes(cells)


def select():
    old = json.loads((BASE / "model/seeds.json").read_bytes())
    seeds = set(old["test"] + old["training"])
    matrices = {direct(s) for s in seeds}
    require(len(seeds) == len(matrices) == 5608, "AS8-01 exclusions")
    counter = skipped_seeds = skipped_matrices = 0
    selected = []
    while len(selected) < SIZE:
        key = f"HumanityAI/AS8-02/fresh/{counter:06d}".encode("ascii")
        s = int.from_bytes(hashlib.sha256(key).digest()[:4], "big")
        counter += 1
        if s in seeds:
            skipped_seeds += 1
            continue
        a = direct(s)
        if a in matrices:
            skipped_matrices += 1
            continue
        seeds.add(s)
        matrices.add(a)
        selected.append({"counter": counter-1, "seed": s})
    return selected, dict(examined=counter, skipped_seed=skipped_seeds,
                          skipped_matrix=skipped_matrices, accepted=len(selected),
                          old_seed_overlap=0, old_matrix_overlap=0)


def forecast(rows):
    from orders import candidates
    from audit import encode
    choices = candidates(rows, BASE)
    return b"".join(encode({**r, "decisions": choices[r["seed"]]}) for r in rows)


def assess(raw, selected, exclusions):
    from reference import check, cost, exact, hungarian, matrix
    from audit import encode, paired
    from replay import np
    # All predictions already exist and have been checked before any label is generated.
    permutations = np.array(list(itertools.permutations(range(8))), dtype=np.intp).T.copy()
    require(permutations.shape == (8, 40320), "permutations")
    labels, costs = hashlib.sha256(), hashlib.sha256()
    gaps, canonical, ties = {}, {}, {}
    total = 0
    families = ("greedy", "learned")
    alternatives = ("", "_reverse", "_best", "_swaps", "_reverse_swaps", "_best_swaps")
    required = {f + suffix for f in families for suffix in alternatives}
    for ref, line in zip(selected, raw.splitlines(), strict=True):
        row = json.loads(line)
        check(row["counter"] == ref["counter"] and row["seed"] == ref["seed"], "foreign row")
        pred = row["decisions"]
        check(set(pred) == required, "missing or extra method")
        a = matrix(row["seed"])
        blob = direct(row["seed"])
        check(blob == bytes(x for r in a for x in r), "generator mismatch")
        costs.update(blob)
        objective, columns, nties = exact(a)
        check(hungarian(a) == (objective, columns), "Hungarian check")
        sums = np.zeros(40320, dtype=np.int32)
        values = np.asarray(a, dtype=np.int32)
        for i in range(8):
            sums += values[i, permutations[i]]
        first = int(sums.argmin())
        check((int(sums[first]), permutations[:, first].tolist(), int((sums == sums[first]).sum()))
              == (objective, columns, nties), "exhaustive check")
        labels.update(encode(dict(seed=row["seed"], minimum=objective, columns=columns, optima=nties)))
        ties[nties] = ties.get(nties, 0) + 1
        total += objective
        for key in sorted(required | {"exact"}):
            result = pred[key] if key != "exact" else columns
            gaps.setdefault(key, []).append(cost(a, result) - objective)
            canonical[key] = canonical.get(key, 0) + (result == columns)
        for method in families:
            for suffix in ("", "_swaps"):
                expected = min((pred[method+suffix], pred[method+"_reverse"+suffix]),
                               key=lambda v: (cost(a, v), tuple(v)))
                check(pred[method+"_best"+suffix] == expected, "non-observable selection")
    metrics = {}
    for key, g in gaps.items():
        check(len(g) == SIZE and min(g) >= 0, "bad costs")
        metrics[key] = dict(rows=SIZE, optimum=g.count(0), canonical=canonical[key], gap_sum=sum(g),
                            mean_gap=sum(g)/SIZE, worst_gap=max(g))
    comparisons = {}
    for x, y in (("learned_best_swaps", "greedy_best_swaps"),
                 ("learned_swaps", "greedy_swaps"), ("learned", "greedy"),
                 ("learned_best_swaps", "learned_swaps"),
                 ("greedy_best_swaps", "greedy_swaps"),
                 ("learned_best_swaps", "exact")):
        comparisons[x+"_vs_"+y] = paired(gaps[x], gaps[y])
    return dict(experiment="AS8-02", scope="local_new_seeds_same_generator", sampling=exclusions,
                minimum_sum=total, multiplicities=ties, metrics=metrics, comparisons=comparisons,
                enumerated_permutations=SIZE * 40320,
                hashes=dict(protocol_sha256=digest((HERE/"LOCK.sha256").read_bytes()),
                            predictions_sha256=digest(raw), cells_sha256=costs.hexdigest(),
                            labels_sha256=labels.hexdigest()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--predict", action="store_true", help="print choices only in JSONL")
    mode.add_argument("--score", action="store_true", help="score the archived, locked choices")
    args = parser.parse_args()
    validate_lock()
    sys.path.insert(0, str(BASE / "code"))
    selected, stats = select()
    if args.predict:
        sys.stdout.buffer.write(forecast(selected))
        return
    require(manifest([FOLDER+"predictions.jsonl"]) == (HERE/"PREDICTIONS.sha256").read_bytes(),
            "prediction index mismatch")
    raw = (HERE / "predictions.jsonl").read_bytes()
    if not args.score:
        require(forecast(selected) == raw, "local predictions differ")
    report = assess(raw, selected, stats)
    text = (json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("ascii")
    if not args.score:
        require(text == (HERE/"report.json").read_bytes(), "local report differs")
    sys.stdout.buffer.write(text)


if __name__ == "__main__":
    main()
