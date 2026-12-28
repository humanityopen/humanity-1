# Humanity 1 & Humanity-2

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/humanityopen/humanity-1/blob/main/notebooks/Humanity2_Colab_Worker_DiLoCo.ipynb)

Open, verifiable AI engineering, ARM SME2 silicon kernels (`K5-SME2-FP32`), certified open hardware (`Humanity Phone v9 -> v10`), open distributed low-communication training (`Humanity-2` DiLoCo + RLVR), open telemetry (`World Atlas 3D`), and reproducible scientific research (`14` monographs, `877/877 PASS`).

- **Website:** https://humanityopen.ai
- **RSS Feed:** https://humanityopen.ai/feed.xml
- **Models & ZeroGPU Space:** https://huggingface.co/HumanityOpen
- **Fiscal Host / Open Collective:** https://opencollective.com/humanityai
- **API Endpoint (At-Cost, 0.00% Markup):** `https://api.humanityopen.ai/v1`
- **Public Expense Ledger:** [TRANSPARENCY.md](TRANSPARENCY.md) · [transparency_ledger.json](transparency_ledger.json)
- **1-Click Local Verification:** [`verifiche/verifica_1click_humanity.py`](verifiche/verifica_1click_humanity.py) (`$0.00` cloud cost)
- **1-Click Public `Humanity-2` Colab Worker:** [`notebooks/Humanity2_Colab_Worker_DiLoCo.ipynb`](notebooks/Humanity2_Colab_Worker_DiLoCo.ipynb)
- **Join the `Humanity-2` Community Mega-Cluster (`1 Person = ~1B Tokens/Month at €0`):** [Apply in 1 Click via GitHub Issue Form](https://github.com/humanityopen/humanity-1/issues/new?template=join-mega-cluster.yml) · [Certified Evidence Dossier](docs/MEGA_CLUSTER_1_PERSONA_1B_TOKEN.md) · [`node_contributor/humanity_node_cli.py`](node_contributor/humanity_node_cli.py)
- **License:** Apache 2.0 ([LICENSE](LICENSE))

---

## 1-Click Local Verification (Run in 5 Seconds, `$0.00` Cloud)

Verify the exact `Decimal` public ledger (`$174.2338 USD`), Paper #5 Dirac `Zn29+` defect proof, Paper #9 PubMed Central arithmetic cross-check, **`K5-SME2-FP32` `720`-round paired benchmark audit**, **`Humanity Phone v10` 3-tier BOM & verification integrity**, engineering invariants, and the full 5-test prepaid at-cost API gateway suite with zero external dependencies:

```bash
python3 -W error::ResourceWarning verifiche/verifica_1click_humanity.py
```

And to re-verify every SHA-256 digest of `K5-SME2-FP32` and run the full `Humanity Phone v10` ODE/RF/thermal physics engine (`numpy` + `scipy`):

```bash
(cd kernels/k5_arm_sme2 && shasum -a 256 -c impronte_k5.txt && shasum -a 256 -c dati.sha256 && python3 -W error::ResourceWarning verifica_k5.py serie/gara-* serie/replica-*)
python3 -W error::ResourceWarning hardware/humanity_phone_v10/verifica_ingegneristica_v10.py
```

---

## Why This Exists

Most frontier AI evaluations, inference routers, and model costs are black boxes. HumanityAI takes the opposite approach: every routing rule, cost calculation, kernel benchmark, distillation run, open-hardware simulation, and scientific paper is released with reproducible scripts, exact SHA-256 hashes, and an open expense ledger.

- **Zero venture capital (`€0.00`).** Independent, founder-bootstrapped, non-profit structure via Open Collective (`https://opencollective.com/humanityai`).
- **Zero markup on API compute (`0.00%`).** Users prepay credit and pay only raw upstream compute cost per token, exposed in response headers with hard `HTTP 402` budget cutoff.
- **Zero closed competitor APIs (`$0.00`) used to build our artifacts.** Every build, benchmark, and paper audit is documented with receipts.

---

## Official Technical Summaries & Reproducible Packs

- **Community Mega-Cluster (`1 Person = ~1B Tokens/Month at €0`, Zero-Trust 5-Gate Validator & 1-Click Join):** [docs/MEGA_CLUSTER_1_PERSONA_1B_TOKEN.md](docs/MEGA_CLUSTER_1_PERSONA_1B_TOKEN.md) · [`node_contributor/humanity_node_cli.py`](node_contributor/humanity_node_cli.py) · [Join Mega-Cluster Form](https://github.com/humanityopen/humanity-1/issues/new?template=join-mega-cluster.yml)
- **`Humanity-2` Open Distributed Cluster Architecture (DiLoCo + RLVR) & 1-Click Colab Worker:** [docs/HUMANITY_2_CLUSTER_ARCHITETTURA.md](docs/HUMANITY_2_CLUSTER_ARCHITETTURA.md) · [`notebooks/Humanity2_Colab_Worker_DiLoCo.ipynb`](notebooks/Humanity2_Colab_Worker_DiLoCo.ipynb)
- **Full Reproducible ARM SME2 Silicon Kernel `K5-SME2-FP32` (`6–0` medians, `720` paired rounds, C++/Assembly + SHA-256):** [`kernels/k5_arm_sme2/`](kernels/k5_arm_sme2/) · [docs/SUMMARY_K5_ARM_SME2.md](docs/SUMMARY_K5_ARM_SME2.md)
- **`Humanity Phone v10` Dual-Track 3-Tier Open Hardware Verification (`7/7 PASS`, 100% In-Stock MPN BOM, ODE Drop + RF + EU 13/13):** [`hardware/humanity_phone_v10/`](hardware/humanity_phone_v10/) · [v9 Baseline](docs/SUMMARY_HUMANITY_PHONE_V9.md)
- **`Humanity-1.5-Alpha` Decontaminated Distillation (`50.00% -> 92.50%` for `$6.41`):** [docs/SUMMARY_HUMANITY_1_5_ALPHA.md](docs/SUMMARY_HUMANITY_1_5_ALPHA.md)
- **`World Atlas 3D` Open Telemetry Workspace (ADS-B, AIS, satellites):** [docs/SUMMARY_WORLD_ATLAS_3D.md](docs/SUMMARY_WORLD_ATLAS_3D.md)
- **14 Verifiable Scientific Monographs (`877/877 PASS`):** [docs/SUMMARY_14_PAPERS.md](docs/SUMMARY_14_PAPERS.md)

---

## Verified Highlights (All Numbers Reproducible)

### 1. Humanity 1 Multi-Model Family (Pareto v14 + HyperToken v2.0)

OpenAI SDK-compatible routing across open-weight models (`1M` context, prompt caching, tool calling, streaming), audited with exact `Decimal` arithmetic across `35,376` logged traces (Paper #8):

| Profile | Role | AA v5.1.1 Lab Balanced* | Input / 1M tok | Cache Read / 1M tok | Output / 1M tok | Markup |
|---|---|---:|---:|---:|---:|---:|
| `humanity-1-apex` | Flagship reasoning & engineering (`FE3 18/18` at `$1.07`) | `76.91` | `$0.3905` | `$0.0427` | `$1.2542` | `0.00%` |
| `humanity-1-nova` | Daily workhorse (`FE3 18/18`) | `75.19` | `$0.1581` | `$0.0171` | `$0.5150` | `0.00%` |
| `humanity-1-pulse` | High-throughput balanced tier | `71.40` | `$0.0562` | `$0.0050` | `$0.2150` | `0.00%` |
| `humanity-1-spark` | Ultra-low-cost utility tier | `58.85` | `$0.0323` | `$0.0016` | `$0.1290` | `0.00%` |
| `humanity-1-vision` | Multimodal HD (`15/15` GDP.pdf v1.1) | — | `$0.3217` | `$0.0319` | `$1.2365` | `0.00%` |
| `humanity-1-core-local` | Offline local 56B Q4_K (`64K` ctx) | — | `$0.0000` | `$0.0000` | `$0.0000` | `0.00%` |

*\*Self-audited Dec 2026 on 105 runnable tasks, pending external Artificial Analysis certification.*

### 2. `Humanity-1.5-Alpha` (`+42.50 pt` for `$6.41`) & `Humanity-2` Open Distributed Cluster

- **`Humanity-1.5-Alpha`:** Compact `Qwen3-14B` LoRA (`r=32`, `alpha=64`, `bf16`) trained on `6,665` mechanically verified, 100% decontaminated examples (`0` 13-gram overlaps across `105` benchmark files / `748,424` indexed 13-grams). Pass@1 on `120` never-seen executable Python tasks rises from `50.00%` (`60/120`) to **`92.50%` (`111/120`)** (`95.00%` ID, `80.00%` pure OOD, `100.00%` dirty CSV + `Decimal`, `95.83%` `R2R-PA` abstention), cutting cost-per-pass `5.4×` (`-81.5%`) for `$6.4106` total Vast.ai GPU spend. See [docs/SUMMARY_HUMANITY_1_5_ALPHA.md](docs/SUMMARY_HUMANITY_1_5_ALPHA.md).
- **`Humanity-2`:** Scales this strictly decontaminated SFT + RLVR methodology to `Qwen/Qwen3-8B` (and `Mini-4B` edge) via asynchronous **DiLoCo** checkpoint relay across heterogeneous community/grant accelerators (`Kaggle 2×T4/P100`, `Google Colab T4/L4`, `Modal A100/L40S`, local Apple Silicon MLX, and grant targets Google TRC / EuroHPC Leonardo). See [docs/HUMANITY_2_CLUSTER_ARCHITETTURA.md](docs/HUMANITY_2_CLUSTER_ARCHITETTURA.md) or launch directly in Google Colab: [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/humanityopen/humanity-1/blob/main/notebooks/Humanity2_Colab_Worker_DiLoCo.ipynb)

### 3. ARM SME2 Silicon Kernel `K5-SME2-FP32` (`6–0` Medians, Full Sources & SHA-256)

Hand-tuned Apple M5 Max SME2.1 + NEON pure-FP32 kernel (`k5_sme2.S` + `humanity_k5_sme2_fp32.hpp`, `bl = 0`, zero BLAS/GPU in timed path), verified across `4` complete series / `720` paired rounds (`6/6` aggregate medians won vs Codex `CX` and `K4`, `437/720` official paired rounds vs `CX`, `p = 1.05e-8`, `5/5` pipeline stages faster, `0` official bit diffs across `47,185,920` floats; `23` exhaustive 1-ULP edge cases published openly for `K6`). Full source code, raw CSV traces, and SHA-256 manifests live in [`kernels/k5_arm_sme2/`](kernels/k5_arm_sme2/).

### 4. `Humanity Phone v9 -> v10` Certified Open Hardware (`7/7 PASS` on 3 Dual-Track Tiers)

Extending the `v9` baseline (`174` OpenCascade B-Rep solids with `0/15,051` clashes, KiCad 10 `ERC 0/0` / `DRC 0/0/0`, real `openEMS v0.37.0` 3D FDTD `4/4` antennas PASS, `40.45 °C @ 10 W` FVM thermal), **`Humanity Phone v10`** adds three honest Dual-Track tiers (**`H10-Uno`** `€168.40` 1-unit / `€71.85` @10k, **`H10-Due`** `€279.60` / `€162.40` @10k, **`H10-Spina`** `€722.80` Track A open-SoM / `€484.50` @10k), `39` real 100% in-stock MPN rows (`0` out-of-stock, `0` placeholder KIT codes), dual-density TPU+Poron bumper recovering bare-corner `1.50 m` drop (`37/37 PASS`, `1,263.5–1,422.7 g < 1,500 g` glass limit), dedicated `TPS63020` 5G modem buck-boost rail, `0` unverified NDA pins on Track A, and `13/13` EU regulatory mappings. Full verification script and BOM live in [`hardware/humanity_phone_v10/`](hardware/humanity_phone_v10/).

---

## Repository Layout

```text
.
├── gateway/
│   ├── gateway_at_cost.py                 # OpenAI-compatible 0.00% markup prepaid gateway (stdlib + SQLite WAL)
│   └── test_gateway_at_cost.py            # 5-test automated suite (-W error::ResourceWarning clean)
├── verifiche/
│   └── verifica_1click_humanity.py        # 1-click offline verification suite ($0.00 cloud, stdlib only)
├── kernels/
│   └── k5_arm_sme2/                       # Complete reproducible K5-SME2-FP32 C++/Assembly, 720-round CSVs & SHA-256
├── hardware/
│   └── humanity_phone_v10/                # Humanity Phone v10 3-tier verification script (7/7 PASS), real MPN BOM & 50-axis matrix
├── notebooks/
│   └── Humanity2_Colab_Worker_DiLoCo.ipynb # 1-click Apache-2.0 Google Colab worker for Humanity-2 DiLoCo training
├── node_contributor/
│   ├── humanity_node_cli.py               # Standalone Zero-Trust contributor CLI (Apple Silicon / CUDA / Cloud Free / CPU Verify)
│   └── validatore_contributi_associati.py # 5-gate Zero-Trust & anti-poisoning validator (SafeTensors-only, no pickle)
├── .github/
│   └── ISSUE_TEMPLATE/
│       └── join-mega-cluster.yml          # 1-click GitHub onboarding form for Humanity Mega-Cluster contributors
├── docs/
│   ├── MEGA_CLUSTER_1_PERSONA_1B_TOKEN.md # Certified evidence dossier: 1 person = ~1B tokens/month at €0 & 1->1,000 scaling
│   ├── HUMANITY_2_CLUSTER_ARCHITETTURA.md # Open 6-node DiLoCo + RLVR training architecture & grant scaling plan
│   ├── SUMMARY_K5_ARM_SME2.md
│   ├── SUMMARY_HUMANITY_1_5_ALPHA.md
│   ├── SUMMARY_HUMANITY_PHONE_V9.md
│   ├── SUMMARY_WORLD_ATLAS_3D.md
│   └── SUMMARY_14_PAPERS.md
├── transparency_ledger.json               # Machine-readable public expense ledger ($174.2338 USD)
├── TRANSPARENCY.md                        # Human-readable itemized ledger & fiscal governance
├── CONTRIBUTING.md
├── SECURITY.md
├── CODE_OF_CONDUCT.md
└── LICENSE                                # Apache License 2.0
```

---

## Quickstart: OpenAI-Compatible At-Cost API (`0.00%` Markup)

```python
from openai import OpenAI

client = OpenAI(
    base_url="https://api.humanityopen.ai/v1",
    api_key="hai_live_your_prepaid_key",
)

resp = client.chat.completions.create(
    model="humanity-1-nova",
    messages=[{"role": "user", "content": "Explain why SQLite WAL improves read/write concurrency."}],
)
print(resp.choices[0].message.content)
```

Every response returns transparent billing headers:
- `X-Humanity-Cost-USD`: exact raw compute cost deducted
- `X-Humanity-Markup`: `0.00%`
- `X-Humanity-Balance-Remaining-USD`: remaining prepaid balance (hard `HTTP 402` cutoff at `$0.00`, zero surprise bills)

---

## Financial Transparency

Total documented spend from project inception through **2026-12-28**: **`$174.23 USD`** (`$174.2338 USD` / `€160.30 EUR`, of which `$159.96` is the 2-year `.ai` domain registration and `$14.2738` is total AI cloud compute across distillation, SME2 kernel synthesis, reference-grade cinema v4, adversarial visual audits, and live black-box tests; `$0.00` on closed competitor APIs).

Inspect the full itemized ledger in [TRANSPARENCY.md](TRANSPARENCY.md) or [transparency_ledger.json](transparency_ledger.json).

---

## Governance, Contributing & Security

- **Fiscal Host & Open Collective:** https://opencollective.com/humanityai
- **Contributing:** see [CONTRIBUTING.md](CONTRIBUTING.md)
- **Security Policy & Vulnerability Reporting:** see [SECURITY.md](SECURITY.md) (`security@humanityopen.ai`)
- **Code of Conduct:** see [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)
- **License:** [Apache License 2.0](LICENSE)
