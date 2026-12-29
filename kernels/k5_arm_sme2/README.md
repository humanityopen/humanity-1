> **Evidence update · 29 December 2026**
> Historical measurements on a particular configuration. Use the paired times and replication results when interpreting the old ranking. [Read the review](../../research/notes-2026-12-29/schede/04.md).

# `K5-SME2-FP32` — Reproducible ARMv9 SME2.1 Silicon Kernel Package

**License:** Apache License 2.0  
**Target Hardware:** Apple M5 Max (`ARMv9` SME2.1 + NEON, pure FP32 `FMOPA za.s`, single-thread CPU, zero GPU/Metal/Accelerate in timed path)  
**Official Report:** [RAPPORTO_K5.md](RAPPORTO_K5.md) · [docs/SUMMARY_K5_ARM_SME2.md](../../docs/SUMMARY_K5_ARM_SME2.md)

## Verified Headline Metrics (`720` Paired Rounds, `4` Complete Series)

- **Aggregate Medians (`K5` vs `Codex CX`):** **`6/6` won** (`+1.64%` to `+5.33%`, `13.997 ms` – `16.263 ms`).
- **Aggregate Medians (`K5` vs `K4`):** **`6/6` won** (`+1.82%` to `+8.43%`).
- **Paired Rounds Won:** **`437/720` (`60.69%`, two-sided binomial `p = 1.05e-8`)** vs `CX`, and **`458/720` (`63.61%`, `p = 2.63e-13`)** vs `K4`.
- **Per-Stage Breakdown (`5/5` faster):** `pack_a` `+13.05%`, `pack_w` `+28.87%`, `GEMM` `+2.87%`, `Softmax` `+12.41%`, `P × V` `+18.99%`.
- **Bit-Level Accuracy:** **`0` bit differences (`memcmp == 0`)** across all 6 official protocol cases (`47,185,920` floats verified), 2 blind seeds (`271226 1`, `990011 1`), and `×100` stress test (`max FP64 error <= 1.293e-6`, `>22×` below threshold).
- **Honest Edge-Case Disclosure (Active `K6` Target):** An exhaustive sweep across `1,118,568,450` FP32 inputs in `[-86, 0]` of the NEON exponential helper surfaced `23` isolated `1-ULP` rounding differences due to FMA contraction (`2.91e-11` frequency), published openly as the target for `K6`.

## 1-Click Verification (Any Machine, `$0.00` Cloud, Stdlib Only)

Verify every SHA-256 source/data digest and re-audit all `720` paired rounds:

```bash
cd kernels/k5_arm_sme2
shasum -a 256 -c impronte_k5.txt
shasum -a 256 -c dati.sha256
python3 -W error::ResourceWarning verifica_k5.py serie/gara-* serie/replica-*
```

## Full On-Silicon Replication (Apple M5 / ARMv9 SME2 + Apple Clang 21)

```bash
cd kernels/k5_arm_sme2
bash ripeti.sh
```
