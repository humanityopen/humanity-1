# Four AtCoder tasks in LiveCodeBench Lite

**HumanityAI · LCB-01 · 30 December 2026**

How often do the stored cases for four previously flagged tasks meet the published rules? Two implementations checked every case in this selection. They agreed on all **171** classifications. All **11 public** cases passed. Of **160 private** cases, **14** violate input bounds and **2** have a wrong reference on a legal input. Those two categories are disjoint.

Another **8** cases have several correct outputs. Each stored reference is optimal, and our checkers constructed a different optimum. A checker that requires equality with just the stored output could reject those alternatives. We measured no actual rejection rate.

| AtCoder task | Public, all valid | Private | Outside input bounds | Wrong reference on legal input | Valid private | Of those, multiple optima |
|---|---:|---:|---:|---:|---:|---:|
| [abc392_f](https://atcoder.jp/contests/abc392/tasks/abc392_f?lang=en) | 2 | 40 | 2 | 0 | 38 | 0 |
| [abc396_e](https://atcoder.jp/contests/abc396/tasks/abc396_e?lang=en) | 3 | 40 | 12 | 0 | 28 | 8 |
| [abc397_d](https://atcoder.jp/contests/abc397/tasks/abc397_d?lang=en) | 3 | 40 | 0 | 1 | 39 | 0 |
| [arc192_b](https://atcoder.jp/contests/arc192/tasks/arc192_b?lang=en) | 3 | 40 | 0 | 1 | 39 | 0 |
| **Total** | **11** | **160** | **14** | **2** | **144** | **8** |

The 171 occurrences represent **159 distinct inputs** within tasks. Eight private rows repeat public inputs. There are four further surplus occurrences among private-only inputs. None of the 14 input violations or the two wrong references belongs to a repeated group. The [method and overlap table](METHOD.md) explain the counts, the diagnostics on relaxed bounds and the earlier reports.

**Scope.** These four tasks were selected because there was already reason to investigate them. The counts describe one file and cannot estimate error rates for its 175 problems or the wider benchmark. This audit makes no priority claim, evaluates no model, changes no score and draws no conclusion about AtCoder's own judging system.

## Reproduce the checks

Python's standard library is sufficient. We verified these commands with CPython 3.13. Run them in this directory. The first command checks the package on a system with `shasum`. The next two run self-tests with generated mathematical objects and check the arithmetic in [results.json](results.json). They require no dataset.

```sh
shasum -a 256 -c SHA256SUMS
python3 -IBS test_verify.py
python3 -IBSO test_verify.py
```

For the **full audit**, supply a legally obtained local copy of [LiveCodeBench Lite, test6.jsonl at the pinned revision](https://huggingface.co/datasets/livecodebench/code_generation_lite/blob/0fe84c3912ea0c4d4a78037083943e8f0c4dd505/test6.jsonl). Check the [terms and attribution](NOTICE.md) first. Set `SNAPSHOT` to the path of that regular file. Both comparisons should finish silently with exit status zero.

```sh
python3 -IBS verify.py "$SNAPSHOT" | cmp - results.json
python3 -IBSO verify.py --reverse "$SNAPSHOT" | cmp - results.json
```

| File identity | Required value |
|---|---|
| Dataset revision | `0fe84c3912ea0c4d4a78037083943e8f0c4dd505` |
| Size | 134,303,240 bytes |
| SHA-256 | `bb4c364f71921c4495a6ad15abe1a927350b720009f4933e2e71f8af0f6fd1f5` |

The program reads the local file twice, checks its digest, compares both assessments by task, split and index, then prints aggregate JSON. It never downloads data or executes submissions. The package omits benchmark records, problem text, per-case identifiers and outputs. The terms *public* and *private* identify fields in this release.

[Methods, checks and prior work](METHOD.md) · [Aggregate results](results.json) · [Licenses and attribution](NOTICE.md) · [File checksums](SHA256SUMS)
