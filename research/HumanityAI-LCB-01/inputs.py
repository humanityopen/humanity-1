# Copyright 2026 HumanityAI
# SPDX-License-Identifier: Apache-2.0
"""Read a pinned local file. Only a fixed four-task selection reaches the checks."""
import base64
import hashlib
import io
import json
import os
import pickletools
import re
import stat
import zlib
from dataclasses import dataclass

REVISION = "0fe84c3912ea0c4d4a78037083943e8f0c4dd505"
SHA256 = "bb4c364f71921c4495a6ad15abe1a927350b720009f4933e2e71f8af0f6fd1f5"
SIZE = 134303240
LINES = 175
TASKS = ("abc392_f", "abc396_e", "abc397_d", "arc192_b")
PUBLIC_COUNTS = dict(zip(TASKS, (2, 3, 3, 3)))
LIMIT = 64 * 1024**2
NUMBER = re.compile(r"[+-]?[0-9]{1,40}")
ROW_PATTERN = re.compile(rb'"question_id"\s*:\s*"(?:' + b"|".join(t.encode() for t in TASKS) + rb')"')


class AuditError(ValueError):
    """Report a fixed reason, never a case or path."""


def require(condition, reason="Unexpected structure"):
    if not condition:
        raise AuditError(reason)


def reject_number(_):
    raise AuditError("Unexpected number type")


def unique_keys(items):
    mapping = dict(items)
    require(len(mapping) == len(items), "Duplicate keys")
    return mapping


def parse_json(s):
    try:
        return json.loads(s, object_pairs_hook=unique_keys, parse_float=reject_number,
                          parse_constant=reject_number)
    except Exception:
        raise AuditError("Invalid JSON container") from None


def inflate(s, limit=LIMIT):
    require(type(s) is str and 0 < len(s) <= 2 * LIMIT and 0 < limit <= LIMIT)
    try:
        coded = base64.b64decode(s, validate=True)
        require(base64.b64encode(coded).decode("ascii") == s)
        decoder = zlib.decompressobj()
        block = decoder.decompress(coded, limit + 1)
        require(len(block) <= limit and decoder.eof)
        require(not decoder.unconsumed_tail and not decoder.unused_data)
        return block
    except Exception:
        raise AuditError("Unsupported compressed representation") from None


def single_string(raw):
    """Parse exactly one Unicode string with optional framing. No pickle deserialization."""
    require(type(raw) is bytes and 0 < len(raw) <= LIMIT)
    expected = ["PROTO", "BINUNICODE", "MEMOIZE", "STOP"]
    ops = []
    value = None
    try:
        for code, arg, pos in pickletools.genops(io.BytesIO(raw)):
            op = code.name
            require(op in ("PROTO", "FRAME", "BINUNICODE", "MEMOIZE", "STOP"))
            require(len(ops) < 5)
            if op == "PROTO":
                require(pos == 0 and arg in (4, 5))
            elif op == "FRAME":
                require(pos == 2 and arg == len(raw) - 11)
                expected.insert(1, op)
            elif op == "BINUNICODE":
                require(value is None and type(arg) is str)
                require(pos + 5 + len(arg.encode("utf-8")) == len(raw) - 2)
                value = arg
            elif op == "STOP":
                require(pos == len(raw) - 1)
            ops.append(op)
        require(ops == expected and value is not None)
        return value
    except Exception:
        raise AuditError("Unsupported data container") from None


def select(path):
    """Hash the complete file before parsing. Check a second hash on the extraction pass."""
    require(path.is_file(), "Local regular file required")
    with path.open("rb") as f:
        info = os.fstat(f.fileno())
        require(stat.S_ISREG(info.st_mode) and info.st_size == SIZE, "Snapshot size mismatch")
        h = hashlib.sha256()
        for block in iter(lambda: f.read(1024**2), b""):
            h.update(block)
        require(h.hexdigest() == SHA256, "Snapshot hash mismatch")
        f.seek(0)
        rows = {}
        h = hashlib.sha256()
        for i, line in enumerate(f, 1):
            h.update(line)
            if ROW_PATTERN.search(line):
                obj = parse_json(line)
                task = obj["question_id"]
                require(task in TASKS and task not in rows and obj["platform"] == "atcoder")
                labels = ()
                if task == "arc192_b":
                    # The pinned title supplies the two allowed labels in player order.
                    found = re.findall(r"\b([A-Za-z]+)\s+VS\.?\s+([A-Za-z]+)\b",
                                       obj["question_title"], flags=re.I | re.ASCII)
                    require(len(found) == 1)
                    labels = tuple(w.lower() for w in found[0])
                    require(labels[0] != labels[1])
                rows[task] = (labels, obj["public_test_cases"], obj["private_test_cases"])
                del obj
        require(i == LINES and set(rows) == set(TASKS) and h.hexdigest() == SHA256,
                "Snapshot or selection changed")
    return rows


def numbers(s):
    tokens = s.split()
    require(s.isascii() and tokens and all(map(NUMBER.fullmatch, tokens)), "Non-integer token")
    return tuple(map(int, tokens))


def groups(path, reverse=False):
    """Expose raw strings only to the local comparison loop in memory."""
    rows = select(path)
    for task in sorted(TASKS, reverse=reverse):
        labels, public, private = rows[task]
        for pool in (("private", "public") if reverse else ("public", "private")):
            text = public if pool == "public" else single_string(inflate(private))
            cases = parse_json(text)
            require(type(cases) is list)
            require(len(cases) == (PUBLIC_COUNTS[task] if pool == "public" else 40))
            del text
            for case in cases:
                require(type(case) is dict and set(case) == {"input", "output", "testtype"})
                require(case["testtype"] == "stdin" and all(type(v) is str for v in case.values()))
            yield task, pool, labels, cases
            del cases


def fields(task, labels, case):
    s, t = case["input"], case["output"]
    values = numbers(s)
    lines = s.strip().splitlines()
    if task == "abc396_e":
        require(len(values) >= 2 and len(lines) == 1 + values[1] and len(lines[0].split()) == 2)
        require(all(len(line.split()) == 3 for line in lines[1:]))
    elif task == "abc397_d":
        require(len(lines) == 1)
    else:
        require(len(lines) == 2 and len(lines[0].split()) == 1 and len(lines[1].split()) == values[0])
    require(t.isascii() and len(t.strip().splitlines()) == 1, "Output shape mismatch")
    if task == "arc192_b":
        name = t.strip().lower()
        require(name in labels, "Invalid player label")
        return values, (labels.index(name),)
    return values, numbers(t)


@dataclass(frozen=True)
class Assessment:
    # Excluded weights carry a separate diagnostic for the 30-bit extension.
    state: str               # one, many, none or undefined
    reference_ok: bool
    violations: int = 0      # Counts of position or weight violations.
    differs: bool = False    # Valid, but different from the chosen optimal witness.
    signal: str = ""         # Fixed aggregate category, with no case text.

