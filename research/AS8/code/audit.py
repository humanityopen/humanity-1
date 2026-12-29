"""AS8-01 | Independent integer audit, Python 3.10+ standard library only.
Copyright 2026 HumanityAI. SPDX-License-Identifier: Apache-2.0
No fitting, network access, service credentials or output files.
"""
from bisect import bisect_left
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
from reference import check, cost, exact, family, greedy, hungarian, matrix, partition, regret, swaps

FILES = {
    "data/train.jsonl": "c66a73b022d5a289e278429e483c15e67a71aa63f6a522e21b667deba7f879d1",
    "data/test.jsonl": "9c7d75ddfae6294d5c06dfe98baaeff1b4284253ca306b8d805bc4142e0b0be0",
    "model/layout.json": "45cbbf5946fa3ef166bd7848c3325d15f7fa341e5b8ccfc41adcf3acd8106d70",
    "model/weights.f32": "716ae6313381b66cb485a5a18471ca911a3061db822ecad8644c0920c2fb763f",
    "model/seeds.json": "3a47603c680b1481ca4050b7a36e468f8a3a234bada65d98d2f2e99856ee8394",
    "results/predictions.jsonl": "2a3b7132e50f188f768fe1e6faa58f4785ab11e289c24392a3819463e51e85f7",
    "results/observations.json": "8a71db2568265117527d2172d212cbd90ddb88eec311f4c8d52414650e3dcf52",
}


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def encode(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=True, allow_nan=False,
                       separators=(",", ":")) + "\n").encode("ascii")


def pairs(items):
    result = dict(items)
    check(len(result) == len(items), "duplicate JSON key")
    return result


def decode(raw):
    return json.loads(raw, object_pairs_hook=pairs)


def verified(root, name):
    f = root / name
    check(f.is_file() and not f.is_symlink(), "missing or linked " + name)
    b = f.read_bytes()
    check(sha(b) == FILES[name], "file digest mismatch: " + name)
    return b


def lines(root, name):
    return [decode(r) for r in verified(root, name).splitlines()]


def read_weights(root):
    layout = decode(verified(root, "model/layout.json"))
    values = verified(root, "model/weights.f32")
    shapes = {"inp.weight": [48, 8], "inp.bias": [48], "out.weight": [1, 48], "out.bias": [1]}
    for layer in range(3):
        for stage, rows, cols in [(0, 64, 144), (2, 48, 64)]:
            stem = f"stack.{layer}.{stage}."
            shapes[stem + "weight"] = [rows, cols]
            shapes[stem + "bias"] = [rows]
    check(layout == [[n, shapes[n]] for n in sorted(shapes)], "wrong parameter order")
    digest = hashlib.sha256()
    pos = 0
    for name, shape in layout:
        size = 4 * math.prod(shape)
        block = values[pos:pos+size]
        check(len(block) == size and all(math.isfinite(x[0]) for x in struct.iter_unpack("<f", block)),
              "invalid weight block")
        digest.update(name.encode("ascii"))
        digest.update(block)
        pos += size
    check(pos == len(values) == 37681 * 4, "model size mismatch")
    return layout, values, digest.hexdigest()


def observations(root):
    obs = decode(verified(root, "results/observations.json"))
    layout, values, named = read_weights(root)
    check(obs["experiment"] == "HumanityAI-AS8-01" and obs["cuda_class"] == "T4", "experiment")
    for key, value in {"parameter_count": 37681, "steps_per_fit": 1088, "batch_size": 128,
                       "train_rows": 4256, "test_rows": 1352, "seed": 103729, "epochs": 32}.items():
        check(obs[key] == value, key)
    history = obs["reported_training_history_per_fit"]
    check(len(history) == 32 and all(math.isfinite(v) for v in history), "loss history")
    scores = set()
    for name, count in (("colab", 1), ("kaggle", 2)):
        ev = obs["environment_reports"][name]
        check(ev["accelerators"] == count and ev["fits"] == 2 and ev["agreements"] == 1352, "fit metadata")
        check(ev["named_weight_digests"] == [named] * 2, "named parameter digest")
        check(ev["history_digests"] == [sha(encode(history))] * 2, "history digest")
        check(len(ev["score_digests"]) == 2, "score records")
        scores.update(ev["score_digests"])
        check(ev["first_file_digests"] == {
            "layout.json": FILES["model/layout.json"], "weights.f32": sha(values),
            "predictions.jsonl": FILES["results/predictions.jsonl"]}, "stored artifact digest")
    check(len(scores) == 1, "reported score hashes differ")
    return obs


def validate_row(r, split):
    check(set(r) == {"seed", "index", "costs", "columns", "minimum"}, "schema")
    group = family(r["seed"], r["index"])
    check(partition(group) == split, "incorrect family split")
    check(type(r["minimum"]) is int and r["costs"] == matrix(r["seed"]), "matrix")
    val, assignment, n = exact(r["costs"])
    check((val, assignment) == hungarian(r["costs"]), "integer oracles disagree")
    check(val == r["minimum"] == cost(r["costs"], r["columns"]), "minimum")
    check(assignment == r["columns"], "noncanonical minimizer")
    return group, n


def validate_split(root, split, meta, seeds, seen):
    inputs = lines(root, f"data/{split}.jsonl")
    check(len(inputs) == {"train": 4256, "test": 1352}[split], "dataset size")
    check([r["seed"] for r in inputs] == seeds == sorted(seeds), "seed order")
    cell_bytes, labels = hashlib.sha256(), hashlib.sha256()
    multiplicity, groups = Counter(), Counter()
    for r in inputs:
        group, n = validate_row(r, split)
        groups[group] += 1
        multiplicity[n] += 1
        block = bytes(x for row in r["costs"] for x in row)
        check(block not in seen, "repeated matrix")
        seen.add(block)
        for row in r["costs"]:
            cell_bytes.update(struct.pack("<8i", *row))
        labels.update(bytes(r["columns"]))
    check({"inputs": cell_bytes.hexdigest(), "labels": labels.hexdigest()} == meta, "split encoding")
    stats = dict(count=len(inputs), families=len(groups), minimum_sum=sum(r["minimum"] for r in inputs),
                 multiple_optima=len(inputs)-multiplicity[1], multiplicities=dict(sorted(multiplicity.items())),
                 family_sizes=dict(sorted(Counter(groups.values()).items())))
    return inputs, set(groups), stats


def metric(gaps):
    check(len(gaps) == 1352 and min(gaps) >= 0, "test gaps")
    return dict(n=len(gaps), optima=gaps.count(0), mean_gap=sum(gaps)/len(gaps),
                gap_sum=sum(gaps), worst_gap=max(gaps))


def paired(left, right):
    w = t = l = gained = lost = 0
    for a, b in zip(left, right, strict=True):
        w += a < b
        t += a == b
        l += a > b
        gained += a == 0 < b
        lost += b == 0 < a
    return dict(lower_cost=w, same_cost=t, higher_cost=l, new_optima=gained, lost_optima=lost)


def audit(root=ROOT):
    obs = observations(root)
    seeds = decode(verified(root, "model/seeds.json"))
    check(len(set(seeds["training"] + seeds["test"])) == 5608, "repeated seed")
    seen = set()
    train, ga, sa = validate_split(root, "train", obs["split"]["training"], seeds["training"], seen)
    test, gb, sb = validate_split(root, "test", obs["split"]["test"], seeds["test"], seen)
    check(ga.isdisjoint(gb) and (len(ga), len(gb)) == (174, 52), "group leakage")
    check((sa["minimum_sum"], sb["minimum_sum"]) == (551943, 176017), "minimum sums")
    predictions = lines(root, "results/predictions.jsonl")
    names = ("greedy", "learned", "regret")
    gaps = {k + suffix: [] for k in names for suffix in ("", "_swaps")}
    matches, changes = Counter(), Counter()
    fam = {g: [0, 0] for g in gb}
    near_one = nearest_optimal = 0
    for r, preds in zip(test, predictions, strict=True):
        a, optimum = r["costs"], r["minimum"]
        check(set(preds) == {"seed", "first", "second"} and type(preds["seed"]) is int
              and preds["seed"] == r["seed"], "prediction key")
        for p in (preds["first"], preds["second"]):
            cost(a, p)
        check(preds["first"] == preds["second"], "replicas differ")
        for k, p in zip(names, (greedy(a), preds["first"], regret(a)), strict=True):
            fixed, count = swaps(a, p)
            changes[k] += count
            for key, q in ((k, p), (k + "_swaps", fixed)):
                gaps[key].append(cost(a, q) - optimum)
                matches[key] += q == r["columns"]
        score = fam[family(r["seed"], r["index"])]
        score[0] += gaps["learned_swaps"][-1]
        score[1] += gaps["greedy_swaps"][-1]
        position = bisect_left(seeds["training"], r["seed"])
        neighbor = min(train[max(0, position-1):position+1],
                       key=lambda t: (abs(t["seed"] - r["seed"]), t["seed"]))
        near_one += abs(neighbor["seed"] - r["seed"]) == 1
        nearest_optimal += cost(a, neighbor["columns"]) == optimum
    scores = {k: metric(v) for k, v in gaps.items()}
    for key in ("greedy", "greedy_swaps", "learned", "learned_swaps"):
        check(scores[key] == obs["quality"][key], "archived metric mismatch: " + key)
    comparisons = {a + "_vs_" + b: paired(gaps[a], gaps[b]) for a, b in (
        ("learned", "greedy"), ("learned", "greedy_swaps"),
        ("learned_swaps", "greedy_swaps"), ("learned_swaps", "regret_swaps"))}
    return dict(experiment=obs["experiment"], train=sa, test=sb, overlap_families=0,
                distinct_matrices=len(seen), adjacent_training_seed=near_one,
                nearest_seed_optima=nearest_optimal, metrics=scores,
                canonical_matches=dict(matches), accepted_swaps=dict(changes), paired=comparisons,
                family_gap_learned_swaps_vs_greedy_swaps=dict(
                    lower_cost=sum(x < y for x, y in fam.values()),
                    same_cost=sum(x == y for x, y in fam.values()),
                    higher_cost=sum(x > y for x, y in fam.values())),
                equal_stored_predictions=len(predictions), weight_parameters=37681)


if __name__ == "__main__":
    print(json.dumps(audit(), ensure_ascii=True, indent=2, sort_keys=True, allow_nan=False))
