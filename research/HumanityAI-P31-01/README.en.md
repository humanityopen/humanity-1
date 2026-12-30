# P31 · Recounting transcription outcomes

HumanityAI · 30 December 2026 · [Italiano](README.md) · [Study](https://humanityopen.ai/en/ricerca/p31/) · [Licenses](NOTICE.md)

**The direction of the result depends on the unit of analysis.** In the main comparison, the preference and reinforcement branch answers 14 questions that the control misses and loses 8. Requiring every answer in a scenario to be correct gives 2 wins and 5 losses. This kit lets you reproduce both counts on the same cases.

## Run the checks

Extract the entire folder, keep LF line endings and run these commands from that folder. Python 3.9 or later and its standard library are enough. The program reads local files and writes to the console.

```sh
python3 -IBS verify.py
python3 -IBS verify.py --json
python3 -IBS verify.py --details
```

The first command checks the manifest, file digests, dimensions, pairing and counts. Errors produce a nonzero exit status. The second prints the recomputed [public JSON](https://humanityopen.ai/data/HumanityAI-P31-01.json), identical to [results.json](results.json) byte for byte. SHA-256 of the 30 December 2026 public edition

```text
3a0ef112101d63984a6937af9d1c8fbda95046d6603f160aba29371e253c1e06
```

The third reproduces [details.json](details.json) with field counts, histograms and 125 paired comparisons. Fixed declarations in [metadata.json](metadata.json) cover methods, definitions and internal record digests. The evaluation counts come from the three question tables. The scenario table and two results files are used only for comparison.

## Three studies with different units

**P31 and A31.** A specialised network with 31,730,176 parameters copies two counts and a stated percentage, including inconsistent figures. A separate program checks arithmetic. Every scenario has two variants in Italian and two in English. A perfect scenario requires 4 out of 4, including the end of each sequence.

| Stage or rule | Perfect scenarios out of 256 | Exact answers out of 1,024 |
|---|---:|---:|
| `rlvr` | 240 | 992 |
| `control` | 243 | 986 |
| `dpo` | 240 | 992 |
| `sft` | 239 | 978 |
| `sft_no_pre` | 0 | 2 |
| `etichette` | 256 | 1,024 |

The shared path starts with random weights (`init`), synthetic pretraining (`pre`) and supervised fine-tuning (`sft`). One branch continues with synthetic preferences (`dpo`) and verifiable rewards (`rlvr`). The other uses additional supervision (`sft2` and `control`). The two final stages apply 6 updates out of 32 planned attempts. From `dpo` to `rlvr`, 0 of 1,024 synthetic answers change. RLVR and the control both complete 238 scenarios and both miss 11. The exact test on the 7 discordant scenarios gives p = 0.453125. Both branches complete all 128 scenarios in a familiar format. Of the 128 scenarios in a new format, RLVR completes 112 and the control 115.

A31 compares `sft` with `sft_no_pre`. Both use the same vocabulary and 384 supervised updates. The first path includes 4,096 pretraining updates as well. It gains 239 scenarios and loses 0. The compute budgets differ and there is only one seed. The other rules take the first numbers with or without the header.

**P31.TR.** The 32 public excerpts were selected by hand. All 12 complete excerpts are consistent. The other 20 lack one field. This sample cannot measure detection of real errors. RLVR answers 7 excerpts correctly and the control answers 6, with one win and no losses. RLVR gets 0 of the 13 Italian excerpts and 7 of the 19 English excerpts right. Eleven of the 13 Italian excerpts lack a value. Language, source and structure vary together.

Of 20 incomplete cases, RLVR produces 11 readable, terminated answers and invents a value in 5. The remaining 9 are unscorable. The control produces 14 readable answers with 8 inventions. The `primi`, `ruoli` and `ricalcola` rules score 25, 32 and 15 out of 32, respectively. They were written after inspecting these excerpts. Recomputing a percentage can violate the transcription instruction.

**P36.** Each of 128 scenarios varies language, order and requested group. A perfect scenario requires 8 out of 8. This internal challenge uses different wording and two- or four-digit totals in place of P31’s three digits. Alongside the original supervised model (`sft`), the challenge compares 64 extra updates with an alternative in the passage (`hard`), an absent alternative (`easy`) or supervision on the preferred answers (`matched`).

| Method | Perfect scenarios out of 128 | Exact answers out of 1,024 | Visible totals correct out of 960 | Unscorable out of 960 |
|---|---:|---:|---:|---:|
| `hard` | 0 | 6 | 0 | 319 |
| `easy` | 0 | 8 | 0 | 412 |
| `matched` | 0 | 9 | 0 | 220 |
| `sft` | 0 | 8 | 0 | 224 |
| `primo` | 0 | 512 | 832 | 0 |
| `lettore` | 128 | 1,024 | 960 | 0 |

All exact answers by the networks come from the 64 cases where the total is missing. Each length has 480 visible totals. Strict scoring counts unscorable cases as misses. This design cannot isolate the cause of the failure. The `primo` rule selects the first group and `lettore` follows the field labels.

## Reading the files

| Table | Organisation |
|---|---|
| [p31.csv](data/p31.csv) | 11 methods × 1,024 questions. On RLVR rows only, `rlvr_changed` marks a change in text or termination relative to DPO. |
| [p31tr.csv](data/p31tr.csv) | 11 methods × 32 excerpts. `missing` marks a gap and `inconsistent` a complete but inconsistent excerpt. No individual source, location or identity of the missing field is given. |
| [p36.csv](data/p36.csv) | 6 methods × 1,024 questions. `large` marks the four-digit condition, including cases with a hidden total. |
| [scenarios.csv](data/scenarios.csv) | 3,584 rows. `perfect` equals 1 if all the method’s answers for that scenario are correct. |

The arbitrary `item` and `scenario` numbers are local to each study and shared across methods. `it` is 1 for Italian and 0 for English. `new_style` marks the new form. `ok` requires an exact match and end of sequence. `no_end` and `bad_form` can overlap. A field is scorable only when both are 0. `other` marks a full copy of the other group. `invented` indicates a number in place of a missing value in a readable answer.

For `n` (numerator), `d` (total) and `p` (percentage), `_missing` marks an expected gap, `_hit` a correct copy of a visible field, `_undue` an unwarranted abstention and `_other` an incorrect number equal to the other group’s value. In [details.json](details.json), `wrong_other` is a subset of `wrong`. Each missing field is counted as a preserved marker, an invention or an unscorable case.

## Paired differences

In `A_minus_B` the net difference is `won − lost`. Perfect scenarios use a two-sided exact sign test. For `m = won + lost`, sum binomial probabilities with p = ½ from 0 to the smaller discordant count and double the result, capped at 1. With no discordances the reported value is 1. The kit makes no statistical inference on correlated individual questions or the 32 handpicked excerpts.

P31 and A31 use an internal threshold of at least 8 net scenarios, p ≤ 0.05, no drop in either language and no increase in observed inventions. The P36 replication rule uses 4 net scenarios with the same constraints for `hard` versus `easy`. Preferring `hard` also requires passing that threshold against `matched` and completing more scenarios than `sft`. Remaining comparisons are descriptive with no multiplicity correction.

**Scope.** The kit checks reductions of binary outcomes. It excludes texts, answers, generated sequences, source identifiers and weights. It cannot rerun inference or establish the quality of the labels directly. Counting numbers found in the passage selected the preferred answer in 2,047 of 2,048 DPO training pairs, with one tie. This is a separate result reported by the study. The evaluation tables cannot reproduce it or establish whether the network used that rule. Replays in the same environment add no independent seeds or cases. These results establish no general model capability or external ranking.
