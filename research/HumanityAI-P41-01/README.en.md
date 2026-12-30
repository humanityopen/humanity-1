# HumanityAI-P41-01

[Italiano](README.md) · HumanityAI · 30 December 2026 · First P41 seed · [Licenses](NOTICE.md)

## Choosing the right numbers before calling a calculator

**On 40 documents, preference optimization followed by reinforcement learning succeeded on 21. Continued supervision succeeded on 22.** Both paths succeeded on 21 documents and failed on 18. The one disagreement favored supervision. A rule that sorted two integers succeeded on all 40. The most useful finding is how much the structure of the passages simplified the task.

[Numerical results](results.json) · [Ten aggregate tables](data/) · [Verifier](verify.py) · [Tests](test_verify.py)

### Run the checks offline

From this directory, use Python 3.10 or later with the standard library only.

```bash
python3 -IBS verify.py
python3 -IBS verify.py --json
python3 -IBS test_verify.py
```

The first command checks the [digests of public files](SHA256SUMS), recomputes frequencies, comparisons, decision criteria and average work times, then compares its output byte for byte with `results.json`. The second prints the results. The third also tests inconsistent artificial counts and boundary cases. `OK` means the arithmetic is consistent. Public inputs are already aggregated. Checking individual labels or rerunning inference and training would require material excluded from this release.

## 1 · What counts as a success

The decoder receives three separate instructions per passage. **E** asks it to extract two counts and the stated percentage, preserving any missing percentage. **C** asks it to compute the percentage unaided, rounded to one decimal place with ties rounded up. **D** asks for an explicit calculator call with the correct operands in the required order. Exact success also requires the specified format and a completed response.

The primary measure **ED** requires both E and D to be exact on the same passage. ECD requires all three. Delegation earns no credit for C. A calculator can faithfully execute an operation on the wrong numbers.

The project's causal decoder has 31,730,176 parameters and was initialized from scratch in an earlier phase. `origin` denotes the already trained state entering P41. Both paths start from that state. This analysis covers only the initial seed 30122315 and the original evaluation window. Free greedy generation used up to 108 input tokens and 19 output tokens including termination. The local verifier never runs the decoder.

## 2 · P41.TR, transfer to genuine passages

There was one short passage per document, 20 in Italian and 20 in English. Each contains exactly two integers after any percentage is removed. The `sort` rule puts those integers in ascending order. For C it has exact arithmetic. The `first` rule keeps them in reading order. Both know the task format.

| State or rule | E | C | D | ED / 40 | ECD | ED Italian | ED English |
|---|---:|---:|---:|---:|---:|---:|---:|
| Starting state | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| Shared supervision, `sft` | 23 | 7 | 26 | 22 | 4 | 11 | 11 |
| Synthetic preferences, `dpo` | 19 | 3 | 26 | 19 | 3 | 11 | 8 |
| After DPO and reinforcement, `rlvr` | 21 | 3 | 26 | **21** | 3 | 11 | 10 |
| Further supervision, `sft2` | 23 | 6 | 26 | 22 | 4 | 11 | 11 |
| Final supervised control, `control` | 23 | 6 | 26 | **22** | 4 | 11 | 11 |
| Reading order, `first` | 29 | 29 | 29 | 29 | 29 | 15 | 14 |
| Two sorted integers, `sort` | 40 | 40 | 40 | 40 | 40 | 20 | 20 |

**Original primary decision.** DPO plus RLVR had to gain at least 4 net documents over the final control on at least 32 documents with at least 8 per language, with a two-sided exact p ≤ 0.05, no loss in either language and no increase in observable additions, parsing errors or missing terminations in E. The net result is −1 document or −2.5 percentage points, with p = 1. The change is zero in Italian and −1 in English. There are 3 unparseable extractions versus 2. Both final states terminate all extractions. **The path fails the advancement criterion.** A single disagreement leaves considerable uncertainty about the true difference between the paths.

Shared supervision gains 22 documents with no losses over the starting state. It clears the 10-point improvement requirement with no language regression, but reaches 55% against a 70% threshold. The starting state had yet to learn two of the actions. Some of the improvement may reflect learning the instructions.

**Sensitivity checks.** Among 24 passages with no stated percentage, neither final state visibly adds a number in readable extractions. Unparseable outputs leave conservative ranges of 0–3 for RLVR and 0–2 for the control. These are count bounds. Leaving out each of six source groups in turn yields five net differences of −1 and one of zero.

A later check found **21 of the 40 numerical pairs** in P41 adaptation data. Extending the search to the two earlier phases examined brings the count to 26. Both final states score 10/19 and 7/14 on the respective remaining subsets. Repeated pairs limit numerical novelty. Recurrence alone cannot establish text memorization. Readers can check the subtractions and scores from the tables. The underlying data search is outside this package.

## 3 · P41.SY, adding a third integer

There are 128 synthetic scenarios in two languages. Each language version appears without a card number (`SY0`) and with an explicitly labeled card number (`SY1`) that plays no role in the ratio. Each condition has 256 passages. Three tasks, two languages and two conditions give twelve linked outcomes per scenario.

| Method | ED plain → tagged | C plain → tagged | Front tag / 128 | Back tag / 128 | Scenarios with 12/12 / 128 |
|---|---:|---:|---:|---:|---:|
| Shared supervision | 250 → 152 | 81 → 51 | 36 | 116 | 13 |
| DPO plus RLVR | 248 → 146 | 67 → 44 | 35 | 111 | 8 |
| Final control | 250 → 152 | 86 → 53 | 35 | 117 | 13 |
| Requires exactly two integers, `strict2` | 256 → 0 | 256 → 0 | 0 | 0 | 0 |
| Removes the tag before sorting, `strip` | 256 → 256 | 256 → 256 | 128 | 128 | 128 |

**Paired analysis added for this release.** Adding the tag loses 105 ED successes for RLVR and gains 3. In the 64 scenarios receiving a front tag, ED falls from 127 to 35 across 128 language versions. In the 64 receiving a back tag it falls from 121 to 111. Grouping both languages within each scenario yields 63 and 8 declines respectively.

The two placement groups contain different scenarios. The gap between 35 and 111 **cannot** measure moving the same tag on the same 128 texts. The matched contrast concerns the presence of the tag within each language version. This is a synthetic diagnostic.

## 4 · P44.A and P44.B, changing the relation while keeping numbers fixed

A contains three plausible counts. B contains four and adds an ordinal reference. Each base card varies the requested ratio, language, direction of the sentence and legend order. Within a family of variants, numbers and their order remain fixed while the relationship between labels changes. A contains 36 cards with 24 passages each. B contains 24 cards with 48 each. Style and numerical range also differ from P41. No single factor explains the entire gap from P41 on this evidence.

| ED | A / 864 | B / 1,152 |
|---|---:|---:|
| Shared supervision | 11 | 5 |
| DPO | 28 | 14 |
| DPO plus RLVR | **28** | **14** |
| Final control | 21 | 6 |
| Sort the first two integers, `sort` | 288 | 192 |
| Rule written for the grammar, `grammar` | 864 | 1,152 |

A uses `sort` as its reference comparison. RLVR loses to that rule on all 36 cards in A and all 24 in B. B is a separate stress test. The grammar rule checks that the construction is solvable.

| RLVR versus control | Passage gains / losses | Better / tied / worse cards | Exact p by card |
|---|---:|---:|---:|
| A | 13 / 6 | 9 / 22 / 5 | 0.424 |
| B | 12 / 4 | 6 / 15 / 3 | 0.508 |

**A delegation marker can be misleading.** In A, RLVR produces the marker in 855 responses. A calculator could execute 235 of them. Only 51 calls are exact. In B the corresponding counts are 1,147, 366 and 38. The delegation response remains identical across 281 of 288 families in A and 155 of 192 in B even though the required ratio changes. RLVR solves every delegation in zero families. The supervised control gets 64 and 44 individual delegations right. A higher joint ED count can therefore coexist with fewer correct delegations overall.

## 5 · Training paths and work times for the first seed

Shared supervised fine-tuning uses 8,192 synthetic passages, three actions and three passes. Direct preference optimization (DPO) uses rule-generated preferences over 3,072 pairs for two passes. Reinforcement learning with verifiable rewards (RLVR) rewards fully correct, terminated sequences, with four samples for each of 768 instructions. The comparison uses no human preferences. `sft2` and `control` continue supervision on the corresponding correct answers and the same eligible batches.

| Stage | Applied updates | Mean work seconds |
|---|---:|---:|
| `sft` | 576 | 187.07 |
| `dpo` | 96 | 42.69 |
| `rlvr` | 45 | 47.23 |
| `sft2` | 96 | 13.60 |
| `control` | 45 | 2.41 |

Only 119 of 768 instructions yield both successes and errors among the four samples. Three of 48 batches have no usable reward difference. Each full path applies 717 updates. Timed stage work after the shared phase is 5.62 times that of the control. Including the shared phase gives a ratio of 1.36. The measurements average two same-seed runs on a single GPU. They cannot establish total session duration, monetary cost or robustness to a different seed.

## 6 · Reading the evidence

- [ECD profiles](data/patterns.csv). Each `n` column with three bits counts passages in E, C, D order. ED adds `n101` and `n111`. `no_eos` counts unterminated requests across all three tasks. [TR checks](data/quality.csv) and [source omissions](data/leaveout.csv) preserve only margins.
- [Paired ED tables](data/paired.csv). Net gain is `left_only` minus `right_only`. [Card differences](data/cards.csv) groups cards by net change. The two-sided sign test doubles the smaller binomial tail on discordant units, capped at 1. Units are documents in TR and cards in P44. With no discordance the value is undefined. Additional p-values are descriptive and unadjusted for multiple comparisons.
- [SY changes](data/sy_changes.csv) uses the tagged version on the left. The last five columns count scenarios by the net change across both languages. [SY completion](data/sy_complete.csv) requires six correct responses per condition. [P44 delegation](data/delegation.csv) reports families with exactly 0–6 correct calls, markers, correct operands, operands outside the passage and executable calls. These indicators partly overlap.
- [Work times](data/costs.csv) includes rounded microseconds and the number of parameters changed from the parent state. [Rewards](data/rewards.csv) groups batches by the number of instructions with mixed outcomes. `r0`–`r4` count instructions by number of correct samples. Fractions in `results.json` are exact for the published numbers.
- Other rules test reading order, the last two numbers, extremes, smallest distance, nearest stated rate or order of mention. `copy` copies even for C, `recompute` recalculates even for E and `ignore` ignores the change of action. The rules know the format and can use exact arithmetic.

This material allows readers to challenge the arithmetic behind the conclusions. Individual labels, provenance of the series, observed times and generation fidelity remain laboratory reports. Synthetic checks do not change the TR decision. This experiment provides no measure of general conversation, autonomous discovery or external leaderboard standing.
