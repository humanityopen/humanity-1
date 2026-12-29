"""AS8-01 | Inspect the binary weights with a separate NumPy implementation.
Copyright 2026 HumanityAI. SPDX-License-Identifier: Apache-2.0
No PyTorch import. Scores are computed from costs alone, never from result labels.
"""
import json
import math
import os
from pathlib import Path
import sys
for variable in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[variable] = "1"

import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit import ROOT, lines, read_weights, metric, paired
from reference import R, check, cost, matrix, swaps


def restore(root, precision):
    layout, values, _ = read_weights(root)
    result = {}
    position = 0
    for name, shape in layout:
        size = math.prod(shape)
        block = np.frombuffer(values, dtype="<f4", count=size, offset=position)
        result[name] = block.reshape(shape).astype(precision)
        position += 4 * size
    return result


def score(costs, w, dtype):
    """Independent feature and forward implementation on [batch,row,column,feature]."""
    x = np.asarray(costs, dtype=dtype) / dtype(97)
    row = np.sort(x, axis=2)
    column = np.sort(x, axis=1)
    r, c = row[:, :, 0:1], column[:, 0:1, :]
    features = np.stack((x, x-r, x-c, x-x.mean(axis=2, keepdims=True),
                         x-x.mean(axis=1, keepdims=True),
                         x-row[:, :, 1:2], x-column[:, 1:2, :], x-r-c), axis=-1)

    def linear(z, name):
        return z @ w[name + ".weight"].T + w[name + ".bias"]

    def silu(z):
        return z / (1 + np.exp(-z))

    h = silu(linear(features, "inp"))
    for i in range(3):
        prefix = f"stack.{i}."
        part = np.concatenate((
            h, np.broadcast_to(h.mean(axis=2, keepdims=True), h.shape),
            np.broadcast_to(h.mean(axis=1, keepdims=True), h.shape)
        ), axis=-1)
        h = h + linear(silu(linear(part, prefix + "0")), prefix + "2")
    logits = linear(h, "out")[..., 0]
    check(logits.shape == x.shape and np.isfinite(logits).all(), "invalid logits")
    return logits


def choose(logits, order=R):
    selected, free = [-1] * 8, list(R)
    for i in order:
        column = min(free, key=lambda j: (-float(logits[i, j]), j))
        selected[i] = column
        free.remove(column)
    return selected


def predict(rows, dtype, root=ROOT):
    weights = restore(root, dtype)
    for start in range(0, len(rows), 32):
        batch = rows[start:start+32]
        costs = [matrix(r["seed"]) for r in batch]
        for logits in score(costs, weights, dtype):
            yield choose(logits), choose(logits, range(7, -1, -1))


def evaluate(root=ROOT):
    # The complete forward pass uses seeds alone. Public target labels are opened afterwards.
    preds = lines(root, "results/predictions.jsonl")
    check(len(preds) == 1352, "prediction count")
    inputs = [{"seed": p["seed"]} for p in preds]
    fp32 = list(predict(inputs, np.float32, root))
    fp64 = list(predict(inputs, np.float64, root))
    dataset = lines(root, "data/test.jsonl")
    matches = [0, 0]
    gaps = {k: [] for k in ("stored", "stored_swaps", "reverse", "reverse_swaps")}
    for d, pred, f, g in zip(dataset, preds, fp32, fp64, strict=True):
        check(d["seed"] == pred["seed"] and pred["first"] == pred["second"], "trial mismatch")
        matches[0] += f[0] == pred["first"]
        matches[1] += g[0] == pred["first"]
        a = d["costs"]
        for key, p in (("stored", pred["first"]), ("reverse", g[1])):
            improved, _ = swaps(a, p)
            gaps[key].append(cost(a, p) - d["minimum"])
            gaps[key+"_swaps"].append(cost(a, improved) - d["minimum"])
    outcome = dict(rows=len(preds), choices_equal_to_archive_f32=matches[0],
                   choices_equal_to_archive_f64=matches[1],
                   reverse_order_same_permutation_f64=sum(a == b for a, b in fp64),
                   reverse_order_f32_vs_f64=sum(a[1] == b[1] for a, b in zip(fp32, fp64)),
                   reverse_vs_stored_after_swaps=paired(gaps["reverse_swaps"], gaps["stored_swaps"]),
                   metrics={k: metric(v) for k, v in gaps.items()})
    return outcome


if __name__ == "__main__":
    report = evaluate()
    print(json.dumps(report, ensure_ascii=True, indent=2, sort_keys=True, allow_nan=False))
    if min(report["choices_equal_to_archive_f32"], report["choices_equal_to_archive_f64"]) != 1352:
        raise SystemExit("Local choices differ. Retain the report and compare environments.")
