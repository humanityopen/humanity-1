# Summary: ARM SME2 Silicon Kernel `K5-SME2-FP32` (Apple M5 Max)

- **Reference:** Paper #4 & Technical Monograph (`https://humanityopen.ai/news/k5-arm-sme2-vs-astra/`)
- **Hardware Target:** Apple M5 Max (`ARMv9` SME2.1 + NEON, pure FP32, zero GPU, zero external BLAS libraries)
- **Independent Cross-Replication:** Conducted independently by Codex/Astra across 4 new measurement series (`120` paired rounds per case, `720` total paired rounds).

## Verified Measurements
- **Aggregate Medians:** **`6–0` win** over both Codex baseline `CX` (`-1.62%` to `-3.82%` latency reduction) and prior HumanityAI `K4`.
- **Paired Round Wins:** **`438 / 720`** against `CX` (`516 / 720` against `K4`).
- **Pipeline Stage Breakdown (5 / 5 stages faster):**
  - `pack_a`: `+13.05%`
  - `pack_w`: `+28.87%`
  - `GEMM` (`fmopa` ZA tiles): `+2.87%`
  - `Softmax` (NEON 0-spill Chebyshev): `+12.41%`
  - `P × V` (SME2 8-unroll): `+18.99%`
- **Numerical Accuracy:** **`0` bit-level differences** across all 6 official protocol cases (`max error vs FP64 <= 1.293e-6`).
- **Honest Edge-Case Disclosure (Target for K6):** An exhaustive sweep across all `1,118,568,450` FP32 inputs in `[-86, 0]` of the NEON exponential helper surfaced `23` isolated `1-ULP` rounding differences due to FMA contraction (`2.91e-11` frequency). All 23 cases are documented openly as the active target for `K6`.
