# Copyright 2026 HumanityAI
# SPDX-License-Identifier: Apache-2.0
"""Reproduce the aggregate counts from a local copy. No network access."""
import collections
import itertools
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import independent
import inputs
import semantic_replay_v3
from inputs import require

COUNTS = (
    "rows", "out_of_domain", "wrong_in_domain", "valid",
    "valid_multiple", "valid_alternative_witness",
)
OVERLAP = (
    "private_copies_of_public", "surplus_within_remaining_private",
    "duplicate_groups", "occurrences_in_duplicate_groups",
    "mixed_pairs", "private_only_pairs", "private_only_triplets",
    "distinct_inputs", "distinct_private_only", "valid_private_only",
    "valid_multiple_private_only", "excluded_inputs_in_duplicate_groups",
    "wrong_references_in_duplicate_groups", "duplicate_groups_with_different_reference_tokens",
)


def empty(keys):
    return {key: 0 for key in keys}


def paired(task, labels, case):
    values, answer = inputs.fields(task, labels, case)
    first = independent.CHECK[task](values, answer)
    second = semantic_replay_v3.CHECK[task](values, answer)
    require(first == second, "Semantic checks disagree")
    require(first.state in ("undefined", "one", "many", "none"))
    require(not first.differs or (first.state == "many" and first.reference_ok))
    require(first.state != "undefined" or first.violations > 0)
    return first


def count(task, value, counts, details):
    counts["rows"] += 1
    if value.violations:
        counts["out_of_domain"] += 1
        if task == "abc392_f":
            details["invalid_positions"] += value.violations
            details["excluded_nonpermutations"] += value.signal == "not_a_permutation"
        elif task == "abc396_e":
            details["invalid_weights"] += value.violations
            details["valid_under_extended_bound"] += value.reference_ok
            details["multiple_under_extended_bound"] += value.state == "many"
        else:
            require(False, "Unexpected input violation")
    elif not value.reference_ok:
        counts["wrong_in_domain"] += 1
        if value.signal == "equation_only":
            details["equation_holds_but_positivity_fails"] += 1
            details["no_admissible_pair"] += value.state == "none"
        if value.signal == "winner_mismatch":
            details["legal_label_wrong_winner"] += 1
    else:
        counts["valid"] += 1
        counts["valid_multiple"] += value.state == "many"
        counts["valid_alternative_witness"] += value.differs


def collapse(groups):
    """Deduplicate by exact input within one task. Public takes precedence."""
    out = empty(OVERLAP)
    out["distinct_inputs"] = len(groups)
    for occurrences in groups.values():
        size = len(occurrences)
        private = sum(pool == "private" for pool, _, _ in occurrences)
        if size > 1:
            out["duplicate_groups"] += 1
            out["occurrences_in_duplicate_groups"] += size
            out["mixed_pairs"] += size == 2 and private == 1
            out["private_only_pairs"] += size == private == 2
            out["private_only_triplets"] += size == private == 3
            out["excluded_inputs_in_duplicate_groups"] += sum(bool(r.violations) for _, r, _ in occurrences)
            out["wrong_references_in_duplicate_groups"] += sum(
                not r.violations and not r.reference_ok for _, r, _ in occurrences
            )
            out["duplicate_groups_with_different_reference_tokens"] += (
                len({tokens for _, _, tokens in occurrences}) > 1
            )
        if private < size:
            out["private_copies_of_public"] += private
        else:
            out["surplus_within_remaining_private"] += private - 1
            out["distinct_private_only"] += 1
            valid = all(not v.violations and v.reference_ok for _, v, _ in occurrences)
            out["valid_private_only"] += valid
            out["valid_multiple_private_only"] += valid and occurrences[0][1].state == "many"
    return out


def checks(row):
    for key in ("public", "private"):
        part = row[key]
        require(set(part) == set(COUNTS) and all(type(v) is int and v >= 0 for v in part.values()))
        require(part["rows"] == part["out_of_domain"] + part["wrong_in_domain"] + part["valid"])
        require(part["valid_alternative_witness"] <= part["valid_multiple"] <= part["valid"])
    over = row["overlap"]
    require(set(over) == set(OVERLAP) and all(type(v) is int and v >= 0 for v in over.values()))
    require(over["occurrences_in_duplicate_groups"] - over["duplicate_groups"] ==
            over["private_copies_of_public"] + over["surplus_within_remaining_private"])
    require(over["duplicate_groups"] ==
            over["mixed_pairs"] + over["private_only_pairs"] + over["private_only_triplets"])
    require(over["mixed_pairs"] == over["private_copies_of_public"])
    require(over["surplus_within_remaining_private"] ==
            over["private_only_pairs"] + 2 * over["private_only_triplets"])
    require(over["excluded_inputs_in_duplicate_groups"] + over["wrong_references_in_duplicate_groups"]
            <= over["occurrences_in_duplicate_groups"])
    require(over["duplicate_groups_with_different_reference_tokens"] <= over["duplicate_groups"])
    require(over["private_copies_of_public"] + over["surplus_within_remaining_private"]
            + over["distinct_private_only"] == row["private"]["rows"])
    require(over["distinct_inputs"] == over["distinct_private_only"] + row["public"]["rows"])
    require(over["valid_multiple_private_only"] <= over["valid_private_only"]
            <= over["distinct_private_only"])
    require(over["valid_private_only"] <= row["private"]["valid"])
    require(over["valid_multiple_private_only"] <= row["private"]["valid_multiple"])
    if not (over["excluded_inputs_in_duplicate_groups"] or over["wrong_references_in_duplicate_groups"]):
        require(over["valid_private_only"] + row["private"]["out_of_domain"]
                + row["private"]["wrong_in_domain"] == over["distinct_private_only"])


def check_details(task, row):
    """Consistency checks specific to the diagnostics reported on the pinned artifact."""
    require(set(row) == {"public", "private", "diagnostics", "overlap"})
    details = row["diagnostics"]
    require(all(type(v) is int and v >= 0 for v in details.values()))
    excluded = row["public"]["out_of_domain"] + row["private"]["out_of_domain"]
    wrong = row["public"]["wrong_in_domain"] + row["private"]["wrong_in_domain"]
    if task == "abc392_f":
        require(set(details) == {"invalid_positions", "excluded_nonpermutations"})
        require(details["excluded_nonpermutations"] <= excluded <= details["invalid_positions"])
    elif task == "abc396_e":
        require(set(details) == {"invalid_weights", "valid_under_extended_bound",
                                 "multiple_under_extended_bound"})
        require(details["valid_under_extended_bound"] <= excluded <= details["invalid_weights"])
        require(details["multiple_under_extended_bound"] <= excluded)
    elif task == "abc397_d":
        require(set(details) == {"equation_holds_but_positivity_fails", "no_admissible_pair"})
        require(details["no_admissible_pair"] <= details["equation_holds_but_positivity_fails"] <= wrong)
    elif task == "arc192_b":
        require(set(details) == {"legal_label_wrong_winner"})
        require(details["legal_label_wrong_winner"] == wrong)


def summarize(rows):
    require(set(rows) == set(inputs.TASKS))
    total = {}
    for key, columns in (("public", COUNTS), ("private", COUNTS), ("overlap", OVERLAP)):
        total[key] = {field: sum(r[key][field] for r in rows.values()) for field in columns}
    for task, row in rows.items():
        checks(row)
        check_details(task, row)
        require(row["public"]["rows"] == inputs.PUBLIC_COUNTS[task] and row["private"]["rows"] == 40)
    checks(total)
    return total


def measure(path, reverse=False):
    by_task = {}
    compared = 0
    for task, pools in itertools.groupby(inputs.groups(path, reverse), key=lambda row: row[0]):
        row = {}
        details = collections.Counter()
        seen = collections.defaultdict(list)
        for _, pool, labels, group in pools:
            require(pool not in row)
            row[pool] = empty(COUNTS)
            order = range(len(group) - 1, -1, -1) if reverse else range(len(group))
            for index in order:
                item = group[index]
                # Compute both verdicts at this exact task, split and index before counting it.
                value = paired(task, labels, item)
                count(task, value, row[pool], details)
                compared += 1
                tokens = " ".join(item["output"].split())
                if task == "arc192_b":
                    tokens = tokens.lower()
                seen[item["input"]].append((pool, value, tokens))
        # No extra duplicates after input whitespace and integer normalization on this snapshot.
        require(len({inputs.numbers(s) for s in seen}) == len(seen))
        row["overlap"] = collapse(seen)
        row["diagnostics"] = dict(details)
        by_task[task] = row
        del seen
    totals = summarize(by_task)
    require(compared == totals["public"]["rows"] + totals["private"]["rows"])
    return {
        "dataset_revision": inputs.REVISION,
        "file_sha256": inputs.SHA256,
        "file_bytes": inputs.SIZE,
        "file_rows": inputs.LINES,
        "pairs_agreeing": compared,
        "by_task": by_task,
        "totals": totals,
    }


def main(args):
    reverse = len(args) == 2 and args[0] == "--reverse"
    if not (reverse or len(args) == 1):
        raise inputs.AuditError("Supply the local snapshot")
    return measure(Path(args[-1]), reverse)


if __name__ == "__main__":
    try:
        report = main(sys.argv[1:])
    except Exception:
        sys.exit("Audit stopped. Check the snapshot, its format and agreement between both checks.")
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))

