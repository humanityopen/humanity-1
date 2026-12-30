# HumanityAI · Humanity 2 8B · recount kit

[Italiano](README.md) · H2-8B-01 · 30 December 2026 · Collective author HumanityAI

**The preference and reinforcement branch solved fewer cases than the supervised control in both experiments.** Both descriptive intervals include zero. The final branches tie on paired tasks derived from NOAA data. None of the eight R30 checkpoints beats both transfer thresholds.

| Task and unit | Candidate | Supervision only | Gains / losses | Gap in percentage points | 95% interval |
|---|---:|---:|---:|---:|---|
| L22, complete ledgers | 11/64 | 16/64 | 5 / 10 | −7.8125 | −20.3125 to +3.125 |
| R30, exact answers | 48/160 | 53/160 | 2 / 7 | −3.125 | −7.24 to +1.56 |
| R30 on NOAA cards, complete pairs | 11/48 | 11/48 | 2 / 2 | 0 | not specified |

## Recalculate

Unzip the archive. From the directory containing `verify.py`, use CPython 3.9 or later. Run the first command for a summary or the second for the full results.

```sh
python3 -IBS verify.py
python3 -IBS verify.py --json
```

The verifier was tested on CPython 3.9.6 and 3.13.15. Only the extracted files and the Python standard library are required. The program works offline without a GPU or account and writes to the terminal only. It checks the hashes in `SHA256SUMS`, validates the tables, computes the results from four CSV files and compares its output byte for byte with [results.json](results.json). Experiment outcomes marked `False` in the summary mean that the research criteria failed. In the JSON, `technical_eligibility_recomputed` indicates only whether the technical eligibility check was also rerun. A verifier error exits with a nonzero status.

**Scope.** Readers can verify counts and comparisons conditional on the indicators supplied by HumanityAI. The archive excludes prompts, answer keys, generations, original identifiers, weights and human evaluation records. It cannot establish individual grading decisions against unseen text, rerun inference, verify training updates or authenticate the source of the measurements. Checksums test consistency with a reference copy. Verifying provenance requires an independent trusted source for the external checksum.

## Models and stages

The studies used [Qwen3-8B at a fixed revision](https://huggingface.co/Qwen/Qwen3-8B/tree/b968826d9c46dd6066d109eabc6255188de91218), in BF16 on NVIDIA L4. Generation was greedy, in separate contexts, without tools or explicit reasoning. Each item contributes once per checkpoint. Repetition with a fixed seed checks technical stability and does not increase sample size. There are 4,960 checkpoint outcomes for 672 requests across the three sets. Many requests are related. Scores must stay separate.

- **L22.** `qwen` is the original model. `k1` adds the first rank-64 Humanity 2 DoRA adapter trained on Kaggle. After shared supervised fine-tuning, `sft`, one branch uses synthetic preferences in `dpo` and verifiable rewards in `rlvr`. The other continues supervised training in `sft2` and `control`. Each branch has 39 updates, 16 + 16 + 7, including the shared stage. The primary contrast is `rlvr_vs_control`.
- **R30.** `base` is the original Qwen3-8B. Training starts with new rank-8 LoRA matrices. After `sft`, the candidate follows `dpo`, `rlvr` and `rlhf`. The control follows `sft2`, `sft3` and `control`. Both branches have 65 updates, 24 + 24 + 6 + 11. Matching updates does not guarantee equal computing cost. The primary contrast is `rlhf_vs_control`, including on the NOAA cards.
- **Diagnostic only.** The `rlhf` stage uses a learned reward with [Skywork-Reward-V2-Qwen3-0.6B](https://huggingface.co/Skywork/Skywork-Reward-V2-Qwen3-0.6B). The evaluator missed the pre-set criterion against a preference for shorter answers. There were no direct user votes on the policy outputs. This kit does not rerun technical eligibility checks on the evaluator.

## Units of analysis

**L22.** Two languages and two variants form a quartet. In the main `core` split, all four answers must be exact and terminated within 12 tokens. The two quantities must respect order and format. The candidate got 129/256 individual answers right versus 134/256. It found 282/384 known values versus 256 and invented 69/128 missing values versus 37. The additional splits contain 16 swapped groups, 16 easier reading groups and 16 copy pairs. An exact two-sided sign test on the 15 discordant quartets yields p = 0.3017578125. The paired bootstrap uses 16,384 resamples with replacement, 32 reading and 32 addition ledgers per draw, seed 222912 and one-based ranks 410 and 15,975. Only two of ten criteria passed. The simple extractor’s 32 quartets are a fixed protocol reference. The parser is not rerun here.

**R30.** There are 160 synthetic requests, 80 per language. Exact text after casefolding and whitespace normalization plus sequence termination within 48 tokens is required. The same 48 cases succeeded after DPO, RLVR and RLHF. Sequence changes affected 18 items entering RLVR and 24 entering RLHF. The candidate had 46 truncations versus 30 for the control and 3/48 successes versus 7/48 when the required value was absent from the text. These 48 cases coincide with counting and arithmetic, so this contrast cannot isolate the effect of copyability. The interval uses all 46,656 ordered samples of six families with replacement. Each sample divides summed paired differences by summed denominators. Ranks are 1,167 and 45,490. The six-block sign-flip p-value is 0.375. The 24 family × language × transfer cells provide an additional sensitivity analysis. RLHF versus RLVR is reported separately from the conditions against control and base.

**NOAA transfer.** The team constructed 48 pairs, 24 hiding data and 24 swapping values, from [NOAA NCEI USCRN](https://doi.org/10.7289/V5H13007) daily observations from [2022](https://www.ncei.noaa.gov/pub/data/uscrn/products/daily01/2022/). NOAA supplied the observations and did not validate the test. Both answers must be exact and terminated within 64 tokens each. The scorer standardizes whitespace and lowercases text. The candidate scored 44/96 on individual cards versus 43. Both solved 8/24 hiding pairs and 3/24 swapping pairs. Thirteen fixed rules yield separate maxima of 16 pairs and 50 cards. Both must be exceeded. The candidate's 11 unwarranted abstentions all involved English cards. In 12 English swap pairs they rose from 2 to 8. The heading changes along with the numbers, and the languages use different numbers. This comparison cannot identify the cause.

## CSV guide

Each index is local to its table or split. There is one record per checkpoint and item. Equality class labels restart at 1 for each item and are unrelated to text hashes. `ok` is 1 for strict success. `cut` indicates no sequence termination. `bad_format` includes truncations on two-quantity L22 tasks and R30. On NOAA cards it refers to textual form. `tokens` includes the terminator when present. `undue` denotes a false abstention, `abstain` a correct abstention and `invented` an invented value.

| Data | Structure and indicators |
|---|---|
| [L22](data/l22.csv) | `split,block,lang,variant` identifies an item. Tasks `read,sum` alternate in resampling order. `style` denotes wording type. Splits are `core,twins,easy,echo`. For the first three, `right,wrong,undue,void_known` partition known positions and `abstain,invented,void_missing` partition missing ones. `trim` is success after trimming outer whitespace, `reversed` indicates reverse order, `ties` counts tied maxima and `invalid` indicates an unknown token. Quantity and associated format columns are zero for the copy task. |
| [R30](data/r30.csv) | `item` identifies a request. `family,lang,level` define 24 cells. `near` denotes a related variation and `shift` a structural change. `kind` distinguishes visible, derived and missing values. `missed` is a missed abstention, `empty` an empty string, `match_cut` matching text without termination and `seq_class` a sequence and termination class. For the format check only, generated token counts reproduce all eight totals of the original scorer that retokenized output. |
| [NOAA cards](data/noaa.csv) | `block,arm` identifies each request. `site,field` are anonymous categories. `op` denotes sum or absolute difference and `change` hiding or swapping. `missing_digit` indicates a digit when data are missing, `wrong_lang` an abstention in the other language and `wrong_number` a numerical error on available data. Among those errors `copied` matches a visible number, while `other` matches no visible value, sum or difference. `alternative` counts matches with alternative operand pairs. `pair_same` is normalized text equality across arms. `norm_class,exact_class` encode normalized and exact equality including termination for the latter across stages. |
| [Controls](data/controls.csv) | `block,arm` matches the NOAA cards. `r01–r05` give outcomes for constant abstention, first value, last value, sum and absolute difference of the first two. `r06–r09` apply the requested operation to the first two, last two, extreme values or extreme positions. `r10–r13` add missing-data detection. |

Within `results.json`, `stages` contains totals and `comparisons` contains paired contrasts. For `A_vs_B`, `won − lost` is the net gain of A. `pp` denotes percentage points. In `format_partition`, the first digit indicates a format issue in the candidate and the second in the reference. Secondary comparisons are descriptive. Sign flips are two-sided. For NOAA cards the program also flips signs at the station level and repeats the contrast leaving out each station in turn. No result establishes general model competence or external leaderboard placement.

[Licenses and attribution](NOTICE.md) · [HumanityAI](https://humanityopen.ai/)

