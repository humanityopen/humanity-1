# P39.L · What did the HumanityAI decoder learn?

[Italiano](README.md) · HumanityAI-P39-01 · 30 December 2026 · Collective author HumanityAI

**The decoder trained from scratch beat the original baseline. A subsequent counting method, KN12, predicted the text better in both languages.** The experiment shows learning on short institutional prose. Local patterns remain a sufficient alternative explanation for the original advantage.

| Authentic sentences | Italian | English |
|---|---:|---:|
| WB4, original baseline | 2.8535 | 2.6154 |
| P39.L decoder, three-seed mean | 2.4425 | 2.2779 |
| WB12, follow-up control | 3.6240 | 3.2468 |
| KN12, follow-up control | **2.3177** | **2.1729** |
| Decoder saving relative to WB4 | **+14.40%** | **+12.90%** |
| Decoder saving relative to KN12 | **−5.38%** | **−4.83%** |

The first four rows measure **bits per byte**. This tells us how much information it takes on average to specify the next byte given the probabilities assigned by a method. Lower is better. A negative saving means the decoder requires more bits than the reference. This cost measures information. It says nothing about money, energy or computing time.

## Run the checks in under a minute

Open a terminal in the folder containing [verify.py](verify.py). Use Python 3.9 or later and the supplied files. The program runs offline without an account, GPU or extra libraries. It writes only to the terminal.

```sh
python3 -IBS verify.py
python3 -IBS verify.py --json
python3 -IBS test_verify.py
```

The first command checks [SHA256SUMS](SHA256SUMS), reads both CSV files, recomputes the statistics and compares them byte for byte with [results.json](results.json). The second shows every result. The third runs eight tests with invented numbers, including a case where leaving out one group reverses the conclusion. A program error produces a nonzero exit status. `OK` means the arithmetic agrees, including when the decoder loses.

## How robust is the result?

Each group collects documents from one source family held out of training. There are six Italian groups and five English groups, each with at least six documents. The three random initializations, or seeds, are 3811, 4057 and 6923. Methods are compared on the same material. Each group has equal weight within its language.

- **Original criteria.** Both languages pass the six numerical requirements. These require at least four groups, a lower cost for every seed than its own initialization and than WB4, a mean saving of at least 2% against WB4, a positive mean advantage after each single group omission and an order success rate above one third for every seed.
- **Subsequent check.** The three-seed mean beats WB4 in 11 of 11 groups. KN12 beats the decoder in 5 of 6 Italian groups and all 5 English groups. KN12 wins for each seed in both languages. After dropping one group at a time, the decoder still costs 0.0932 to 0.1550 extra bits per byte in Italian and 0.0881 to 0.1238 extra in English.
- **Additional check for this package.** Crossing each seed with each omission, KN12 wins in 18 of 18 Italian combinations and 15 of 15 English combinations. These combinations reuse the same documents. They measure sensitivity and do not provide independent replications or confidence intervals.
- **Per-byte weighting.** Pooling both languages and giving every byte equal weight yields 2.7929 for WB4, 2.4051 for the decoder and 2.2783 for KN12. The conclusion stands.

## How the experiment worked

The causal decoder started from random weights with 4,787,712 parameters, six blocks and a 128-position context. The 16,384 training windows, half in each language, contain 1,859,183 bytes excluding separators. The decoder made two passes per seed. Each counting method read the same windows once. Context resets at the beginning of each window or sentence. Counts remain fixed during testing. The language label is withheld. Memory and computation budgets were not matched.

The test covers 200 authentic sentences from different documents, 100 in each language, for 21,024 bytes in total. Each byte is predicted from the past only. Scoring includes the first byte and excludes padding and end-of-sequence markers. Two more versions of each sentence change the order of some words while retaining the same vocabulary and byte length. This yields 600 versions of 200 texts. An order win requires the authentic sentence to cost strictly less than both alternatives. One third is a reference point without a claim of full exchangeability.

| Strict order success, equal group weights | Italian | English |
|---|---:|---:|
| WB4 | 69.3% | 52.9% |
| Decoder, three-seed mean | 71.7% | 60.5% |
| WB12 | 82.4% | 76.7% |
| KN12 | 80.1% | 78.3% |

WB4 uses up to four previous bytes to predict the next byte. It interpolates observed frequencies with shorter contexts using Witten–Bell smoothing. WB12 extends that approach to twelve bytes. KN12 uses up to twelve bytes with Kneser–Ney interpolation, distinct predecessor counts at lower orders and multiple discounts estimated from training data alone. WB12 and KN12 were specified after seeing the original result, before computing the two new scores. Both are included. WB12 illustrates how a strong order score can coexist with a high prediction cost.

## How to read the numbers

[Group costs](data/costs.csv) has one row per anonymous group. Columns are paired. Rows are sorted by WB4 cost within each language. `init` and `fin` refer to initial and trained checkpoints for the seed in the column name. Each cost comes from the sum of negative natural log probabilities on the authentic sentences in that group divided by the number of scored bytes and by ln 2. The table retains seven decimal places. The verifier averages over groups within each language, then over the three seeds. It never combines the three models' probabilities.

[Language totals](data/language.csv) provides document and byte counts, total information cost in bits to three decimal places, strict order wins and the equally weighted mean group win rate to five decimal places. The denominators are shared by all methods for that language. `order_macro` is an aggregate input. Dividing `order_wins` by `documents` gives the document-weighted rate instead.

The saving is `100 × (reference − decoder) / reference`. Arithmetic uses exact fractions of the published decimals. The decision checks allow conservative margins of 0.0000001 bits per byte per cost and 0.00001 per order rate. These allowances preserve the main conclusions. `saving_pct_rounding_bounds` covers rounding of the disclosed costs. `by_seed_saving_bpb` follows the seed order above. `omit_one_saving_bpb_range` refers to the three-seed mean. Fields starting with `seed_by_omission` count the crossed checks. The precision shown supports arithmetic checks. It does not measure experimental certainty.

## What this check can establish

The package supports recomputing the arithmetic from aggregate statistics supplied by HumanityAI. It contains no passages, source identifiers, individual scores, weights or training data. It cannot rerun inference, verify source separation or reconstruct individual order decisions. File digests check consistency with the received manifest. They do not attest who ran an experiment or when. Supplementary analyses of identical continuations under modified prefixes are outside this release.

The sample is small and geographically concentrated. A local counting method accounts for the advantage over the original baseline without requiring long dependencies. Which dependencies the decoder actually uses remains open. This test establishes no chat ability, reasoning skill or general leaderboard position. Confirmation requires fresh documents and KN12 in the initial plan.

[Licenses and attribution](NOTICE.md) · [Synthetic tests](test_verify.py)
