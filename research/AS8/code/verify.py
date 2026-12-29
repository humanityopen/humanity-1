"""Verify the offline package. Optional numerical checks never start a fit.
Copyright 2026 HumanityAI. SPDX-License-Identifier: Apache-2.0
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def require(test, message):
    if not test:
        raise ValueError(message)


def verify_manifest(folder):
    manifest = folder / "SHA256SUMS.txt"
    require(not manifest.is_symlink() and manifest.is_file(), "missing digest list")
    files = set()
    for line in manifest.read_text(encoding="ascii").splitlines():
        digest, name = line.split("  ", 1)
        p = folder / name
        require(not p.is_symlink() and p.is_file() and p.resolve().is_relative_to(folder)
                and p.relative_to(folder).as_posix() == name and ".." not in p.parts
                and p != manifest and name not in files, "invalid manifest entry")
        require(hashlib.sha256(p.read_bytes()).hexdigest() == digest, "changed file " + name)
        files.add(name)
    require(files, "empty manifest")
    print(f"{folder.name}: {len(files)} verified files", flush=True)


def run(script, expected=None, numeric=False):
    cmd = [sys.executable, "-B"]
    if not numeric:
        cmd.extend(["-I", "-S"])
    result = subprocess.run(cmd + [script], cwd=ROOT, check=True, stdout=subprocess.PIPE)
    if expected is not None:
        require(json.loads(result.stdout) == json.loads((ROOT / expected).read_bytes()),
                "different numerical result for " + script)
    print("OK", script, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--numpy", action="store_true", help="also replay both studies using NumPy")
    p.add_argument("--torch", action="store_true", help="also verify CPU choices using PyTorch")
    options = p.parse_args()
    verify_manifest(ROOT)
    verify_manifest(ROOT / "data")
    run("code/tests.py")
    run("code/audit.py", "results/audit.json")
    if options.numpy:
        run("code/replay.py", "results/replay.json", True)
        run("code/orders.py", "results/orders.json", True)
        run("validation/AS8-02/validate.py", "validation/AS8-02/report.json", True)
    if options.torch:
        run("code/torch_policy.py", numeric=True)
