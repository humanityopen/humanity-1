# HumanityAI · An independent, distributed AI lab

We want people who do not share a building or a compute budget to be able to train, test and challenge a language model together. Today we experiment with adapters on existing open-weight models. Our long-term goal is to train our own foundation model and make the evidence for each step public.

[Visit HumanityAI](https://humanityopen.ai/en/?utm_source=github&utm_medium=referral&utm_campaign=laboratorio_aperto) · [Italiano](#italiano) · [Research archive](research/notes-2026-12-29/README.en.md) · [Project finances](TRANSPARENCY.md) · [Contributing](CONTRIBUTING.md)

## Start with a result you can check

Assign eight jobs to eight different workers at the lowest total cost. Can a small neural network choose a useful starting order for local search? We trained a 37,681-parameter scorer on 4,256 synthetic matrices. The follow-up study froze the procedure before testing fresh seeds from the same generator.

| Test on 1,352 fresh cases | Optimal solutions | Missed optima |
| --- | ---: | ---: |
| Greedy, two orders and swaps | 1,037 | 315 |
| Learned, two orders and swaps | 1,269 | 83 |
| Exact solver | 1,352 | 0 |

The learned method costs less on 280 matrices, ties on 1,026 and costs more on 46. The computational work differs between methods. We recommend an exact solver for this problem. These results concern synthetic assignments only.

[Study and weights](research/AS8/README.en.md) · [Reproduction steps](research/AS8/REPRODUCE.md) · [DOI](https://doi.org/10.5281/zenodo.25767244) · [Dataset](https://huggingface.co/datasets/HumanityOpen/humanityai-as8-01) · [Run the experiment](https://huggingface.co/spaces/HumanityOpen/humanityai-as8)

Run these checks offline from the repository root with Python 3.11 or later. They use the standard library. The AS8 audit enumerates millions of assignments and may take some time.

```sh
python3 -B -I -S verifiche/verifica_1click_humanity.py --ledger-only
(cd research/notes-2026-12-29 && python3 -B -I -S repliche/verifica.py && python3 -B -I -S repliche/tempi.py)
(cd research/AS8 && python3 -B -I -S code/audit.py)
```

The optional Hugging Face demo requests up to 20 seconds of ZeroGPU time after confirmation. It uses the visitor's quota. Paid plans may automatically use credit beyond the allowance. The local checks above require no account or GPU.

## New evidence and ways to replicate it

- [Three training stages versus more supervision](research/HumanityAI-8B-30B/README.md). In a controlled test of 192 short tasks, the 8B adapter after SFT, DPO and RLVR got 59 answers right. Continuing supervision got 64. A simple rule that ignores the requested identifier got 144. The result exposes a shortcut in this test. The package checks the arithmetic from aggregate counts. It cannot reproduce the original GPU run by itself.
- [Real Qwen fine-tuning throughput](research/HumanityAI-BF16-20/README.md). Compare 20 measurements on L4 and two A100 configurations with the original input sizes and billing rates. H100 was unavailable for this comparison. These rates are historical, and throughput does not measure answer quality.
- [The 46 losses](research/AS8-case-study/README.md). A small offline script checks all 40,320 possible assignments in each of the 46 cases where the learned route lost. Changing exactly three assignments can improve 23 of those cases. A useful next test would compare a frozen improvement rule against the same computational budget on fresh matrices.

The two private lab machines are paused. The public evidence remains available. The project is seeking independent replications, including failures.

## What changed on 29 December 2026

We are publishing the [18 review notes](research/notes-2026-12-29/README.md) with corrections, negative controls and unresolved questions. The [archived edition](https://doi.org/10.5281/zenodo.25767522) includes an English introduction and detailed notes in Italian. The reviews are internal.

- **Humanity 1.** Local, Spark, Nova and Apex describe the project's family and intended uses. Historical routing experiments can involve third-party models and multiple attempts. The value [76.91](research/notes-2026-12-29/schede/08.md) came from an internal calculation. It establishes no rank on Artificial Analysis.
- **Humanity 1.5 Alpha.** The 92.5% headline used overlapping material. We withdraw the claim that it measured performance on independent unseen cases. [Scope of the correction](docs/SUMMARY_HUMANITY_1_5_ALPHA.md).
- **Humanity 2.** The 8B and 30B MoE branches use Qwen base models. The two early 8B Kaggle runs started separately. We cannot count them as a continuous training run. The first reinforcement-learning pilot on Modal applied zero updates. The next comparison needs a fixed budget, independent cases and a supervised-only control.
- **Community compute.** The first local pair completed synchronized tasks. Notebook services and shared GPU demos have separate quotas and terms. We withdraw the estimate of one billion tokens per volunteer per month. [How to participate](https://humanityopen.ai/en/cluster/guida/).
- **Research and hardware.** Successful script checks do not certify every claim. [Numerical kernels](research/notes-2026-12-29/schede/04.md) have load-sensitive rankings. [Phone layouts](research/notes-2026-12-29/schede/13v11.md) need further work on connectivity. The hardware files are experimental and unsuitable for fabrication as released.
- **Accounts.** The [cash ledger](transparency_ledger.json) shows USD 436.10 net paid over 24–29 December. The earlier USD 174.23 combined selected spending categories. [How to read the accounts](TRANSPARENCY.md).

The new notes supersede unsupported claims in archived files. A DOI preserves a version and its attribution. It does not imply independent review. Historical experiments remain accessible through [the previous revision](https://github.com/humanityopen/humanity-1/tree/acb3e5663132ae5506a596980779f8e5b250915d).

## Help with the next replication

Start with one of the 46 cases where the learned policy costs more. Share a small reproducible test, a correction, or a proposed control for a future sample. Keep the published test split separate from future training. Please send no credentials, private prompts, participant data or files you cannot redistribute.

[Open an issue](https://github.com/humanityopen/humanity-1/issues/new) · [Contributor guide](CONTRIBUTING.md) · [Compute guide in Italian](guides/calcolo.pdf) · [Responsible reporting](SECURITY.md)

## Italiano

HumanityAI è un laboratorio indipendente e decentralizzato. Vogliamo costruire una rete di persone capaci di addestrare un modello insieme e di controllarne i risultati. Oggi lavoriamo sugli adattatori di modelli esistenti. L’addestramento di un nostro modello di base rimane un obiettivo di ricerca.

Il primo contributo utile è una replica. Nel [secondo campione AS8](research/AS8/README.md) il metodo appreso costa più di quello greedy in 46 casi. Aiutaci a spiegare dove fallisce. Nelle [18 note tecniche](research/notes-2026-12-29/README.md) trovi anche i risultati negativi, le stime ritirate e i limiti delle verifiche. Il 76,91 era un calcolo interno e il 92,5% era affetto da sovrapposizione con il materiale di addestramento. Ritiriamo anche la promessa di un miliardo di token gratuiti al mese per persona.

[Sito](https://humanityopen.ai/?utm_source=github&utm_medium=referral&utm_campaign=laboratorio_aperto) · [Partecipa](https://humanityopen.ai/cluster/guida/) · [Guida a GPU e bandi](guides/calcolo.pdf) · [Conti](TRANSPARENCY.md)

Sono disponibili il [confronto sui modelli 8B e 30B](research/HumanityAI-8B-30B/README.md), il [banco BF16](research/HumanityAI-BF16-20/README.md) e i [46 casi in cui il metodo appreso perde](research/AS8-case-study/AS8_02_46.csv). I due nodi privati del laboratorio sono in pausa. Accogliamo repliche indipendenti, comprese quelle con esito negativo.

## Credit and reuse

HumanityAI is the collective author. Original software released here is under [Apache 2.0](LICENSE). Original review texts, the compute guide and original synthetic data in the new releases are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See the [AS8 notice](research/AS8/NOTICE.md) and [research notice](research/notes-2026-12-29/NOTICE.md) for precise scope. External data, models and other third-party sources retain their respective terms.

[info@humanityopen.ai](mailto:info@humanityopen.ai)
