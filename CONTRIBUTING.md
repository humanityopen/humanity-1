# Contributing to Humanity 1

Thank you for your interest in contributing to HumanityAI (`humanityopen.ai`). We welcome independent researchers, systems engineers, benchmark auditors, and open-hardware contributors.

## Core Principles

1. **Verifiability over hype.** Every performance, accuracy, or cost claim must come with a deterministic reproduction script, explicit seeds, and honest reporting of failure cases or edge limits.
2. **Clean execution.** All Python scripts and tests must run cleanly under:
   ```bash
   python3 -W error::ResourceWarning -m unittest
   ```
   Unclosed sockets, SQLite connections, or file handles are treated as bugs.
3. **Zero hidden markup & zero private data leaks.** Never commit API keys, personal tokens, `.sqlite` runtime databases, or non-public datasets.

## How to Contribute

1. **Report bugs or benchmark defects:** open an issue with the exact input, command, environment (OS, CPU/GPU, Python/compiler version), and expected vs. observed output.
2. **Reproduce a paper or kernel:** run one of the 1-click verification scripts or `K5-SME2-FP32` benchmarks on your hardware and share the signed log or SHA-256 verification summary.
3. **Submit a Pull Request:**
   - Fork `https://github.com/humanityopen/humanity-1` and create a focused branch (`fix/...`, `feat/...`, `paper/...`).
   - Keep commits small and descriptive.
   - Include unit tests covering both normal paths and error paths (e.g., invalid input, zero balance, replay protection).
   - Ensure all license headers remain compatible with **Apache 2.0**.

## Licensing of Contributions

By submitting a contribution to this repository, you agree that your contribution will be licensed under the **Apache License 2.0** (see [LICENSE](LICENSE)).

## Contact

- General & research coordination: `info@humanityopen.ai`
- Security disclosures: `security@humanityopen.ai`
