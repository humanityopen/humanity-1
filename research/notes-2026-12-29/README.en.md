# Research checks and numerical replications

**HumanityAI** · 29 December 2026 · [Italiano](README.md) · [Methods and data in Italian](METODO.md) · [References](FONTI.md)

How much of a result survives a change of denominator, a second set of measurements or a negative control? This edition reports the checks that changed our interpretation, including null and unfavourable results.

The catalogue has **20 positions**, including **18 review notes** and two inventory entries with no distributed content. Fourteen notes link to edited historical PDFs on the project website. The remaining four cover an internal project, earlier phone revisions, a standalone technical report and a research plan. This inventory does not imply twenty peer-reviewed papers. Each full note is in Italian with an English abstract.

## Three checks to start with

- [Rebuild the historical score](schede/08.md) with exact fractions and try a different denominator. Neither sum establishes an Artificial Analysis ranking for Humanity 2.
- [Compare the kernels](schede/04.md) across 2,880 paired rounds. Counting faster rounds and counting cases with a faster median can lead to different rankings.
- [Fit a linear drift](schede/K.md) using the same window as the astronomical analysis. The estimated timescale is close to the reported one despite the absence of exponential growth.

## Run offline

From this directory, the first two commands use only the Python standard library.

```sh
python3 -B -I -S repliche/verifica.py
python3 -B -I -S repliche/tempi.py
```

The optional [simulation](schede/14.md) requires NumPy. The reference environment used Python 3.13.15 with NumPy 2.5.4.

```sh
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 python3 -B repliche/rumore.py
```

Compare the outputs with the [numerical checks](esiti/verifica.txt), [timing analysis](esiti/tempi.txt) and [simulation](esiti/rumore.txt). The scripts read local files. They do not download data, call models or benchmark your hardware. Exact agreement across hardware and numerical libraries is not guaranteed.

The [timing table](dati/tempi.csv) stores nanoseconds for K5, C8 and K6. Each group contains two runs of four series with six cases and 30 paired rounds per case. A positive paired difference favours K6. In the [simulation table](dati/rumore.csv), each row refers to one seed and spectral exponent. The three counts correspond to variance, lag-one autocorrelation and the spectral correction. In the output, each discordant pair counts baseline-only and correction-only alerts, respectively.

Other scripts recompute selected statistics from aggregate counts, integrate an ideal constant-density star and fit synthetic trajectories. The package excludes third-party raw inputs. A calculation on a summary table cannot establish whether the original observations were unbiased.

## Review index

| ID | Topic | Main finding |
|---|---|---|
| [00](schede/00.md) | Response policy and score simulation | The simulated median of 76.78 depends on assumed inputs. It is separate from the historical composite of 76.91. |
| [01](schede/01.md) | Great tit recordings and acoustic context classification | Archived predictions classify 63 of 112 recordings correctly, including just two of 28 generic calls. No vocal meaning was established. |
| [02](schede/02.md) | Peak frequencies across three bird species | Peak frequency differences persist under a common filter. Ten files provide no median under that rule, and multiple recordings share contributors. |
| [03](schede/03.md) | Mergers, exoplanet masses and rotation curves | One merger count changes from 28 to 27 within the specified range. Radius-derived masses account for 3,037 of 6,414 planets. |
| [04](schede/04.md) | Kernel timing on Apple M5 Max | The 2,880 paired rounds give K6 a small advantage over C8. The median ranking moves from four of six cases to three in a second set of runs. |
| [05](schede/05.md) | Reference answers and numerical discrepancies | An atomic reference answer differs from the comparison table by 7.66%. The original audit also misquoted that table by 3.4573 eV. |
| [06](schede/06.md) | Computational physics and sensitivity checks | The ideal stellar test agrees with its analytical solution. Prediction error increases on a held-out region of a separate catalogue. |
| [07](schede/07.md) | Correct answers, errors and abstentions | Among 48 previously encountered items, 19 were correct, four were wrong and 25 were abstentions. This is a retrospective comparison. |
| [08](schede/08.md) | Where 76.9062 came from and what it cost | The historical composite is 76.9062187812. Changing the Omniscience denominator alone gives 76.6332302755. Neither yields an official rank. |
| [09](schede/09.md) | How many papers triggered an alert? | Six of 1,166 articles account for all 64 highest-level alerts. Three account for 58. Alert counts cannot establish detector precision. |
| [10](schede/10.md) | The 270 proposals and the moving ranks | In the internal ranking, 101 positions changed while only 24 scores changed. The external inventory remained at 270 entries. |
| [11](schede/11.md) | When an empty test returns success | Of 241 works inspected, 122 lack a documented positive check. Even a valid check may cover only one equation. |
| [12](schede/12.md) | FE3, engineering tests and telemetry | Using attempts for both groups changes the F6 p-value from 0.000003319 to 0.05912. Forty-five planned trials never ran. |
| [13](schede/13.md) | Humanity Phone 8–10 and version boundaries | Version 8 passes the stated geometric screen for 89 solids. Schematic-to-board checking adds 199 warnings on the main board. |
| [13v11](schede/13v11.md) | Humanity Phone 11, geometry and net parity | The three assemblies pass the geometric screen. Schematic-to-board parity produces 330 warnings, including 180 net conflicts. |
| [14](schede/14.md) | Alerts under correlated noise and simulated ramps | The correction reduces alerts in strongly correlated noise. None of the 4,000 simulated ramps crosses the collapse threshold at sampled times. |
| A | Inventory only | No content distributed. |
| B | Inventory only | No content distributed. |
| [K](schede/K.md) | KRONOS-ASTRA and a drift control | The reported 6.11 million years is close to 6.09 from pure linear drift. The fitted timescale alone cannot establish chaos. |
| [P](schede/P.md) | Work plan 15–20 and catalogue scope | Six numbers in the work plan are not six completed publications. The archive retains one catalogue entry for the plan. |

## Citation and integrity

HumanityAI, *Verifiche di ricerca e repliche numeriche*, 29 December 2026. Include the note identifier for specific findings. This is an internal review. A separately implemented calculation still needs external confirmation before its conclusion can be generalized.

- [Bilingual catalogue](dati/catalogo.csv) · [Historical PDF versions and hashes](dati/edizioni.csv) · [Package checksums](SHA256SUMS.txt)
- [Research website](https://humanityopen.ai/ricerca/) · [Annotated references](FONTI.md)

Original text and data by HumanityAI are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Code is available under [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0). External resources retain their own terms.
