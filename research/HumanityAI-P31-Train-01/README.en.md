# HumanityAI P31 · Train a small bilingual decoder from scratch

[Italiano](README.md) · 30 December 2026 · Collective author HumanityAI · [Public results](https://humanityopen.ai/en/ricerca/p31/)

A worked example of full-parameter training on synthetic Italian and English tables. **The main failure is transfer.** The final reinforcement branch transcribed 992 of 1,024 synthetic prompts and 7 of 32 manually selected public excerpts. A simple first-number rule got 25 of those excerpts right. In a separate challenge that changed wording and the width of totals, all four retrained or reference variants missed all 960 visible totals under strict scoring.

This folder gives the training program, its input generator, an offline verifier and a way to use regenerated weights. The model weights, hardware access, withheld prompts and answer keys are excluded. The [paired recount](../HumanityAI-P31-01/README.en.md) is a separate check of the results. Reconstructing the training examples does not reproduce the withheld evaluation.

## 1. Check the data on a CPU

Use a clean checkout and Python 3.13 on a little-endian machine. Run from this directory. The standard library is enough. There is no model execution in these commands. The second command rebuilds the full data stream and the byte-pair vocabulary in memory.

```sh
python3 -IBS verify.py
python3 -IBS verify.py --rebuild-data
```

The two rebuilt objects must match [contract.json](contract.json) and [vocabolario.json](vocabolario.json). The SHA-256 manifest covers every file except itself. The verification will stop if an extra file appears in this folder. [dati.py](dati.py) is the original data section of [programma.py](programma.py), byte for byte. The program and its reference output are pinned in the verification script. All prompts in this folder are synthetic.

## 2. Reproduce training on an isolated L4

**This step uses real compute.** Nothing here creates a rental or allocates a runtime. Use an existing Linux environment with one NVIDIA L4, CUDA capability 8.9, more than 21 GiB of free GPU memory and several GiB of scratch space. Our reference used Python 3.13.18, PyTorch 2.14.1+cu130, CUDA 13.0 and safetensors 0.8.0. Keep NumPy available for tensor serialization. Package installation is outside the scripts. The executable rejects many other configurations. Hardware, driver and library changes may break exact replay.

Place this folder at `/content/HumanityAI-P31-Train-01`. Use a fresh `/content` without mounted Drive. The job folder must not exist. The launcher checks the package, creates a new folder, executes the pinned program twice in separate processes, checks the two traces, then verifies seven weight files. Each training process took about 26 minutes on our L4. No inference service is started.

```sh
cd /content
python3 -IB HumanityAI-P31-Train-01/replay.py --train-on-l4
python3 -IBS HumanityAI-P31-Train-01/verify.py --trained /content/h2_n31_02c
```

The source that ran on the GPU is `programma.py` with SHA-256 `1bb4aa74316f02af942dd8a607f63da47373bafac2a3ab420a4512a0cd794922`. A packaging wrapper originally transported the source into the job directory. This release uses a small readable launcher for the same two interpreter invocations. The two original runs produced identical training records, including losses, update schedules and weight digests. Wall times are separate. [expected.json](expected.json) records the digests. The replay uses the same seed. It measures repeatability in one environment. A new seed is a different experiment.

## 3. Read the model output

From `/content` in the same pinned environment, after a successful replay, run the following. Choose a new output name for a second run. The same command works with `rlvr.safetensors` and `esempio_rlvr.jsonl`.

```sh
python3 -IB HumanityAI-P31-Train-01/inferenza.py --pesi h2_n31_02c/control.safetensors --ingressi HumanityAI-P31-Train-01/ingressi.jsonl --uscita /content/demo_control.jsonl
cmp /content/demo_control.jsonl HumanityAI-P31-Train-01/esempio_control.jsonl
```

The 12 illustrations are for checking the interface. Some are deliberately inconsistent. A model may correctly copy a false percentage. [aritmetica.py](aritmetica.py) checks a relation separately and cannot tell whether the passage itself was copied faithfully. The original CLI limits the prompt to fit the 128-token context and generates up to 19 tokens greedily over all 512 symbols. Only approved weight digests are accepted. Use only non-sensitive examples.

## Design, hypotheses and limitations

- 31,730,176 learned parameters, 10 layers of width 512, eight query heads and four key/value heads, rotary position encoding, SwiGLU width 1,536, shared input and output embedding. FP32 weights, BF16 autocast, fused AdamW and deterministic math attention.
- A 512-symbol tokenizer learned on 4,096 training texts. It includes a byte fallback, four control symbols and 252 merges. The generator produces 33,554,432 input positions from 502,901 distinct artificial texts. Two passes produce 4,096 updates of 16,384 positions each. Repeated templates can be easy to memorize.
- Supervised fine-tuning uses 16,384 examples over three epochs and 384 steps. Preference learning uses 2,048 pairs over two epochs, 64 steps and a frozen reference. A shortcut based on counting numbers in the passage selects the preferred answer in 2,047 of 2,048 pairs. This is a material defect in the preference data. We retain the source that produced the result.
- Reinforcement with a verifiable reward samples four completions on each of 512 prompts. Only seven prompts have mixed rewards. Six of 32 batches produce updates. The control continues supervised training on preferred answers with the same order and update mask. Matching updates does not equalize compute.
- On the main synthetic test, the reinforcement branch solved 240 of 256 complete groups. Continued supervision solved 243. DPO and the reinforcement branch returned identical sequences. The rules that read the labels solved 256 groups. The detector was never tested on an authentic complete passage containing an error. This experiment provides no official benchmark score, no proof of broad language understanding and no test of human preferences for P31.

Software released under [Apache 2.0](LICENSES/Apache-2.0.txt). Original text, examples and reference data under [CC BY 4.0](LICENSES/CC-BY-4.0.txt). External dependencies retain their own licenses.

