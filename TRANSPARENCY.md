# Financial & Operational Transparency

**Last updated:** 2026-12-28  
**Machine-readable ledger:** [`transparency_ledger.json`](transparency_ledger.json)  
**Public web view:** https://humanityopen.ai/transparency/  
**Open Collective profile:** https://opencollective.com/humanityai

HumanityAI publishes every external euro and dollar spent to build, train, audit, and host the project. No hidden cloud bills, no venture capital, no secret API subsidies.

## Summary Totals (Inception through 2026-12-28)

| Metric | Verified Amount |
|---|---:|
| **Total Documented Spend (incl. 2-year `.ai` domain)** | **`$174.2338 USD`** (`€160.30`) |
| **Total AI Compute Only** (training + kernels + benchmarks + cinema v4 + audits) | **`$14.2738 USD`** (`€13.13`) |
| **Closed Competitor APIs** (OpenAI / Anthropic / Google) | **`$0.0000 USD`** |
| **API User Markup** (`api.humanityopen.ai/v1`) | **`0.00%`** (at-cost pass-through) |
| **Venture Capital / Equity Funding** | **`€0.00`** |
| **Infrastructure Hosting** (Cloudflare DNS, Pages, WAF, Email Routing) | **`€0.00/year`** |

## Itemized Expense Ledger

| Date | Category | Description | Provider | Receipt / Reference | Amount (USD) |
|---|---|---|---|---|---:|
| 2026-12-27 | Domain | `humanityopen.ai` registration (2 years, DNSSEC + WHOIS privacy) | Spaceship | Order 2026-12-27 (2y `.ai`) | `$159.9600` |
| 2026-12-27 | GPU Training | Vast.ai A100 80GB boot test (`Humanity-1.5-Alpha`) | Vast.ai | Pod `68370179` (destroyed, 0 residual) | `$0.0583` |
| 2026-12-27 | GPU Training | Diagnostic Run #1 (`Qwen3-14B` LoRA, A100 80GB) | Vast.ai | Pod `68370999` (destroyed) | `$2.9426` |
| 2026-12-28 | GPU Training | Final Run #2 (`Humanity-1.5-Alpha`: 50% -> 92.50% on 120 tasks, 513.88 MB weights) | Vast.ai | Pod `68395689` (destroyed; total `$6.4106`) | `$3.4097` |
| 2026-12-27 | Silicon Research | ARM SME2 `K5` FP32 kernel research & synthesis on Apple M5 Max | Hugging Face PRO | `ledger_k5_sme2_hf_pro` | `$0.4034` |
| 2026-12-27 | Benchmarks | Artificial Analysis black-box tests (v1 + v2, 48 live runs) | Hugging Face PRO | `sha256:d30777b9f0ca5f60` + `4dfab6471d2a3e93` | `$0.3451` |
| 2026-12-28 | Site & Video | Site v5/v6 (8 languages) + Cinema video v1/v2 via Humanity 1 | Hugging Face PRO | `sha256:f878d61d` + `bd7c548b` + `b95049132734` | `$0.1495` |
| 2026-12-28 | Neural Media | Neural Media v3 (ACE-Step 1.5 + Wan 2.2 on A100 + HF PRO) | Vast.ai + HF PRO | Pod `68419246` (`$0.6721`) + HF (`$0.0067`) | `$0.6788` |
| 2026-12-28 | Cinema v4 GPU | Reference-Grade Cinema Film v4 (1× H100 NVL 94GB, 83.55 min, FLUX.1-dev + Wan 2.2 + YuE2) | Vast.ai | Pod `68431042` (destroyed, 0 residual) | `$5.9545` |
| 2026-12-28 | Cinema v4 Regia | Cinema v4 direction on Humanity 1 | Hugging Face PRO | `regia_reference_v4_h1` | `$0.1301` |
| 2026-12-28 | RSI Audit | Recursive cycles & non-saturating adversarial visual judge (Sessions #1–#3 + 4 blind A/B) | Hugging Face PRO | `valutazioni_avversariali_v2` | `$0.1838` |
| 2026-12-27 | Audit | 1:1 Switch-Off audit & live A/B tests | Hugging Face PRO | `sha256:4c72888205b05194` + `8fe0bfb26afe8ce1` | `$0.0180` |
| 2026-12-28 | Competitor APIs | Closed competitor API calls (OpenAI / Anthropic / Google) | None | Audit manifest: 0 calls | `$0.0000` |
| 2026-12-28 | Infrastructure | DNS, Cloudflare Pages, 5 `@humanityopen.ai` addresses, WAF, DDoS | Cloudflare Free | Active zone | `$0.0000` |
| 2026-12-28 | Local Compute | 24/7 verification, 14 papers (`877/877 PASS`), Phone v9, World Atlas 3D, CVE Sentinel | Founder M5 Max | Founder-owned hardware | `$0.0000` |

## Fiscal Hosting & Donation Governance

HumanityAI adopts fiscal hosting via **Open Source Collective** (`https://opencollective.com/humanityai`) so every community contribution, research grant, and infrastructure reimbursement is publicly auditable by anyone. No funds are distributed as private profit; every surplus dollar goes strictly to open GPU compute, model weights, public verification, and open-source contributors.

Run `python3 -W error::ResourceWarning verifiche/verifica_1click_humanity.py` at any time to verify every sum in `transparency_ledger.json` with exact `Decimal` arithmetic.
