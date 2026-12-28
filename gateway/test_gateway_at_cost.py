#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 HumanityAI / Humanity Open Contributors
"""
Suite di collaudo end-to-end per `gateway_at_cost.py`.
Eseguire con:
  python3 -W error::ResourceWarning -m unittest -v test_gateway_at_cost.py
"""
from __future__ import annotations

import hashlib
import hmac
import http.client
import json
import os
import sqlite3
import tempfile
import threading
import time
import unittest
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

os.environ["GATEWAY_AT_COST_QUIET"] = "1"

import gateway_at_cost as gw


class _MockUpstreamHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    # Configurabile dai test per simulare risposte token reali o errori
    next_prompt_tokens = 1000
    next_cached_tokens = 0
    next_completion_tokens = 500
    next_status = 200
    received_requests: list[dict[str, Any]] = []

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        req_json = json.loads(raw.decode("utf-8"))
        type(self).received_requests.append(req_json)

        status = type(self).next_status
        if status != 200:
            body = json.dumps({"error": {"message": "Simulazione errore upstream"}}).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)
            return

        resp = {
            "id": "chatcmpl-mock-001",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": req_json.get("model", "humanity-1-nova"),
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": "Risposta verificata dal backend HumanityAI."},
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": type(self).next_prompt_tokens,
                "completion_tokens": type(self).next_completion_tokens,
                "total_tokens": type(self).next_prompt_tokens + type(self).next_completion_tokens,
                "prompt_tokens_details": {"cached_tokens": type(self).next_cached_tokens},
            },
        }
        body = json.dumps(resp).encode("utf-8")
        self.send_response(int(HTTPStatus.OK))
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)


def _http_call(
    port: int,
    method: str,
    path: str,
    body: bytes | dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, dict[str, str], dict[str, Any]]:
    req_headers = {"Connection": "close"}
    if headers:
        req_headers.update(headers)
    raw_body: bytes | None
    if isinstance(body, dict):
        raw_body = json.dumps(body).encode("utf-8")
        req_headers.setdefault("Content-Type", "application/json")
    else:
        raw_body = body

    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        conn.request(method, path, body=raw_body, headers=req_headers)
        resp = conn.getresponse()
        resp_raw = resp.read()
        resp_headers = {k.lower(): v for k, v in resp.getheaders()}
        parsed = json.loads(resp_raw.decode("utf-8")) if resp_raw else {}
        return int(resp.status), resp_headers, parsed
    finally:
        conn.close()


def _firma_stripe(raw_body: bytes, secret: str, ts: int | None = None) -> str:
    t = int(time.time()) if ts is None else ts
    signed = f"{t}.".encode("utf-8") + raw_body
    sig = hmac.new(secret.encode("utf-8"), signed, hashlib.sha256).hexdigest()
    return f"t={t},v1={sig}"


class TestGatewayAtCost(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory(prefix="humanity_gw_test_")
        self.db_path = Path(self._tmpdir.name) / "crediti_test.sqlite"
        self.admin_secret = "segreto_admin_collaudo_2026"
        self.stripe_secret = "whsec_collaudo_hmac_sha256_humanity"

        _MockUpstreamHandler.next_prompt_tokens = 1000
        _MockUpstreamHandler.next_cached_tokens = 0
        _MockUpstreamHandler.next_completion_tokens = 500
        _MockUpstreamHandler.next_status = 200
        _MockUpstreamHandler.received_requests = []

        self.mock_upstream = ThreadingHTTPServer(("127.0.0.1", 0), _MockUpstreamHandler)
        self.mock_port = int(self.mock_upstream.server_address[1])
        self.mock_thread = threading.Thread(target=self.mock_upstream.serve_forever, daemon=True)
        self.mock_thread.start()

        cfg = gw.GatewayConfig(
            host="127.0.0.1",
            port=0,
            db_path=self.db_path,
            upstream_url=f"http://127.0.0.1:{self.mock_port}/v1/chat/completions",
            admin_secret=self.admin_secret,
            stripe_webhook_secret=self.stripe_secret,
        )
        self.server = gw.crea_server(cfg)
        self.gw_port = int(self.server.server_address[1])
        self.gw_thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.gw_thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.gw_thread.join(timeout=3)

        self.mock_upstream.shutdown()
        self.mock_upstream.server_close()
        self.mock_thread.join(timeout=3)

        self._tmpdir.cleanup()

    def test_01_health_e_models_at_cost(self) -> None:
        st, hdr, data = _http_call(self.gw_port, "GET", "/health")
        self.assertEqual(st, 200)
        self.assertTrue(data["ok"])
        self.assertEqual(data["markup_pct"], 0.0)
        self.assertEqual(data["sqlite"]["journal_mode"].lower(), "wal")
        self.assertEqual(hdr.get("x-humanity-markup"), "0.00%")

        st_m, _, models = _http_call(self.gw_port, "GET", "/v1/models")
        self.assertEqual(st_m, 200)
        ids = {m["id"] for m in models["data"]}
        self.assertIn("humanity-1", ids)
        self.assertIn("humanity-1-apex", ids)
        self.assertIn("humanity-1-nova", ids)
        for m in models["data"]:
            self.assertEqual(m["markup_pct"], 0.0)

    def test_02_creazione_chiave_hash_e_rifiuto_401_e_402(self) -> None:
        # Admin senza segreto -> 401
        st_no, _, _ = _http_call(self.gw_port, "POST", "/admin/create_key", {"email": "mario@example.org"})
        self.assertEqual(st_no, 401)

        # Admin con header X-Forwarded-For (simula tunnel esterno) -> 403 bloccato!
        st_cf, _, _ = _http_call(
            self.gw_port,
            "POST",
            "/admin/create_key",
            {"email": "mario@example.org"},
            headers={"X-Admin-Secret": self.admin_secret, "CF-Connecting-IP": "8.8.8.8"},
        )
        self.assertEqual(st_cf, 403)

        # Creazione chiave valida a saldo $0.00
        st, _, created = _http_call(
            self.gw_port,
            "POST",
            "/admin/create_key",
            {"email": "ricercatore@example.org", "piano": "prepaid_at_cost"},
            headers={"X-Admin-Secret": self.admin_secret},
        )
        self.assertEqual(st, 201)
        api_key = created["api_key"]
        self.assertTrue(api_key.startswith("hai_live_"))
        self.assertEqual(created["saldo_microusd"], 0)

        # Verifica nel DB che la chiave NON sia mai salvata in chiaro, solo SHA-256
        conn = sqlite3.connect(str(self.db_path))
        try:
            row = conn.execute("SELECT api_key_hash FROM utenti WHERE id = ?", (created["utente_id"],)).fetchone()
            self.assertEqual(row[0], hashlib.sha256(api_key.encode("utf-8")).hexdigest())
            self.assertNotEqual(row[0], api_key)
        finally:
            conn.close()

        # Chiave invalida -> HTTP 401
        st_401, _, _ = _http_call(
            self.gw_port,
            "POST",
            "/v1/chat/completions",
            {"model": "humanity-1-nova", "messages": [{"role": "user", "content": "Ciao"}]},
            headers={"Authorization": "Bearer hai_live_chiave_finta_0000"},
        )
        self.assertEqual(st_401, 401)

        # Chiave valida ma saldo $0.00 -> HTTP 402 Payment Required (0 chiamate al backend!)
        st_402, hdr_402, err_402 = _http_call(
            self.gw_port,
            "POST",
            "/v1/chat/completions",
            {"model": "humanity-1-nova", "messages": [{"role": "user", "content": "Ciao"}]},
            headers={"Authorization": f"Bearer {api_key}"},
        )
        self.assertEqual(st_402, 402)
        self.assertEqual(err_402["error"]["code"], "payment_required")
        self.assertEqual(hdr_402.get("x-humanity-balance-remaining-usd"), "0.000000")
        self.assertEqual(len(_MockUpstreamHandler.received_requests), 0)

    def test_03_webhook_stripe_hmac_idempotente_e_addebito_esatto_zero_markup(self) -> None:
        # 1. Crea utente
        st, _, created = _http_call(
            self.gw_port,
            "POST",
            "/admin/create_key",
            {"email": "anna@example.org"},
            headers={"X-Admin-Secret": self.admin_secret},
        )
        self.assertEqual(st, 201)
        api_key = created["api_key"]
        uid = created["utente_id"]

        # 2. Webhook Stripe con firma errata -> 401
        stripe_event = {
            "id": "evt_test_001",
            "type": "checkout.session.completed",
            "data": {
                "object": {
                    "id": "cs_live_humanity_10usd_001",
                    "payment_status": "paid",
                    "amount_total": 1000,  # $10.00 USD
                    "currency": "usd",
                    "customer_email": "anna@example.org",
                    "metadata": {"utente_id": str(uid)},
                }
            },
        }
        raw_evt = json.dumps(stripe_event).encode("utf-8")

        st_bad, _, _ = _http_call(
            self.gw_port,
            "POST",
            "/v1/billing/webhook/stripe",
            raw_evt,
            headers={
                "Content-Type": "application/json",
                "Stripe-Signature": _firma_stripe(raw_evt, "segreto_sbagliato"),
            },
        )
        self.assertEqual(st_bad, 401)

        # 3. Webhook Stripe con firma HMAC-SHA256 valida -> accredito esatto $10.000000
        sig_ok = _firma_stripe(raw_evt, self.stripe_secret)
        st_ok, _, res_ok = _http_call(
            self.gw_port,
            "POST",
            "/v1/billing/webhook/stripe",
            raw_evt,
            headers={"Content-Type": "application/json", "Stripe-Signature": sig_ok},
        )
        self.assertEqual(st_ok, 200)
        self.assertFalse(res_ok["idempotent_replay"])
        self.assertEqual(res_ok["saldo_microusd"], 10_000_000)

        # 4. Replay identico dello stesso webhook -> idempotente, saldo invariato ($10.00, NON $20.00!)
        st_rep, _, res_rep = _http_call(
            self.gw_port,
            "POST",
            "/v1/billing/webhook/stripe",
            raw_evt,
            headers={"Content-Type": "application/json", "Stripe-Signature": sig_ok},
        )
        self.assertEqual(st_rep, 200)
        self.assertTrue(res_rep["idempotent_replay"])
        self.assertEqual(res_rep["saldo_microusd"], 10_000_000)

        # 5. Chiamata reale chat/completions su `humanity-1-apex`:
        #    prompt=1000 tok ($0.3905/1M = 390.5 microUSD), completion=500 tok ($1.2542/1M = 627.1 microUSD)
        #    Totale esatto = 1017.6 -> 1018 microUSD ($0.001018), markup = 0 microUSD!
        _MockUpstreamHandler.next_prompt_tokens = 1000
        _MockUpstreamHandler.next_cached_tokens = 0
        _MockUpstreamHandler.next_completion_tokens = 500
        st_chat, hdr_chat, body_chat = _http_call(
            self.gw_port,
            "POST",
            "/v1/chat/completions",
            {
                "model": "humanity-1-apex",
                "messages": [{"role": "user", "content": "Dimostra il teorema di Pitagora."}],
                "max_tokens": 512,
            },
            headers={"Authorization": f"Bearer {api_key}"},
        )
        self.assertEqual(st_chat, 200)
        self.assertEqual(hdr_chat.get("x-humanity-markup"), "0.00%")
        self.assertEqual(hdr_chat.get("x-humanity-cost-microusd"), "1018")
        self.assertEqual(hdr_chat.get("x-humanity-cost-usd"), "0.001018")
        self.assertEqual(hdr_chat.get("x-humanity-balance-remaining-usd"), "9.998982")
        self.assertEqual(body_chat["humanity_billing"]["markup_microusd"], 0)
        self.assertEqual(body_chat["humanity_billing"]["cost_microusd"], 1018)

        # 6. Verifica GET /v1/account/balance con storico ricariche + consumi
        st_bal, _, bal = _http_call(
            self.gw_port,
            "GET",
            "/v1/account/balance",
            headers={"Authorization": f"Bearer {api_key}"},
        )
        self.assertEqual(st_bal, 200)
        self.assertEqual(bal["account"]["saldo_microusd"], 9_998_982)
        self.assertEqual(bal["account"]["totale_speso_microusd"], 1018)
        self.assertEqual(bal["account"]["markup_pct"], 0.0)
        self.assertEqual(len(bal["ricariche"]), 1)
        self.assertEqual(len(bal["consumi_recenti"]), 1)
        self.assertEqual(bal["consumi_recenti"][0]["ricarico_microusd"], 0)

    def test_04_esaurimento_credito_402_e_rimborso_errore_upstream(self) -> None:
        # Crea utente con micro-credito tramite topup manuale Open Collective: 1000 microUSD ($0.001000)
        st, _, created = _http_call(
            self.gw_port,
            "POST",
            "/admin/create_key",
            {"email": "luca@example.org"},
            headers={"X-Admin-Secret": self.admin_secret},
        )
        self.assertEqual(st, 201)
        api_key = created["api_key"]
        uid = created["utente_id"]

        st_top, _, top = _http_call(
            self.gw_port,
            "POST",
            "/admin/topup_manual",
            {
                "utente_id": uid,
                "provider": "opencollective",
                "opencollective_tx_id": "oc_tx_998877",
                "importo_microusd": 1000,
                "note": "Contributo Open Collective",
            },
            headers={"X-Admin-Secret": self.admin_secret},
        )
        self.assertEqual(st_top, 200)
        self.assertEqual(top["saldo_microusd"], 1000)

        # Caso A: backend va in errore 503 -> la prenotazione DEVE essere rimborsata integralmente!
        _MockUpstreamHandler.next_status = 503
        st_err, _, _ = _http_call(
            self.gw_port,
            "POST",
            "/v1/chat/completions",
            {"model": "humanity-1-apex", "messages": [{"role": "user", "content": "Test errore"}]},
            headers={"Authorization": f"Bearer {api_key}"},
        )
        self.assertEqual(st_err, 503)

        st_b1, _, bal1 = _http_call(
            self.gw_port,
            "GET",
            "/v1/account/balance",
            headers={"Authorization": f"Bearer {api_key}"},
        )
        self.assertEqual(st_b1, 200)
        self.assertEqual(bal1["account"]["saldo_microusd"], 1000)  # zero soldi persi su errore backend!

        # Caso B: backend risponde 200 consumando 1018 microUSD -> addebitati max 1000 (saldo va esattamente a 0, mai negativo!)
        _MockUpstreamHandler.next_status = 200
        _MockUpstreamHandler.next_prompt_tokens = 1000
        _MockUpstreamHandler.next_completion_tokens = 500
        st_ok, hdr_ok, _ = _http_call(
            self.gw_port,
            "POST",
            "/v1/chat/completions",
            {"model": "humanity-1-apex", "messages": [{"role": "user", "content": "Consuma tutto"}]},
            headers={"Authorization": f"Bearer {api_key}"},
        )
        self.assertEqual(st_ok, 200)
        self.assertEqual(hdr_ok.get("x-humanity-balance-remaining-usd"), "0.000000")

        # Caso C: chiamata immediata successiva a saldo 0 -> HTTP 402 immediato!
        n_req_prima = len(_MockUpstreamHandler.received_requests)
        st_402, _, err_402 = _http_call(
            self.gw_port,
            "POST",
            "/v1/chat/completions",
            {"model": "humanity-1-apex", "messages": [{"role": "user", "content": "Dopo esaurimento"}]},
            headers={"Authorization": f"Bearer {api_key}"},
        )
        self.assertEqual(st_402, 402)
        self.assertEqual(err_402["error"]["code"], "payment_required")
        self.assertEqual(len(_MockUpstreamHandler.received_requests), n_req_prima)

    def test_05_antireplay_stripe_cached_tokens_concorrenza_e_invariante_db(self) -> None:
        # 1. Crea utente
        st, _, created = _http_call(
            self.gw_port,
            "POST",
            "/admin/create_key",
            {"email": "concorrenza@example.org"},
            headers={"X-Admin-Secret": self.admin_secret},
        )
        self.assertEqual(st, 201)
        api_key = created["api_key"]
        uid = created["utente_id"]

        # 2. Webhook Stripe con timestamp scaduto (-600s) -> 401 anti-replay!
        evt = {
            "id": "evt_eur_01",
            "type": "checkout.session.completed",
            "data": {
                "object": {
                    "id": "cs_live_eur_5_001",
                    "payment_status": "paid",
                    "amount_total": 500,  # €5.00 EUR
                    "currency": "eur",
                    "metadata": {"utente_id": str(uid)},
                }
            },
        }
        raw_evt = json.dumps(evt).encode("utf-8")
        sig_old = _firma_stripe(raw_evt, self.stripe_secret, ts=int(time.time()) - 600)
        st_old, _, _ = _http_call(
            self.gw_port,
            "POST",
            "/v1/billing/webhook/stripe",
            raw_evt,
            headers={"Content-Type": "application/json", "Stripe-Signature": sig_old},
        )
        self.assertEqual(st_old, 401)

        # 3. Stesso webhook EUR con timestamp corrente -> €5.00 * 1.0870 = $5.435000 (5_435_000 microUSD)
        sig_ok = _firma_stripe(raw_evt, self.stripe_secret)
        st_eur, _, res_eur = _http_call(
            self.gw_port,
            "POST",
            "/v1/billing/webhook/stripe",
            raw_evt,
            headers={"Content-Type": "application/json", "Stripe-Signature": sig_ok},
        )
        self.assertEqual(st_eur, 200)
        self.assertEqual(res_eur["saldo_microusd"], 5_435_000)

        # 4. Calcolo esatto con prompt caching su `humanity-1` (-> `humanity-1-nova`):
        #    non_cached=200 * 0.1581 = 31.62
        #    cached=800 * 0.0171 = 13.68
        #    completion=100 * 0.5150 = 51.50
        #    Totale esatto = 96.80 -> 97 microUSD!
        _MockUpstreamHandler.next_status = 200
        _MockUpstreamHandler.next_prompt_tokens = 1000
        _MockUpstreamHandler.next_cached_tokens = 800
        _MockUpstreamHandler.next_completion_tokens = 100
        st_c, hdr_c, _ = _http_call(
            self.gw_port,
            "POST",
            "/v1/chat/completions",
            {"model": "humanity-1", "messages": [{"role": "user", "content": "Test cache"}]},
            headers={"Authorization": f"Bearer {api_key}"},
        )
        self.assertEqual(st_c, 200)
        self.assertEqual(hdr_c.get("x-humanity-cost-microusd"), "97")

        # 5. Stress concorrenza zero-debito su utente con 1500 microUSD e 6 chiamate simultanee
        _, _, u_stress = _http_call(
            self.gw_port,
            "POST",
            "/admin/create_key",
            {"email": "stress@example.org", "saldo_iniziale_microusd": 1500},
            headers={"X-Admin-Secret": self.admin_secret},
        )
        stress_key = u_stress["api_key"]
        _MockUpstreamHandler.next_prompt_tokens = 1000
        _MockUpstreamHandler.next_cached_tokens = 0
        _MockUpstreamHandler.next_completion_tokens = 500  # 1018 microUSD su apex

        esiti: list[int] = []
        lock = threading.Lock()

        def _worker() -> None:
            code, _, _ = _http_call(
                self.gw_port,
                "POST",
                "/v1/chat/completions",
                {"model": "humanity-1-apex", "messages": [{"role": "user", "content": "Ping"}]},
                headers={"Authorization": f"Bearer {stress_key}"},
            )
            with lock:
                esiti.append(code)

        threads = [threading.Thread(target=_worker) for _ in range(6)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=10)

        self.assertEqual(len(esiti), 6)
        self.assertTrue(all(c in (200, 402) for c in esiti), f"Codici imprevisti: {esiti}")
        self.assertIn(200, esiti)
        self.assertIn(402, esiti)

        _, _, bal_s = _http_call(
            self.gw_port,
            "GET",
            "/v1/account/balance",
            headers={"Authorization": f"Bearer {stress_key}"},
        )
        self.assertGreaterEqual(bal_s["account"]["saldo_microusd"], 0)
        self.assertLessEqual(bal_s["account"]["totale_speso_microusd"], 1500)

        # 6. Verifica invariante SQLite CHECK (ricarico_microusd = 0)
        conn = sqlite3.connect(str(self.db_path))
        try:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    """
                    INSERT INTO consumi_token (
                        utente_id, request_id, model, upstream_model,
                        prompt_tokens, cached_prompt_tokens, completion_tokens,
                        costo_vivo_microusd, ricarico_microusd, saldo_dopo_microusd, timestamp
                    ) VALUES (?, 'req_illecita', 'humanity-1', 'humanity-1-nova', 10, 0, 10, 10, 1, 0, '2026-12-28T00:00:00Z')
                    """,
                    (uid,),
                )
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
