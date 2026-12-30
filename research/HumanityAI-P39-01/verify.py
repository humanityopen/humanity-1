# Copyright 2026 HumanityAI
# SPDX-License-Identifier: Apache-2.0
"""Recompute the P39.L comparisons from aggregate statistics, offline."""
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parent
FILES = ("LICENSES/Apache-2.0.txt", "LICENSES/CC-BY-4.0.txt", "NOTICE.md",
         "README.en.md", "README.md", "data/costs.csv", "data/language.csv",
         "results.json", "test_verify.py", "verify.py")
LANG = {"it": (6, 10862), "en": (5, 10162)}
SEEDS = ("3811", "4057", "6923")
INIT = tuple("init" + s for s in SEEDS)
FIN = tuple("fin" + s for s in SEEDS)
REF = ("wb4", "wb12", "kn12")
METHOD = REF + INIT + FIN
# A full unit in the last published place covers rounding and conversion.
COST_E = Q(1, 10**7)
ORDER_E = Q(1, 10**5)


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def read(name):
    p = ROOT / name
    need(p.resolve() == p and p.is_file() and 0 < p.stat().st_size <= 100000,
         "Invalid package file")
    return p.read_bytes()


def checked():
    rows = read("SHA256SUMS").decode("ascii").splitlines()
    need(len(rows) == len(FILES), "Manifest size")
    files = {}
    for name, row in zip(FILES, rows):
        data = read(name)
        need(row == sha256(data).hexdigest() + "  " + name, "Checksum " + name)
        files[name] = data
    return files


def parse_table(blob, columns):
    need(blob.endswith(b"\n") and b"\r" not in blob, "Expected LF")
    table = blob[:-1].decode("ascii").split("\n")
    need(table[0] == ",".join(columns), "CSV header")
    rows = [r.split(",") for r in table[1:]]
    need(all(len(v) == len(columns) for v in rows), "CSV width")
    return rows


def number(s, digits):
    pattern = r"(?:0|[1-9][0-9]{0,6})"
    if digits:
        pattern += r"\.[0-9]{%d}" % digits
    need(re.fullmatch(pattern, s), "Expected unsigned fixed-point number")
    return Q(s) if digits else int(s)


def inputs(costs, language):
    blocks = {lang: [] for lang in LANG}
    totals = {lang: {} for lang in LANG}
    for lang, *fields in parse_table(costs, ("lang",) + METHOD):
        need(lang in LANG, "Language")
        row = dict(zip(METHOD, (number(x, 7) for x in fields)))
        need(all(COST_E < x < 100 for x in row.values()), "Cost range")
        need(row not in blocks[lang], "Repeated group")
        blocks[lang].append(row)
    header = ("lang", "method", "documents", "bytes", "bits", "order_wins", "order_macro")
    for lang, key, d, b, t, w, a in parse_table(language, header):
        need(lang in LANG and key in METHOD and key not in totals[lang], "Coverage")
        bits, wins, share = number(t, 3), number(w, 0), number(a, 5)
        need(number(d, 0) == 100 and number(b, 0) == LANG[lang][1], "Units")
        need(0 <= wins <= 100 and 0 <= share <= 1, "Order range")
        group = [r[key] for r in blocks[lang]]
        need(group and min(group) - COST_E < bits / LANG[lang][1] < max(group) + COST_E,
             "Pooled rate outside group range")
        totals[lang][key] = (bits, wins, share)
    for lang in LANG:
        need(len(blocks[lang]) == LANG[lang][0], "Group count")
        need(set(totals[lang]) == set(METHOD), "Missing method")
    return blocks, totals


def mean(values):
    seq = list(values)
    need(seq, "Empty mean")
    return sum(seq, Q(0)) / len(seq)


def show(value, digits=6):
    """Fixed decimal, round nearest, ties away from zero. Never used in decisions."""
    scale = 10**digits
    n = int(abs(value) * scale + Q(1, 2))
    sign = "-" if value < 0 and n else ""
    return sign + str(n // scale) + "." + str(n % scale).zfill(digits)


def omit_one(values):
    need(len(values) >= 2, "Need two groups")
    total = sum(values)
    return [(total - v) / (len(values) - 1) for v in values]


def reduction(model, baseline):
    return 100 * (baseline - model) / baseline


def contrast(blocks, ref):
    """Positive gap means a cheaper decoder. Same rows stay paired throughout."""
    baseline = mean(row[ref] for row in blocks)
    costs = [mean(row[k] for k in FIN) for row in blocks]
    model = mean(costs)
    gaps = [row[ref] - value for row, value in zip(blocks, costs)]
    left = omit_one(gaps)
    by_seed = [baseline - mean(row[k] for row in blocks) for k in FIN]
    crossed = [gap for seed in FIN
               for gap in omit_one([r[ref] - r[seed] for r in blocks])]
    error = 2 * COST_E
    lo = reduction(model + COST_E, baseline - COST_E)
    hi = reduction(model - COST_E, baseline + COST_E)
    return {
        "saving_pct": show(reduction(model, baseline)),
        "saving_pct_rounding_bounds": [show(lo - Q(1, 10**7), 8), show(hi + Q(1, 10**7), 8)],
        "saving_bpb": show(mean(gaps)),
        "by_seed_saving_bpb": [show(x) for x in by_seed],
        "groups_decoder_cheaper": sum(x > error for x in gaps),
        "groups_decoder_costlier": sum(x < -error for x in gaps),
        "groups_unresolved": sum(abs(x) <= error for x in gaps),
        "omit_one_saving_bpb_range": [show(min(left)), show(max(left))],
        "all_seeds_costlier": max(by_seed) < -error,
        "costlier_after_every_omission": max(left) < -error,
        "seed_by_omission_count": len(crossed),
        "seed_by_omission_costlier": sum(gap < -error for gap in crossed),
        "seed_by_omission_saving_bpb_range": [show(min(crossed)), show(max(crossed))],
    }


def original_checks(rows, summary):
    def macro(k):
        return mean(r[k] for r in rows)

    base = macro("wb4")
    trained = mean(macro(k) for k in FIN)
    gaps = [r["wb4"] - mean(r[k] for k in FIN) for r in rows]
    return {
        "four_or_more_groups": len(rows) >= 4,
        "each_beats_own_init": all(macro(a) - macro(b) > 2 * COST_E for a, b in zip(INIT, FIN)),
        "each_beats_wb4": all(base - macro(k) > 2 * COST_E for k in FIN),
        "at_least_2pct_vs_wb4": reduction(trained + COST_E, base - COST_E) >= 2,
        "stays_ahead_omitting_each_group": min(omit_one(gaps)) > 2 * COST_E,
        "each_order_above_third": all(summary[k][2] - ORDER_E > Q(1, 3) for k in FIN),
    }

def report(costs, language):
    blocks, summary = inputs(costs, language)
    by_language = {}
    for lang, (groups, size) in LANG.items():
        rows, totals = blocks[lang], summary[lang]
        checks = original_checks(rows, totals)
        against = {k: contrast(rows, k) for k in REF}
        kn = against["kn12"]
        order = mean(totals[k][2] for k in FIN)

        def rates(keys):
            return {
                "bpb": show(mean(mean(r[k] for r in rows) for k in keys)),
                "order_rate": show(mean(totals[k][2] for k in keys)),
                "pooled_bpb": show(mean(totals[k][0] for k in keys) / size),
                "pooled_order_rate": show(mean(totals[k][1] for k in keys) / 100),
            }

        methods = {k: rates((k,)) for k in METHOD}
        methods["trained_mean"] = rates(FIN)
        by_language[lang] = {
            "groups": groups, "documents": 100, "bytes": size,
            "rates": methods, "trained_mean_vs": against,
            "original_numeric_checks": checks, "original_checks_pass": all(checks.values()),
            "kn12_better_all_seeds_and_every_omission":
                kn["all_seeds_costlier"] and kn["costlier_after_every_omission"],
            "kn12_order_above_trained_mean": totals["kn12"][2] - order > 2 * ORDER_E,
        }

    def pooled(keys):
        return show(mean(sum(summary[l][k][0] for l in LANG) for k in keys)
                    / sum(size for _, size in LANG.values()))

    all_costs = {k: pooled((k,)) for k in REF}
    all_costs["trained_mean"] = pooled(FIN)
    return {"package": "HumanityAI-P39-01", "languages": by_language,
            "pooled_bpb_both_languages": all_costs}


def encode(obj):
    return (json.dumps(obj, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("ascii")


def main(argv):
    need(argv in ([], ["--json"]), "Usage: python3 -IBS verify.py [--json]")
    files = checked()
    out = report(files["data/costs.csv"], files["data/language.csv"])
    data = encode(out)
    need(data == files["results.json"], "Recomputed totals differ")
    if argv:
        sys.stdout.buffer.write(data)
        return
    print("HumanityAI-P39-01 / OK")
    print("        bits per byte (lower is better)       decoder saving (%)")
    print("        WB4       trained   WB12      KN12      vs WB4       vs KN12")
    for lang, row in out["languages"].items():
        rates, vs = row["rates"], row["trained_mean_vs"]
        cols = [rates[k]["bpb"] for k in ("wb4", "trained_mean", "wb12", "kn12")]
        print(lang.upper() + "     " + "  ".join(cols) + "   "
              + vs["wb4"]["saving_pct"].rjust(10) + "   " + vs["kn12"]["saving_pct"].rjust(10))
    for lang, row in out["languages"].items():
        print(lang.upper(), "original numerical checks =", row["original_checks_pass"],
              "| KN12 cheaper for each seed and each omission of a group from the mean =",
              row["kn12_better_all_seeds_and_every_omission"])


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (ValueError, OSError) as exc:
        sys.exit("Verification failed: " + (str(exc) if isinstance(exc, ValueError) else "file access"))

