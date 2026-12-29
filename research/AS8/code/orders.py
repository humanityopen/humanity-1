"""AS8-01 | Exploratory two-order control on the already public test.
Copyright 2026 HumanityAI. SPDX-License-Identifier: Apache-2.0
No fitting or access to labels during solution selection.
"""
from pathlib import Path
import sys
import json
sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit import ROOT, decode, verified, lines, metric, paired
from reference import check, cost, matrix, swaps, greedy
from replay import predict, np


def cheaper(a, left, right):
    return min((left, right), key=lambda p: (cost(a, p), tuple(p)))


def candidates(rows, root=ROOT):
    """Keep row indices in their original coordinates during local improvement."""
    generated = {}
    learned = predict(rows, np.float64, root)
    for record, (normal, reverse) in zip(rows, learned, strict=True):
        seed = record["seed"]
        a = matrix(seed)
        ordinary = greedy(a)
        opposite = list(reversed(greedy(a[::-1])))
        cases = {}
        for name, left, right in [("greedy", ordinary, opposite), ("learned", normal, reverse)]:
            p, q = swaps(a, left)[0], swaps(a, right)[0]
            cases[name] = left
            cases[name + "_reverse"] = right
            cases[name + "_best"] = cheaper(a, left, right)
            cases[name + "_swaps"] = p
            cases[name + "_reverse_swaps"] = q
            cases[name + "_best_swaps"] = cheaper(a, p, q)
        generated[seed] = cases
    return generated


def experiment(root=ROOT):
    seeds = decode(verified(root, "model/seeds.json"))["test"]
    generated = candidates([dict(seed=s) for s in seeds], root)
    labels = lines(root, "data/test.jsonl")
    check(sorted(generated) == [r["seed"] for r in labels], "order experiment alignment")
    gaps = {k: [] for k in generated[seeds[0]]}
    for r in labels:
        a, selected = r["costs"], generated[r["seed"]]
        for k, p in selected.items():
            gaps[k].append(cost(a, p) - r["minimum"])
        for method in ("greedy", "learned"):
            for suffix in ("", "_swaps"):
                check(gaps[method+"_best"+suffix][-1] == min(
                    gaps[method+suffix][-1], gaps[method+"_reverse"+suffix][-1]),
                    "invalid selection")
    return dict(status="post_hoc_same_public_test", scoring_precision="float64",
                metrics={k: metric(v) for k, v in gaps.items()},
                learned_vs_greedy_two_orders_swaps=paired(gaps["learned_best_swaps"],
                                                           gaps["greedy_best_swaps"]),
                learned_second_start_vs_first_swaps=paired(gaps["learned_best_swaps"],
                                                            gaps["learned_swaps"]))


if __name__ == "__main__":
    print(json.dumps(experiment(), sort_keys=True, indent=2, allow_nan=False))
