# What the audit measures

We examined a deliberately selected set of four tasks. Three arose from a prior review of possible grading problems. A [public report](https://github.com/LiveCodeBench/LiveCodeBench/issues/172) connected another task to one of them. We checked all public and private cases attached to the four task records in [one fixed release file](https://huggingface.co/datasets/livecodebench/code_generation_lite/tree/0fe84c3912ea0c4d4a78037083943e8f0c4dd505). The unit in the [main table](README.md) is a stored case occurrence. The file has 175 problem records.

## Decision rule

1. Check the input against the official task bounds. An input outside those bounds enters one category even when its reference also looks anomalous.
2. On admissible inputs, check each stored reference against the task's mathematical requirements. If the task has no feasible solution, check the required indication of impossibility.
3. For valid references, count cases with multiple solutions separately. Record whether a deterministic admissible solution differs from the reference. Both counts are subsets of the valid cases.

This gives **157 admissible occurrences** and **155 valid references on those inputs**. An alternative optimum can differ in values even after whitespace normalization. Such a difference demonstrates a limitation of single-reference equality. Its effect on a particular grading system depends on that system's behavior and on submitted solutions.

## Two implementations

[Check A](independent.py) and [check B](semantic_replay_v3.py) compute the classification separately. [verify.py](verify.py) requires agreement on the solution category, reference validity, number of violated constraints, difference from the selected witness and any diagnostic flag. It compares both checks at each index before aggregation. Both implementations come from HumanityAI, share a reader and rely on related mathematics. This is an internal cross-check. A shared error remains possible.

### Insertion · [abc392_f](https://atcoder.jp/contests/abc392/tasks/abc392_f?lang=en)

At step `i` the insertion rank must be between 1 and `i`. A works backwards and finds the required empty slot with a Fenwick tree. Undoing the last insertion leaves all earlier elements in their original relative order, so the slot is unique. B inserts in chronological order, using a list for this file and a block representation above 8,000 elements.

Two private inputs have **five illegal positions in total**. Their stored outputs also fail the permutation condition. The invalid positions already exclude the two inputs, so these cases contribute zero to the count of wrong references on legal inputs.

### Minimum sum · [abc396_e](https://atcoder.jp/contests/abc396/tasks/abc396_e?lang=en)

A uses a disjoint-set structure with XOR offsets. B propagates relative values from a vertex in each graph component. An inconsistent cycle rules out feasibility. Otherwise every solution differs from one fixed assignment by a common mask in each component. For a bit with `k` ones among `s` vertices, the two choices contribute either `k` or `s − k` units of that bit. Choosing the smaller contribution for each bit attains the global minimum. Equality leaves a free choice. Both checks prefer zero at the earliest vertex of a component on a tie, which selects the lexicographically smallest optimum. They also test feasibility and the sum of the stored vector directly.

Across 12 private inputs, **19,171 weights** exceed the official maximum of one billion. A separate diagnostic admits weights up to the largest unsigned 30-bit integer. Under that hypothetical extension all 12 references pass and six cases admit more than one optimum. All 12 remain outside the main domain. Among the 28 legal private cases, **eight** admit several optima and have a stored reference different from the selected optimum.

### Positive integer solutions · [abc397_d](https://atcoder.jp/contests/abc397/tasks/abc397_d?lang=en)

Both checks enumerate positive divisors `d` of the given integer `N` with `d = x − y` and `d³ < N` for positive `y`. A checks the integer discriminant `12(N/d) − 3d²` of the quadratic in `y`. Its search also examines the equality boundary and rejects it by positivity. B solves `4N = d(3h² + d²)` with `h = x + y`. It checks divisibility, a perfect square, parity and positivity. Both use integer arithmetic throughout and verify reconstructed solutions exactly.

One private reference satisfies the numerical identity while violating strict positivity. Neither enumeration finds an admissible pair for that input. This is a wrong reference on a legal input.

### Optimal play · [arc192_b](https://atcoder.jp/contests/arc192/tasks/arc192_b?lang=en)

The [official editorial](https://atcoder.jp/contests/arc192/editorial/12199?lang=en) gives a parity argument with special cases for small numbers of piles. A applies the small cases and parity of the sum. B counts odd piles and checks the exceptional first-move situation separately. For testing we also evaluated small states by minimax with explicit visit history, then used a larger state space in which moves on previously visited piles share a single remaining-move count.

One private reference uses a legal player label but selects the wrong winner. Letter case cannot explain this mismatch.

## Repeated inputs

An exact match requires the same task and the same decoded input string, including whitespace. We also verified that comparing integer sequences creates no extra matches here. We give public occurrences precedence for accounting. A private-only group of size `k` contributes `k − 1` surplus occurrences. The original cases remain in the main table.

| Task | Mixed pairs | Private-only pairs | Private-only triplets | Distinct private-only inputs | Of those, valid | Of those, valid with multiple optima |
|---|---:|---:|---:|---:|---:|---:|
| abc392_f | 2 | 0 | 1 | 36 | 34 | 0 |
| abc396_e | 0 | 2 | 0 | 38 | 26 | 8 |
| abc397_d | 3 | 0 | 0 | 37 | 36 | 0 |
| arc192_b | 3 | 0 | 0 | 37 | 36 | 0 |
| **Total** | **8** | **2** | **1** | **148** | **132** | **8** |

There are **11 repeated groups containing 23 occurrences**. Eight mixed pairs account for eight private copies. Two private-only pairs and one private-only triplet account for four more surplus occurrences. This leaves 148 distinct private-only inputs plus 11 public inputs, or **159 distinct inputs**. All repeated groups have consistent reference tokens after whitespace normalization and case folding of player labels. No repeated group contains an input violation or a wrong reference. Repetition measures redundancy. It provides no evidence of training contamination by itself.

## Reader, tests and limits

[inputs.py](inputs.py) checks file size and SHA-256 before parsing and checks the hash again on the selection pass. It requires the four task IDs, expected field types, input structure, case counts and output shape found in this snapshot. Numerical checks use integers. The game labels come from the release metadata and are compared without regard to case. The reader stops on an unsupported record structure. Its purpose is to check this exact artifact.

For encoded case lists, the reader checks canonical Base64 and one complete zlib stream with a 64 MiB ceiling on the expanded representation per list. It accepts a single string encoded by a narrow sequence of opcodes read with `pickletools.genops`. No object is unpickled. The JSON reader rejects duplicate keys, non-finite numbers and floats.

[Self-tests](test_verify.py) include [small exhaustive checks](semantic_test_v3.py) on 5,913 permutations, 6,574 bounded graph configurations, 20,000 positive integer differences and 209 starting game configurations. Additional tests cover a larger game representation, long insertions, nonminimal assignments, bound violations, disallowed pairs, altered totals and malformed containers. Both normal and optimized Python use explicit checks. Generated controls validate the implementations on those ranges. Recomputing the complete [aggregate report](results.json) requires the pinned external file.

This design cannot establish how the benchmark authors generated each case, how another release or an official judge behaves, what any model would score, or how prevalent any issue is beyond the selection. We report the observed file contents in aggregate and make no claim of discovery priority.

## Earlier public work

- **27 August 2026** · [GVS5H submission history](https://arxiv.org/abs/2608.26480). The [21 September revision, page 13](https://arxiv.org/pdf/2608.26480v2#page=13), discusses the check for `abc396_e`. See also the [authors' copy](https://research.persisgpt.com/gvs5h/paper/paper_latest.pdf#page=13).
- **10 November 2026** · [Dataset discussion 15](https://huggingface.co/datasets/livecodebench/code_generation_lite/discussions/15) reported the game issue. A **5 December** follow-up also mentions insertion.
- **2 December 2026** · [LiveCodeBench issue 172](https://github.com/LiveCodeBench/LiveCodeBench/issues/172) linked the game and positive-integer tasks.
- **5 December 2026** · [Dataset discussion 16](https://huggingface.co/datasets/livecodebench/code_generation_lite/discussions/16) discussed the game and insertion tasks.
- **11 December 2026** · [Simone Research's audit](https://simoneresearch.com/blog/auditing-livecodebench/) examined grading issues more broadly.

These reports motivate rechecking. The counts above come from our two implementations on the pinned artifact. We do not attribute every diagnostic or count here to the earlier publications.
