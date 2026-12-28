# Humanity 1

Open, verifiable AI engineering, ARM SME2 silicon kernels, open telemetry (`World Atlas 3D`), certified open hardware (`Humanity Phone v9`), and reproducible scientific research.

- **Website:** https://humanityopen.ai
- **RSS Feed:** https://humanityopen.ai/feed.xml
- **Models & ZeroGPU Space:** https://huggingface.co/HumanityOpen
- **Fiscal Host / Open Collective:** https://opencollective.com/humanityai
- **API Endpoint (At-Cost, 0.00% Markup):** `https://api.humanityopen.ai/v1`
- **Public Expense Ledger:** [TRANSPARENCY.md](TRANSPARENCY.md) · [transparency_ledger.json](transparency_ledger.json)
- **1-Click Local Verification:** [`verifiche/verifica_1click_humanity.py`](verifiche/verifica_1click_humanity.py) (`$0.00` cloud cost)
- **License:** Apache 2.0 ([LICENSE](LICENSE))

---

## 1-Click Local Verification (Run in 5 Seconds, `$0.00` Cloud)

Verify the exact `Decimal` public ledger (`$174.2338 USD`), Paper #5 Dirac `Zn29+` defect proof, Paper #9 PubMed Central arithmetic cross-check, engineering invariants, and the full 5-test prepaid at-cost API gateway suite with zero external dependencies:

```bash
python3 -W error::ResourceWarning verifiche/verifica_1click_humanity.py
```

---

## Why This Exists

Most frontier AI evaluations, inference routers, and model costs are black boxes. HumanityAI takes the opposite approach: every routing rule, cost calculation, kernel benchmark, distillation run, open-hardware simulation, and scientific paper is released with reproducible scripts, exact SHA-256 hashes, and an open expense ledger.

- **Zero venture capital (`€0.00`).** Independent, founder-bootstrapped, non-profit structure via Open Collective (`https://opencollective.com/humanityai`).
- **Zero markup on API compute (`0.00%`).** Users prepay credit and pay only raw upstream compute cost per token, exposed in response headers with hard `HTTP 402` budget cutoff.
- **Zero closed competitor APIs (`$0.00`) used to build our artifacts.** Every build, benchmark, and paper audit is documented with receipts.

---

## Official Technical Summaries

- **ARM SME2 Silicon Kernel `K5-SME2-FP32` (`6–0` independent replication):** [docs/SUMMARY_K5_ARM_SME2.md](docs/SUMMARY_K5_ARM_SME2.md)
- **`Humanity-1.5-Alpha` Decontaminated Distillation (`50.00% -> 92.50%` for `$6.41`):** [docs/SUMMARY_HUMANITY_1_5_ALPHA.md](docs/SUMMARY_HUMANITY_1_5_ALPHA.md)
- **`Humanity Phone v9` Certified Open Hardware (`6/6` tracks PASS, `$0.00` closed API):** [docs/SUMMARY_HUMANITY_PHONE_V9.md](docs/SUMMARY_HUMANITY_PHONE_V9.md)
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

### 2. Humanity-1.5-Alpha Open-Weight Pilot (`+42.50 pt` for `$6.41`)

Compact `Qwen3-14B` LoRA (`r=32`, `alpha=64`, `bf16`) trained on `6,665` mechanically verified, 100% decontaminated examples (`0` 13-gram overlaps across `105` benchmark files / `748,424` indexed 13-grams). Pass@1 on `120` never-seen executable Python tasks rises from `50.00%` (`60/120`) to **`92.50%` (`111/120`)** (`95.00%` ID, `80.00%` pure OOD, `100.00%` dirty CSV + `Decimal`, `95.83%` `R2R-PA` abstention), cutting cost-per-pass `5.4×` (`-81.5%`) for `$6.4106` total Vast.ai GPU spend. See [docs/SUMMARY_HUMANITY_1_5_ALPHA.md](docs/SUMMARY_HUMANITY_1_5_ALPHA.md).

### 3. ARM SME2 Silicon Kernel `K5-SME2-FP32` (`6–0` Independent Replication)

Hand-tuned Apple M5 Max SME2 FP32 kernel independently replicated across `720` paired rounds (`438/720` won vs Codex `CX`, `516/720` vs `K4`, `6/6` aggregate medians, `5/5` pipeline stages faster, `0` official bit diffs, `23` exhaustive 1-ULP edge cases published openly for `K6`). See [docs/SUMMARY_K5_ARM_SME2.md](docs/SUMMARY_K5_ARM_SME2.md).

### 4. Humanity Phone v9 Certified Open Hardware (`6/6` Tracks PASS)

Verified locally at `$0.00` closed-API spend: **`174` OpenCascade B-Rep solids** (`0` clashes across `15,051` pairs), bilateral **GD&T `10,000` Monte Carlo `9/9` PASS** (optical tilt WC `0.0477° <= 0.05°`), **KiCad 10 8L HDI** sub-board (`ERC 0/0`, `DRC 0/0/0`), real **`openEMS v0.37.0` 3D FDTD `4/4` antennas PASS**, 3D FVM thermal **`40.45 °C @ 10 W`**, and 68-row real MPN BOM (`$555.26 @ 10k`, `0` KIT placeholders). See [docs/SUMMARY_HUMANITY_PHONE_V9.md](docs/SUMMARY_HUMANITY_PHONE_V9.md).

---

## Repository Layout

```text
.
├── gateway/
│   ├── gateway_at_cost.py          # OpenAI-compatible 0.00% markup prepaid gateway (stdlib + SQLite WAL)
│   └── test_gateway_at_cost.py     # 5-test automated suite (-W error::ResourceWarning clean)
├── verifiche/
│   └── verifica_1click_humanity.py # 1-click offline verification suite ($0.00 cloud)
├── docs/
│   ├── SUMMARY_K5_ARM_SME2.md
│   ├── SUMMARY_HUMANITY_1_5_ALPHA.md
│   ├── SUMMARY_HUMANITY_PHONE_V9.md
│   ├── SUMMARY_WORLD_ATLAS_3D.md
│   └── SUMMARY_14_PAPERS.md
├── transparency_ledger.json        # Machine-readable public expense ledger ($174.2338 USD)
├── TRANSPARENCY.md                 # Human-readable itemized ledger & fiscal governance
├── CONTRIBUTING.md
├── SECURITY.md
├── CODE_OF_CONDUCT.md
└── LICENSE                         # Apache License 2.0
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
