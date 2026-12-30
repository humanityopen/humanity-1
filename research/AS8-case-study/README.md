# Forty-six failures worth replaying

On 1,352 previously frozen AS8-02 matrices, the learned ordering followed by pair swaps costs more than greedy ordering followed by pair swaps on **46**. These are all the losses in that comparison. They were selected after the experiment. They are unsuitable for estimating a new model's overall performance.

Run `python3 -IBS research/AS8-case-study/verifica_46.py` from the repository root with Python 3.11 or later. No GPU or network is needed. The script checks the previous prediction file and independently rebuilds every data row in [AS8_02_46.csv](AS8_02_46.csv). The archive was created by HumanityAI and is linked in the [original experiment](../AS8/validation/AS8-02/PROTOCOL.md).

## What the exhaustive scan found

For each loss we considered all 40,320 assignments. A two-row change improves none. If we keep the current answer or change exactly three rows, the cost decreases in 23 cases. Nineteen reach a global optimum. **Twenty-seven still cost more than greedy.** Some minima can be attained by several assignments.

For example, case 2 has a greedy cost of 99 and a learned cost of 100. The cheapest change affecting exactly two rows costs 114. The cheapest affecting exactly three costs 110. This point illustrates a limit of local search. These 46 examples alone cannot establish that the additional work is worthwhile on fresh inputs.

## Try a replication

Pick a case where three rows do not suffice. Show the smallest improving change, its cost, the number of assignments considered and a case that still fails your rule. For a method comparison, freeze the rule and budget before testing on new matrices. A useful issue includes the case number, seed, command, Python version, output and limitations.

[Italian case study](https://humanityopen.ai/ricerca/as8-01/) · [English case study](https://humanityopen.ai/en/ricerca/as8-01/)

Copyright 2026 HumanityAI. [Apache 2.0](../../LICENSE) for the code and [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) for the new text and CSV.
