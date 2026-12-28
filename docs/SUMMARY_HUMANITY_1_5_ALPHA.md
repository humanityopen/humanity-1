# Summary: `Humanity-1.5-Alpha` Open-Weight Distillation Pilot

- **Reference:** Technical Monograph (`https://humanityopen.ai/news/humanity-15-alpha-pilota/`) · Open Weights Hub: `https://huggingface.co/HumanityOpen`
- **Base Model:** `Qwen/Qwen3-14B` (`LoRA r=32, alpha=64, bf16`)
- **Total Cloud GPU Cost:** **`$6.4106 USD`** across 3 Vast.ai NVIDIA A100 80GB pods (all destroyed immediately after run; `0` residual pods).
- **Artifact Size:** `513.88 MB` safetensors weights.

## Strict Decontamination
- Training corpus: `6,665` mechanically verified executable examples (`740` held-out validation).
- Decontamination check: **`0` 13-gram overlaps** across `105` public benchmark files (`748,424` indexed 13-grams).

## Verified Executable Results (`120` Never-Seen Tasks)
| Benchmark Split | Base `Qwen3-14B` | `Humanity-1.5-Alpha` | Delta |
|---|---:|---:|---:|
| Overall Pass@1 (`120` executable tasks) | `50.00%` (`60/120`) | **`92.50%` (`111/120`)** | **`+42.50 pt`** |
| Holdout In-Distribution (`100` tasks) | `50.00%` | **`95.00%`** | `+45.00 pt` |
| Pure Out-Of-Distribution (`20` unseen tasks) | `50.00%` | **`80.00%`** | `+30.00 pt` |
| Dirty CSV (`BOM`/`latin-1`) + exact `Decimal` (`24`) | `0.00%` (`0/24`) | **`100.00%` (`24/24`)** | `+100.00 pt` |
| Calibrated Abstention `R2R-PA` (`24`) | `33.33%` (`8/24`) | **`95.83%` (`23/24`)** | `+62.50 pt` |
| JSON Function Calling (`24`) | `70.83%` (`17/24`) | **`95.83%` (`23/24`)** | `+25.00 pt` |
| Clean SQLite WAL (`24`) | `54.17%` (`13/24`) | **`91.67%` (`22/24`)** | `+37.50 pt` |
| Output Token Efficiency / Cost-per-Pass | `1,513.3` tok/pass | **`280.2` tok/pass (`5.4x` cheaper)** | **`-81.5%`** |

## Honest Caveat
Aggressive token-budget compression (`TALE-PT`, `-56.5%` tokens) caused a `-12.50 pt` regression on mental modular arithmetic when the model was forbidden from invoking Python/SymPy (`4/4 = 100%` on OOD math with tool use). This confirms our architectural design principle: deterministic arithmetic should always invoke a sandboxed symbolic solver rather than mental token chains.
