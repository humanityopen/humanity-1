# Copyright 2026 HumanityAI
# SPDX-License-Identifier: Apache-2.0
"""Offline checks for the aggregate report, mathematical rules and data boundary."""
import base64
import collections
import copy
import functools
import itertools
import json
import random
import struct
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import independent as a
import semantic_replay_v3 as b
import semantic_test_v3
import verify
from inputs import AuditError, Assessment, LINES, REVISION, SHA256, SIZE
from inputs import inflate, parse_json, require, single_string


def refuses(fn):
    try:
        fn()
    except AuditError:
        return
    raise AuditError("Failure to reject a negative control")


def boundary_tests():
    # Build inert framing bytes, with no executable objects or external records.
    body = bytes([32]) * 300
    text = bytes([88]) + struct.pack("<I", len(body)) + body
    start = bytes([128, 4])
    tail = text + bytes([148, 46])
    prefix = bytes([149]) + struct.pack("<Q", len(tail))
    framed = start + prefix + tail
    for obj in (framed, start + tail):
        require(single_string(obj).encode() == body)
    packed = zlib.compress(framed)
    correct = base64.b64encode(packed).decode()
    require(inflate(correct, len(framed)) == framed)

    def decode(payload):
        return inflate(base64.b64encode(payload).decode())

    negative = [
        lambda: inflate(correct + "!"), lambda: inflate(correct[:-2]),
        lambda: inflate(correct, len(framed) - 1), lambda: inflate(correct, 0),
        lambda: decode(packed[:-1]), lambda: decode(packed + packed),
        lambda: decode(packed + bytes(3)), lambda: single_string(b""),
        lambda: single_string(framed + bytes(2)), lambda: single_string(framed[:-1]),
        lambda: single_string(start + bytes([93]) + tail),
        lambda: single_string(start + text + tail),
        lambda: single_string(start + bytes([149]) + struct.pack("<Q", 1) + tail),
        lambda: single_string(start + text + prefix + bytes([148, 46])),
        lambda: single_string(bytes([128, 3]) + tail),
        lambda: single_string(start + bytes([148]) + text + bytes([46])),
        lambda: single_string(tail),
        lambda: parse_json('{"a":1,"a":2}'),
        lambda: parse_json('{"a":NaN}'), lambda: parse_json('{"a":Infinity}'),
    ]
    for attempt in negative:
        refuses(attempt)
    return len(negative)


@functools.lru_cache(None)
def abstract_game(unseen, passes):
    if not unseen:
        return False
    if passes and not abstract_game(unseen, passes - 1):
        return True
    return any(not abstract_game(unseen[:i] + unseen[i + 1:], passes + count - 1)
               for i, count in enumerate(unseen))


def extensions():
    counts = collections.Counter()
    for n in range(1, 10):
        for game in itertools.combinations_with_replacement(range(1, 7), n):
            require(a.starts_win(game) == b.first_wins(n, sum(g & 1 for g in game))
                    == abstract_game(game, 0))
            counts["game_states_at_start"] += 1
    abstract_game.cache_clear()
    rng = random.Random(9417)
    for n in (8193, 10000, 17531):
        for pos in ([1] * n, list(range(1, n + 1)),
                    [rng.randrange(1, i + 1) for i in range(1, n + 1)]):
            order = []
            for i, k in enumerate(pos, 1):
                order.insert(k - 1, i)
            require(tuple(order) == b.inserted(pos) == a.place(pos))
            counts["long_insertions"] += 1
    for upper in (10**18 - 1, 10**18):
        require(set(a.solutions(upper)) == set(b.cube_pairs(upper)))
        counts["upper_bound_probes"] += 1
    for weight in (10**9, 10**9 + 1, (1 << 30) - 1):
        data = (2, 1, 1, 2, weight)
        for out in ((0, weight), (weight, 0)):
            left = a.restricted(data, out)
            require(left == b.restricted(data, out))
            require(left.reference_ok and left.state == "many")
            require(left.violations == int(weight > 10**9))
            counts["tie_and_bound_probes"] += 1
        # A satisfying but more expensive assignment must fail.
        larger = tuple(v | (1 << 30) for v in out)
        require(not a.restricted(data, larger).reference_ok)
        require(not b.restricted(data, larger).reference_ok)
        counts["nonminimal_rejections"] += 1
    # Positive solutions do not excuse a nonpositive reference satisfying the same identity.
    for scale in range(2, 6):
        x, y = 3 * scale, -4 * scale
        value = x**3 - y**3
        first = a.cubes((value,), (x, y))
        require(first == b.cubes((value,), (x, y)))
        require(first.state in ("one", "many") and first.signal == "equation_only")
        require(not first.reference_ok)
        counts["inadmissible_despite_solution"] += 1
    # Inert generated objects only. The two checkers must agree on each anomaly.
    for k in range(23, 30):
        bad = ((k**3,), (k, 0))
        v = a.cubes(*bad)
        require(v == b.cubes(*bad) and not v.reference_ok and v.signal == "equation_only")
        counts["positivity_rejections"] += 1
        data = (k,) + (1,) * (k - 1) + (k + 1,)
        out = tuple(range(k))
        require(a.insert(data, out) == b.insert(data, out))
        require(a.insert(data, out).violations == 1)
        counts["rank_rejections"] += 1
        game = (k,) + tuple(range(1, k + 1))
        incorrect = (int(a.starts_win(game[1:])),)
        require(a.game(game, incorrect) == b.game(game, incorrect))
        require(not a.game(game, incorrect).reference_ok)
        counts["winner_rejections"] += 1
    return dict(counts)


def bound_tests():
    attempts = 0
    for implementation in (a, b):
        for fn, invalid in (
            (implementation.insert, ((0,), (500001,), (3, 1, 2))),
            (implementation.restricted, ((0, 0), (200001, 0), (1, -1), (2, 100001),
                                         (2, 1, 1, 3, 1), (2, 1, 1, 2, -1), (2, 1, 1, 2, 2**30))),
            (implementation.cubes, ((0,), (10**18 + 1,))),
            (implementation.game, ((0,), (200001,), (1, 0), (1, 10**9 + 1))),
        ):
            for values in invalid:
                refuses(lambda: fn(values, ()))
                attempts += 1
    return attempts


def aggregate_tests():
    report = parse_json((HERE / "results.json").read_bytes())
    require(report["file_sha256"] == SHA256 and report["dataset_revision"] == REVISION)
    require(report["file_bytes"] == SIZE and report["file_rows"] == LINES)
    total = verify.summarize(report["by_task"])
    require(report["totals"] == total)
    require(report["pairs_agreeing"] == total["public"]["rows"] + total["private"]["rows"])
    key = "overlap"
    bad = copy.deepcopy(report["by_task"])
    bad["abc392_f"][key]["valid_private_only"] += 1
    refuses(lambda: verify.summarize(bad))
    bad = copy.deepcopy(report["by_task"])
    bad["abc397_d"]["private"]["wrong_in_domain"] += 1
    refuses(lambda: verify.summarize(bad))
    bad = copy.deepcopy(report["by_task"])
    bad["abc392_f"][key]["private_only_triplets"] += 1
    refuses(lambda: verify.summarize(bad))
    bad = copy.deepcopy(report["by_task"])
    bad["abc396_e"]["diagnostics"]["valid_under_extended_bound"] = bad["abc396_e"]["private"]["rows"] + 1
    refuses(lambda: verify.summarize(bad))
    ok = Assessment("one", True)
    err = Assessment("none", False)
    out = Assessment("undefined", False, 1)
    groups = {0: [("public", ok, 0), ("private", ok, 0)],
              1: [("private", err, 0), ("private", err, 0)],
              2: [("private", out, 1), ("private", out, 2)]}
    synthetic = verify.collapse(groups)
    require(synthetic["duplicate_groups"] == 3 and synthetic["occurrences_in_duplicate_groups"] == 6)
    require(synthetic["mixed_pairs"] == 1 and synthetic["private_only_pairs"] == 2)
    require(synthetic["private_copies_of_public"] == 1)
    require(synthetic["surplus_within_remaining_private"] == 2)
    require(synthetic["valid_private_only"] == 0)
    require(synthetic["excluded_inputs_in_duplicate_groups"] == 2)
    require(synthetic["wrong_references_in_duplicate_groups"] == 2)
    require(synthetic["duplicate_groups_with_different_reference_tokens"] == 1)
    return True


if __name__ == "__main__":
    print(json.dumps({
        "aggregate_checks_pass": aggregate_tests(),
        "rejected_containers": boundary_tests(),
        "rejected_bounds_or_sizes": bound_tests(),
        "enumeration": semantic_test_v3.suite(),
        "additional_checks": extensions(),
    }, sort_keys=True, indent=2))

