# AS8 · Learning to assign eight resources

**HumanityAI · v1.0.0 · Study snapshot of 29 December 2026**  
[Italiano](README.md) · [Data and schema](data/README.md) · [Reproduction](REPRODUCE.md) · [Licenses](NOTICE.md) · info@humanityopen.ai

Can a small network suggest a good starting point for solving an assignment problem? On **1,352 fresh synthetic instances**, using two row orders and the same local swaps, the network attains minimum cost **1,269 times**, compared with **1,037** for greedy assignment. An exact solver attains **1,352**. For problems this small, the practical choice is an exact solver.

The narrower finding concerns initialization. On matrices generated in the same way, the network's choices more often lead local search to the global minimum. **83 cases remain suboptimal.** Performance on other generators, larger matrices and real resources remains open.

## Task and measurement

Assign each row to a distinct column. Minimize the sum of eight chosen entries of an 8 × 8 matrix of integers from 1 to 97. The network receives the costs alone. Exact solvers provide training targets and assess the proposals.

An **optimal** solution is feasible and attains minimum cost. The *canonical* solution is the lexicographically smallest of the minimizers. In the tables, the mean gap is the proposed cost minus the exact minimum averaged across all matrices, including zero gaps.

## AS8-01 · Initial experiment

The data comprise 4,256 training and 1,352 test matrices grouped by source batch. The four heuristics below visit rows in ascending order. Greedy assignment chooses the cheapest available column. The network selects the available column with the highest score. Lower indices take priority in a tie. Local search examines all row pairs and takes the largest strictly positive cost reduction until none remains. Tied swaps are ordered lexicographically by row pair.

| Method | Optimal / 1,352 | Rate | Mean gap | Worst gap |
| --- | ---: | ---: | ---: | ---: |
| Greedy | 95 | 7.03% | 52.754 | 188 |
| Greedy with swaps | 679 | 50.22% | 8.861 | 93 |
| Learned | 773 | 57.17% | 12.013 | 139 |
| Learned with swaps | **1,064** | **78.70%** | **2.063** | **51** |
| Exact solver | 1,352 | 100% | 0 | 0 |

The network alone finds more optima than greedy with swaps but incurs a worse mean gap. Applying swaps to both, the learned method has lower cost in 540 cases, equal cost in 707 and higher cost in 105. There are 84 matrices with multiple optima. Of the 1,064 learned optima after swaps, 1,025 match the canonical assignment.

**Exploratory controls on the observed test.** Prioritizing the row that stands to lose the most if it gives up its cheapest option yields 870 optima for an adaptive greedy control with swaps. Reversing row order changes 846 of the network's 1,352 initial proposals. After swaps, reverse order gains 208 optima and loses 207. That observation motivated trying both orders, improving each and keeping the cheaper solution. It reaches 1,272 optima for the network and 1,009 for greedy on this same test.

[Full audit](results/audit.json) · [Reverse order](results/replay.json) · [Both orders](results/orders.json)

## AS8-02 · Local check on fresh seeds

We fixed the [rules and metrics](validation/AS8-02/PROTOCOL.md), [code and weights](validation/AS8-02/LOCK.sha256), then generated 1,352 matrices distinct from all 5,608 AS8-01 cases. All candidates were retained. The [choices](validation/AS8-02/predictions.jsonl) were frozen before computing the minima. The weights remained unchanged throughout. Each method tries both orders, improves each proposal separately and chooses the lower observed cost. Ties are settled by lexicographic order.

| Two orders with local swaps | Optimal / 1,352 | Rate | Mean gap | Worst gap |
| --- | ---: | ---: | ---: | ---: |
| Greedy | 1,037 | 76.70% | 2.477 | 44 |
| Learned | **1,269** | **93.86%** | **0.283** | **30** |
| Exact solver | 1,352 | 100% | 0 | 0 |

The network incurs lower cost on **280** instances, the same cost on **1,026** and higher cost on **46**. It finds 272 optima that greedy misses and loses 40 that greedy finds. The net increase is 232 optima, or 17.16 percentage points. All ties at the optimum count, including those on the 74 instances admitting multiple optima. Across the entire sample, 1,247 learned and 1,008 greedy choices match the canonical assignment.

Dynamic programming, a Hungarian solver and exhaustive enumeration of **54,512,640** permutations agree on all minimum costs and canonical assignments. [Full report with all variants](validation/AS8-02/report.json).

## Interpretation

- **Repeatability.** Four historical T4 fits shared one seed. Their archived choices agree. Local NumPy and PyTorch checks reproduced all 1,352 original AS8-01 choices. The [technical note](REPRODUCE.md) distinguishes available files from reported hashes.
- **Statistical scope.** The AS8-01 test is public and was used for preliminary checks. AS8-02 is an internal check on new seeds from the same generator. Local hashes help check file integrity. There was no external preregistration or independent blind evaluation.
- **Cost.** Both methods get the same number of starting orders. Wall time, energy and computational effort were not matched.
- **Scope.** The network scores cells with 37,681 parameters. This study does not measure Humanity 2, Artificial Analysis, distributed cluster capacity or the usefulness of a production scheduler.

## Offline verification

Use Python 3.10 or later in the root of the archive. The first command only needs the standard library. The second requires NumPy and repeats AS8-02 as well. Both leave training disabled.

```bash
python3 -B code/verify.py
python3 -B code/verify.py --numpy
```

See the [full procedure](REPRODUCE.md) for a PyTorch inference check and optional explicit retraining. The programs compute locally and require no account.

**Suggested citation** · HumanityAI (2026). *AS8 · Learning to assign eight resources*, v1.0.0. [Code and weights under Apache 2.0](LICENSE) · [Data and reports under CC BY 4.0](data/LICENSE) · [Machine-readable citation](CITATION.cff).
