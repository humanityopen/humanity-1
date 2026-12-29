#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Modified by HumanityAI on 2026-12-29 to scope the checks and reconcile the public cash ledger.
"""HumanityAI local consistency checks.

Use --ledger-only to reconcile the public USD receipt rows, daily totals and
reported account relationships. No other check or subprocess runs in this mode.
A pass establishes internal arithmetic consistency only. It cannot authenticate
receipts, determine the completeness of a statement or establish legal status.

The full suite also recalculates three illustrations from fixed inputs, inspects
the archived K5 runs, Phone v10 tables and notebook structure, and invokes
gateway unit tests unless --skip-gateway is used. Illustrations are listed
separately. They do not authenticate the numbers supplied to the formulas.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import subprocess
import sys
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _unique_keys(items: list) -> dict:
    obj = dict(items)
    _require(len(obj) == len(items), "duplicate JSON key")
    return obj


def _amount(raw: str, places: int = 2) -> Decimal:
    # Amounts in this export are decimal strings, never binary floats.
    _require(type(raw) is str and re.fullmatch(rf"-?(0|[1-9][0-9]{{0,11}})\.[0-9]{{{places}}}", raw),
             "invalid amount or decimal scale")
    value = Decimal(raw)
    _require(not (value.is_zero() and value.is_signed()), "negative zero")
    return value


def _day(raw: str) -> str:
    _require(type(raw) is str and date.fromisoformat(raw).isoformat() == raw, "invalid calendar date")
    return raw


def _account_checks(rows: list, credits: dict) -> list:
    """Check only the relationships reported for these account snapshots."""
    _require(isinstance(rows, list) and all(isinstance(r, dict) for r in rows), "invalid accounts")
    accounts = {r["provider"]: r for r in rows}
    _require(len(accounts) == len(rows) and set(accounts) == {"Hugging Face", "Vast.ai", "RunPod", "Modal"},
             "missing, repeated or unsupported account")
    _require(set(credits) == {"Hugging Face", "Vast.ai"}, "unsupported purchase account")

    def read(record, field, places=2):
        value = _amount(record[field], places)
        _require(value >= 0, "negative account amount")
        return value

    hf = accounts["Hugging Face"]
    _require(read(hf, "purchased") == credits["Hugging Face"]
             == read(hf, "remaining") + read(hf, "charged_to_credit"), "credit mismatch for Hugging Face")
    _require(read(hf, "usage") == read(hf, "included") + read(hf, "charged_to_credit")
             == read(hf, "inference") + read(hf, "zero_gpu"), "usage mismatch for Hugging Face")
    vast = accounts["Vast.ai"]
    _require(read(vast, "purchased") == credits["Vast.ai"]
             == read(vast, "remaining", 4) + read(vast, "balance_delta_estimate", 4),
             "conditional balance estimate mismatch for Vast.ai")
    pod = accounts["RunPod"]
    _require(read(pod, "opening_observed", 4)
             == read(pod, "remaining", 4) + read(pod, "balance_delta_estimate", 4),
             "balance difference mismatch for RunPod")
    modal = accounts["Modal"]
    _require(read(modal, "usage") == read(modal, "included") + read(modal, "pending"),
             "pending amount mismatch for Modal")
    return sorted(accounts)


def check_transparency_ledger() -> dict:
    """Recalculate the version 13.0 export. Do not fetch receipts or visit providers."""
    ledger_path = REPO_ROOT / "transparency_ledger.json"
    payload = ledger_path.read_bytes()
    data = json.loads(payload.decode("utf-8"), object_pairs_hook=_unique_keys)
    _require(isinstance(data, dict) and data["version"] == "13.0" and data["currency"] == "USD"
             and data["basis"] == "documented_receipts_and_separate_account_snapshots",
             "unsupported ledger format, currency or accounting basis")
    start, end = _day(data["period_start"]), _day(data["updated_at"])
    _require(start <= end, "reversed reporting period")
    receipts, totals = data["receipts"], data["totals"]
    _require(isinstance(receipts, list) and receipts, "missing receipt rows")
    _require(isinstance(data["net_by_date"], dict) and isinstance(totals, dict), "invalid summaries")
    days, credits = {}, {}
    amounts = dict.fromkeys(("addebito", "rimborso", "ricarica", "abbonamento", "dominio"), Decimal(0))
    gross = Decimal(0)
    for row in receipts:
        _require(isinstance(row, dict) and set(row) == {"provider", "date", "category", "amount_usd"},
                 "invalid receipt fields")
        day, provider, category = _day(row["date"]), row["provider"], row["category"]
        _require(start <= day <= end and isinstance(provider, str) and provider.strip(), "invalid day or provider")
        value = _amount(row["amount_usd"])
        _require(category in amounts and value != 0 and ((value < 0) == (category == "rimborso")),
                 "invalid category or sign")
        # Identical public rows may correspond to different receipts. Count each row once.
        days[day] = days.get(day, Decimal(0)) + value
        amounts[category] += value
        if value > 0:
            gross += value
        if category == "ricarica":
            credits[provider] = credits.get(provider, Decimal(0)) + value

    refunds = amounts["rimborso"]
    net = gross + refunds
    _require(days == {_day(day): _amount(v) for day, v in data["net_by_date"].items()},
             "daily amounts do not reconcile")
    _require(net == sum(days.values(), Decimal(0)) == sum(amounts.values(), Decimal(0)),
             "daily and category totals disagree")
    months = totals["domain_months"]
    _require(type(months) is int and months > 0, "invalid domain period")
    monthly = (amounts["dominio"] / months).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    calculated = dict(gross=gross, refunds=refunds, net=net, purchased_credits=amounts["ricarica"],
                      subscriptions=amounts["abbonamento"], domain=amounts["dominio"], monthly_domain_cost=monthly)
    for key, value in calculated.items():
        _require(_amount(totals[key]) == value, f"total mismatch for {key}")
    accounts = _account_checks(data["accounts"], credits)

    return {
        "check": "transparency_ledger",
        "status": "PASS",
        "scope": "Internal arithmetic only. Account usage is separate from cash payments.",
        "not_verified": ["receipt authenticity or completeness", "revenue", "traffic", "account assumptions",
                         "experiment attribution", "API pricing or markup", "fiscal hosting", "licensing"],
        "currency": data["currency"],
        "period_start": start,
        "updated_at": end,
        "entries": len(receipts),
        "recalculated_usd": {key: str(value) for key, value in calculated.items()},
        "net_by_date_usd": {day: str(days[day]) for day in sorted(days)},
        "account_arithmetic": accounts,
        "sha256": hashlib.sha256(payload).hexdigest(),
    }


def check_paper05_dirac_zn29() -> dict:
    """Calculate a Dirac value for fixed Zn29+ inputs."""
    alpha = 7.2973525693e-3
    mc2_kev = 510.99895000
    z = 30
    e_bind_kev = mc2_kev * (1.0 - math.sqrt(1.0 - (z * alpha) ** 2))
    comparison_kev = 11.425
    rel_err_pct = abs(e_bind_kev - comparison_kev) / e_bind_kev * 100.0

    assert 12.38 <= e_bind_kev <= 12.41, f"Unexpected Zn29+ Dirac binding energy: {e_bind_kev}"
    assert 7.5 <= rel_err_pct <= 8.0, f"Unexpected relative defect: {rel_err_pct}"

    return {
        "check": "paper05_zn29_dirac_1s",
        "status": "ILLUSTRATION",
        "scope": "Fixed inputs in this script. No independent check of the underlying source.",
        "calculated_dirac_kev": round(e_bind_kev, 4),
        "comparison_input_kev": comparison_kev,
        "relative_difference_pct": round(rel_err_pct, 2),
    }


def check_paper09_pmc3586125() -> dict:
    """Calculate ratios from the fixed figures attributed to Paper 9."""
    num_t, den_t = Decimal(90), Decimal(135)
    num_c, den_c = Decimal(94), Decimal(134)
    exact_pct = (num_t / den_t * Decimal(100)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    printed_pct = Decimal("96.3")
    p_t = num_t / den_t
    p_c = num_c / den_c
    rr = (p_t / p_c).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    rd_pp = ((p_t - p_c) * Decimal(100)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    assert exact_pct == Decimal("66.67")
    assert abs(printed_pct - exact_pct) > Decimal("29.0")
    assert Decimal("0.94") <= rr <= Decimal("0.96")
    assert Decimal("-4.0") <= rd_pp <= Decimal("-3.0")

    return {
        "check": "paper09_pmc3586125_table_crosscheck",
        "status": "ILLUSTRATION",
        "scope": "Fixed inputs in this script. No independent check of the underlying source.",
        "exact_pct": str(exact_pct),
        "comparison_input_pct": str(printed_pct),
        "crosscheck_rr": str(rr),
        "crosscheck_rd_pp": str(rd_pp),
    }


def check_engineering_invariants() -> dict:
    """Calculate pair counts and a score difference from fixed inputs."""
    solids_v9 = 174
    pairs_v9 = solids_v9 * (solids_v9 - 1) // 2
    assert pairs_v9 == 15051

    base_pass = Decimal(60) / Decimal(120) * Decimal(100)
    pilot_pass = Decimal(111) / Decimal(120) * Decimal(100)
    delta_pt = pilot_pass - base_pass
    assert base_pass == Decimal("50")
    assert pilot_pass == Decimal("92.5")
    assert delta_pt == Decimal("42.5")

    return {
        "check": "engineering_invariants",
        "status": "ILLUSTRATION",
        "scope": "Fixed inputs in this script. No independent check of the underlying source.",
        "phone_v9_solids": solids_v9,
        "possible_pairs": pairs_v9,
        "h15_alpha_delta_pt": str(delta_pt),
    }


def check_k5_arm_sme2_pack() -> dict:
    """Check archived K5 files against manifests and compare the verifier output."""
    k5_dir = REPO_ROOT / "kernels" / "k5_arm_sme2"
    verified_hashes = 0
    for manifest_name in ("impronte_k5.txt", "dati.sha256"):
        manifest = k5_dir / manifest_name
        for raw_line in manifest.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line:
                continue
            expected_hash, rel_path = line.split(None, 1)
            target = k5_dir / rel_path.strip()
            actual_hash = sha256_file(target)
            assert actual_hash == expected_hash, f"SHA-256 mismatch in {manifest_name} for {rel_path}"
            verified_hashes += 1

    serie_dirs = sorted(str(p) for p in (k5_dir / "serie").iterdir() if p.is_dir())
    assert len(serie_dirs) == 4, f"Expected 4 K5 series dirs, found {len(serie_dirs)}"
    proc = subprocess.run(
        [sys.executable, "-W", "error::ResourceWarning", str(k5_dir / "verifica_k5.py"), *serie_dirs],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise AssertionError(f"K5 verification failed:\n{proc.stdout}\n{proc.stderr}")
    assert "Casi vinti K5 vs CX: 6/6 | Round vinti K5 vs CX: 437/720 (60.69%)" in proc.stdout
    assert "Casi vinti K5 vs K4: 6/6 | Round vinti K5 vs K4: 458/720 (63.61%)" in proc.stdout

    return {
        "check": "k5_arm_sme2_pack",
        "status": "PASS",
        "sha256_verified_entries": verified_hashes,
        "paired_rounds_audited": 720,
        "k5_vs_cx_medians": "6/6",
        "k5_vs_cx_rounds": "437/720",
    }


def check_humanity_phone_v10() -> dict:
    """Read the archived Phone v10 table labels and the reported test outcome."""
    hw_dir = REPO_ROOT / "hardware" / "humanity_phone_v10"
    bom_path = hw_dir / "BOM_3_TAGLI_SOLO_PEZZI_REALI_V10.csv"
    mat_path = hw_dir / "MATRICE_CONFRONTO_3_CASE_V10.csv"
    res_path = hw_dir / "risultati_verifica_v10.json"

    with bom_path.open("r", encoding="utf-8", newline="") as f:
        bom_rows = list(csv.DictReader(f))
    assert len(bom_rows) == 39, f"Expected 39 BOM rows, found {len(bom_rows)}"
    out_of_stock = [r["Item_ID"] for r in bom_rows if r["Disponibilita_Oggi"].strip().upper() != "IN_STOCK"]
    assert not out_of_stock, f"Out-of-stock BOM items: {out_of_stock}"

    with mat_path.open("r", encoding="utf-8", newline="") as f:
        mat_rows = list(csv.DictReader(f))
    assert len(mat_rows) == 50, f"Expected 50 comparison rows, found {len(mat_rows)}"

    res = json.loads(res_path.read_text(encoding="utf-8"))
    assert res["esito_globale"] == "PASS" and res["test_passati"] == "7/7"

    return {
        "check": "humanity_phone_v10",
        "status": "PASS",
        "bom_rows_marked_in_stock": len(bom_rows),
        "matrix_axes": len(mat_rows),
        "archived_engineering_result": res["test_passati"],
    }


def check_humanity2_colab_notebook() -> dict:
    """Check selected notebook fields and three literal patterns."""
    nb_path = REPO_ROOT / "notebooks" / "Humanity2_Colab_Worker_DiLoCo.ipynb"
    raw = nb_path.read_text(encoding="utf-8")
    nb = json.loads(raw)
    assert nb.get("nbformat") == 4 and len(nb.get("cells", [])) >= 6
    assert "/Users/" not in raw
    assert not re.search(r"\bhf_[A-Za-z0-9]{12,}\b", raw), "Potential HF token in notebook"
    assert not re.search(r"\bsk-[A-Za-z0-9_-]{16,}\b", raw), "Potential sk- key in notebook"
    return {
        "check": "humanity2_colab_notebook",
        "status": "PASS",
        "cells": len(nb["cells"]),
        "sha256": sha256_file(nb_path),
    }


def check_gateway_tests() -> dict:
    gw_dir = REPO_ROOT / "gateway"
    proc = subprocess.run(
        [
            sys.executable,
            "-W",
            "error::ResourceWarning",
            "-m",
            "unittest",
            "discover",
            "-s",
            str(gw_dir),
            "-p",
            "test_*.py",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise AssertionError(f"Gateway tests failed:\n{proc.stdout}\n{proc.stderr}")
    return {
        "check": "gateway_at_cost_unittest",
        "status": "PASS",
        "runner": "python3 -W error::ResourceWarning -m unittest",
        "summary": proc.stderr.strip().splitlines()[-1] if proc.stderr.strip() else "OK",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="HumanityAI 1-click local verification suite")
    parser.add_argument(
        "--skip-gateway",
        action="store_true",
        help="Skip gateway_at_cost.py unittest suite",
    )
    parser.add_argument(
        "--ledger-only",
        action="store_true",
        help="Reconcile the public JSON cash ledger only. No gateway or other subprocess.",
    )
    args = parser.parse_args()
    if not __debug__ and not args.ledger_only:
        parser.error("Use normal Python mode for checks that use assert.")
    try:
        results = [check_transparency_ledger()]
    except (OSError, KeyError, TypeError, ValueError, AttributeError, ArithmeticError) as exc:
        print(json.dumps({"check": "transparency_ledger", "status": "FAIL",
                          "reason": str(exc) if type(exc) is ValueError else type(exc).__name__}))
        return 1
    if not args.ledger_only:
        results.extend([
            check_paper05_dirac_zn29(),
            check_paper09_pmc3586125(),
            check_engineering_invariants(),
            check_k5_arm_sme2_pack(),
            check_humanity_phone_v10(),
            check_humanity2_colab_notebook(),
        ])
        if not args.skip_gateway:
            results.append(check_gateway_tests())

    verifications = [result for result in results if result["status"] != "ILLUSTRATION"]
    report = {
        "suite": "humanityai_1click_local_verification",
        "passed": sum(result["status"] == "PASS" for result in verifications),
        "total": len(verifications),
        "illustrations": len(results) - len(verifications),
        "results": results,
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["passed"] == report["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
