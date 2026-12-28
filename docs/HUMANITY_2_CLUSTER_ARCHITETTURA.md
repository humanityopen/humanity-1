# `Humanity-2` — Open Distributed Low-Communication Training Architecture (DiLoCo + RLVR)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/humanityopen/humanity-1/blob/main/notebooks/Humanity2_Colab_Worker_DiLoCo.ipynb)

- **License:** Apache License 2.0 (code, recipes, evaluation suites, and open weights)
- **Website & Ledger:** https://humanityopen.ai · [TRANSPARENCY.md](../TRANSPARENCY.md)
- **Open Weights Hub:** https://huggingface.co/HumanityOpen
- **Fiscal Host / Open Collective:** https://opencollective.com/humanityai
- **1-Click Public Colab Worker:** [`notebooks/Humanity2_Colab_Worker_DiLoCo.ipynb`](../notebooks/Humanity2_Colab_Worker_DiLoCo.ipynb)

---

## 1. Mission & Design Principle (`$0.00` New Compute Overhead via Heterogeneous Free/Grant Nodes)

Building on our verified **`Humanity-1.5-Alpha`** pilot (`Qwen3-14B` LoRA lifting executable Pass@1 from `50.00%` to `92.50%` on `120` unseen tasks for `$6.41` cloud GPU with `0` 13-gram benchmark overlap — see [SUMMARY_HUMANITY_1_5_ALPHA.md](SUMMARY_HUMANITY_1_5_ALPHA.md)), **`Humanity-2`** scales decontaminated, mechanically verified training across a **heterogeneous, asynchronous low-communication cluster** inspired by **DiLoCo (Distributed Low-Communication Training)**.

Instead of requiring a single monolithic datacenter reservation from day one, `Humanity-2` decouples inner-loop training on heterogeneous free/community accelerators from periodic outer-loop checkpoint merging and deterministic verification:

- **Zero proprietary APIs (`$0.00`):** Every synthetic trace, verifier sandbox, and evaluation audit runs on open weights and deterministic execution engines (`Python`, `SymPy`, `SQLite WAL`, `Decimal`, `KiCad CLI`, `JATS XML`, `AArch64/SME2`).
- **Strict 13-Gram Decontamination:** Every training shard passes an automated 13-gram index filter against `105+` public benchmark suites (`748,424+` indexed 13-grams, `0` overlaps tolerated) plus PII/secret scrubbing before entering the training corpus.
- **Scale-Ready for Grant Accelerators:** The exact same training graph, dataset format, and checkpoint schema scales seamlessly from free community GPUs (`T4`/`P100`/`L4` + local Apple Silicon) to **Google Cloud TPU (`v4`/`v5e`/`v6e` via JAX/PyTorch-XLA)**, **Modal Serverless (`A100-80GB`/`H100`/`L40S`)**, and **EuroHPC CINECA Leonardo (`A100-64GB` multi-node SLURM)**.

---

## 2. Model Family & Training Specification

| Track | Base Architecture (Apache 2.0) | Parameterization | Target Modules | Precision & Memory | Role |
|---|---|---|---|---|---|
| **`Humanity-2-8B`** | `Qwen/Qwen3-8B` | QLoRA 4-bit NF4 + DoRA (`r=64`, `alpha=128`, cosine LR) / full `bf16` on TPU & H100 grants | All 7 linear projections (`q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj`) | `bf16` (Ampere/Hopper/TPU) or `fp16` (T4/P100) + gradient checkpointing + sequence packing | Flagship open reasoning, coding, scientific audit & calibrated abstention (`R2R-PA`) |
| **`Humanity-2-Mini-4B`** | `Qwen/Qwen3-4B` | LoRA/DoRA (`r=32–64`) + MLX local distillation | All 7 linear projections | `bf16` / MLX 4-bit quantized edge export | Offline local edge model (desktop, laptop, `Humanity Phone v10`) |

---

## 3. Heterogeneous 6-Node Asynchronous Cluster Topology

```text
                ┌───────────────────────────────────────────────────────┐
                │   Hugging Face Hub Artifact Registry & Sync Relay     │
                │   (branches/<worker>/latest + immutable step_<N>)     │
                └──────────┬──────────────────────────────┬─────────────┘
                           │ periodic adapter push/pull   │
      ┌────────────────────┼──────────────────────────────┼────────────────────┐
      │                    │                              │                    │
      ▼                    ▼                              ▼                    ▼
┌───────────┐      ┌───────────────┐             ┌────────────────┐    ┌───────────────┐
│ Kaggle    │      │ Google Colab  │             │ Modal Cloud    │    │ Local Apple   │
│ 2×T4/P100 │      │ T4/L4 Worker  │             │ A100-80G/L40S  │    │ Silicon Nodes │
│ (30h/wk)  │      │ (Open 1-Click)│             │ RLVR + DiLoCo  │    │ M5 Max + M2   │
│ Inner SFT │      │ Specialist    │             │ Outer Merge    │    │ MLX + 24/7    │
└───────────┘      └───────────────┘             └────────────────┘    │ Verifier Gate │
                                                                        └───────────────┘
                                         ▲
                                         │ Grant Compute Expansion Target
                     ┌───────────────────┴───────────────────┐
                     │ • Google TPU Research Cloud (v5e/v6e) │
                     │ • Modal Open-Source / Research Grant  │
                     │ • EuroHPC IT4LIA / CINECA Leonardo    │
                     └───────────────────────────────────────┘
```

### Node Roles & Fault-Tolerant Relay Protocol

1. **Community GPU Workers (Kaggle `2×T4`/`P100` & Google Colab `T4`/`L4`):**
   - Execute deterministic inner-loop training chunks (`H = 200` optimizer steps per checkpoint interval) with sequence packing, SHA-256 sample deduplication, and automatic resume from `branches/<worker>/latest`.
   - Every `200` steps (and prior to session wall-clock cutoff), workers emit a self-contained `.safetensors` adapter + `checkpoint_manifest.json` (`global_step`, `loss`, `sha256`, `dataset_hash`) so preemptible free sessions lose zero progress.
2. **Serverless High-Memory GPU Coordinator (Modal `A100-80GB` / `L40S`):**
   - Executes **RLVR (Reinforcement Learning with Verifiable Rewards)** against deterministic execution sandboxes (Python AST/pytest, SymPy, exact `Decimal`, SQLite WAL, JATS XML arithmetic consistency) and computes the **DiLoCo outer-optimizer Nesterov momentum merge** across worker branch deltas.
3. **Local Apple Silicon Verification & Edge Nodes (`M5 Max` + `M2`):**
   - Run offline `mlx_lm` LoRA iterations, 24/7 deterministic golden-regression suites, `R2R-PA` epistemic abstention evaluation (`9C/0W` zero-false-positive gate), and `Humanity-2-Mini-4B` distillation at `$0.00` cloud cost.
   - Any merged candidate that fails deterministic regression or increases uncalibrated hallucination is automatically rejected before promotion.

---

## 4. Why Compute Grants Multiply Output (`TPU` / `Modal` / `EuroHPC`)

Our verified efficiency baseline (`Humanity-1.5-Alpha`: **`+42.50 pt`** executable Pass@1 for **`$6.41`** GPU spend) proves that clean, mechanically verified data + deterministic verifiers yield extreme research return per FLOP. With open non-profit compute grants, the exact same pipeline unlocks:

- **Google TPU Research Cloud (`v5e-16` / `v6e-8` / `v4-32`):** Full-parameter `bf16` continual pretraining and multi-seed `14B–32B` ablations over billions of decontaminated open-science/code tokens (`JAX` / `MaxText` / `PyTorch-XLA`).
- **Modal Open-Source / Builders Credits (`$1,000–$5,000`):** High-concurrency serverless RLVR rollouts (`50,000+` sandboxed code/math/XML verifications) and frequent DiLoCo outer merges on `A100-80GB`/`H100` with zero idle VM billing.
- **EuroHPC AI Factories / CINECA Leonardo (`A100-64GB` Booster):** Multi-node European sovereign scaling benchmarks (`8–32` nodes, `NCCL` / `FSDP2`) for fully auditable European open-weight scientific models.

---

## 5. Run a Public `Humanity-2` Colab Worker in 1 Click

Anyone can inspect, fork, or run the standalone Apache 2.0 Colab worker notebook with zero hardcoded credentials:

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/humanityopen/humanity-1/blob/main/notebooks/Humanity2_Colab_Worker_DiLoCo.ipynb)

- **Direct notebook path:** [`notebooks/Humanity2_Colab_Worker_DiLoCo.ipynb`](../notebooks/Humanity2_Colab_Worker_DiLoCo.ipynb)
- **Zero-secret design:** Supports purely local Google Drive checkpoint persistence with no API keys required, or optional Hugging Face Hub sync via Colab's encrypted **Secrets** panel (`HF_TOKEN`).
- **Full reproducibility:** Logs exact SHA-256 digests of every dataset shard and emitted adapter checkpoint (`checkpoint_manifest.json`).
