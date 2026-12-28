#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 HumanityAI / Humanity Open Contributors
"""
GATEWAY API A CREDITO PRECARICATO AT-COST (0,00% RICARICO) — `HumanityAI`
=========================================================================

Proxy OpenAI-compatibile 1:1 (100% Python stdlib, zero dipendenze pesanti,
zero `ResourceWarning`) progettato per esporre in sicurezza il backend locale
`HumanityAI` (`http://127.0.0.1:8788/v1/chat/completions`) su
`https://api.humanityopen.ai/v1` tramite Cloudflare Tunnel (`€0/mese`).

Garanzie architetturali:
  1. ZERO rischio di debito per il titolare:
     - Verifica atomica del credito precaricato prima di ogni chiamata;
     - Blocco immediato con `HTTP 402 Payment Required` se saldo insufficiente;
     - Prenotazione atomica (`BEGIN IMMEDIATE`) + cap automatico di `max_tokens`
       proporzionale al credito residuo così nessuna risposta può sforare il saldo;
     - Rimborso automatico integrale della prenotazione in caso di errore backend.
  2. ZERO ricarico (`0,00%` markup):
     - Calcolo esatto in `Decimal` al microdollaro (`1 USD = 1_000_000 microusd`);
     - Invariante SQLite `CHECK (ricarico_microusd = 0)` su ogni riga di consumo;
     - Header trasparenti su ogni risposta:
         `X-Humanity-Cost-USD`, `X-Humanity-Markup: 0.00%`,
         `X-Humanity-Balance-Remaining-USD`, `X-Humanity-Request-Id`.
  3. Sicurezza chiavi e pagamenti:
     - Chiavi utente `hai_live_...` salvate ESCLUSIVAMENTE come hash `SHA-256`;
     - Verifica crittografica `Stripe-Signature` (`HMAC-SHA256` + finestra anti-replay);
     - Idempotenza rigorosa su `stripe_session_id` / `opencollective_tx_id`;
     - Endpoint `/admin/*` confinati rigorosamente a loopback (`127.0.0.1` / `::1`)
       e protetti da `ADMIN_SECRET` confrontato in tempo costante.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import hmac
import http.client
import json
import math
import os
import secrets
import signal
import sqlite3
import sys
import threading
import time
import urllib.parse
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Iterator

VERSIONE_GATEWAY_AT_COST = "1.0.0"
MICROUSD_PER_USD = 1_000_000
TASSO_EUR_A_USD_DEFAULT = Decimal("1.0870")  # ~1 / 0.92 coerente con transparency_ledger.json
TASSO_USD_A_EUR_DEFAULT = Decimal("0.92")
MAX_BODY_BYTES = 8 * 1024 * 1024  # 8 MiB
STRIPE_TOLERANCE_SEC_DEFAULT = 300
MIN_HOLD_NON_FREE_MICROUSD = 50  # $0.000050 minimo per evitare chiamate a saldo quasi zero
DEFAULT_ESTIMATED_OUTPUT_TOKENS = 256
MAX_CAP_OUTPUT_TOKENS = 16384

LOOPBACK_HOSTS: frozenset[str] = frozenset({"127.0.0.1", "::1", "::ffff:127.0.0.1"})

CORS_ALLOWED_ORIGINS: frozenset[str] = frozenset(
    {
        "https://humanityopen.ai",
        "https://www.humanityopen.ai",
        "http://127.0.0.1:8787",
        "http://localhost:8787",
        "http://127.0.0.1:8789",
        "http://localhost:8789",
    }
)


@dataclass(frozen=True)
class ModelPricing:
    model_id: str
    upstream_model: str
    display_name: str
    input_usd_per_1m: Decimal
    cache_read_usd_per_1m: Decimal
    output_usd_per_1m: Decimal
    context_length: int
    description: str

    @property
    def is_free(self) -> bool:
        return (
            self.input_usd_per_1m == 0
            and self.cache_read_usd_per_1m == 0
            and self.output_usd_per_1m == 0
        )


# Listino allineato 1:1 ai costi vivi upstream (0,00% markup) di Humanity 1
CATALOGO_MODELLI: dict[str, ModelPricing] = {
    "humanity-1": ModelPricing(
        model_id="humanity-1",
        upstream_model="humanity-1-nova",
        display_name="Humanity 1 (Default -> Nova)",
        input_usd_per_1m=Decimal("0.1581"),
        cache_read_usd_per_1m=Decimal("0.0171"),
        output_usd_per_1m=Decimal("0.5150"),
        context_length=1_048_576,
        description="Profilo predefinito Humanity 1 (rotta su Humanity 1 Nova, 75,19 AA, FE3 18/18, 0,00% ricarico).",
    ),
    "humanity-1-apex": ModelPricing(
        model_id="humanity-1-apex",
        upstream_model="humanity-1-apex",
        display_name="Humanity 1 Apex",
        input_usd_per_1m=Decimal("0.3905"),
        cache_read_usd_per_1m=Decimal("0.0427"),
        output_usd_per_1m=Decimal("1.2542"),
        context_length=1_048_576,
        description="Flagship ragionamento e ingegneria (76,91 AA Bilanciata, FE3 18/18, 0,00% ricarico).",
    ),
    "humanity-1-nova": ModelPricing(
        model_id="humanity-1-nova",
        upstream_model="humanity-1-nova",
        display_name="Humanity 1 Nova",
        input_usd_per_1m=Decimal("0.1581"),
        cache_read_usd_per_1m=Decimal("0.0171"),
        output_usd_per_1m=Decimal("0.5150"),
        context_length=1_048_576,
        description="Workhorse quotidiano ad alta efficienza (75,19 AA, FE3 18/18, 0,00% ricarico).",
    ),
    "humanity-1-pulse": ModelPricing(
        model_id="humanity-1-pulse",
        upstream_model="humanity-1-pulse",
        display_name="Humanity 1 Pulse",
        input_usd_per_1m=Decimal("0.0562"),
        cache_read_usd_per_1m=Decimal("0.0050"),
        output_usd_per_1m=Decimal("0.2150"),
        context_length=1_048_576,
        description="Profilo veloce bilanciato ad alto throughput (71,40 AA, 0,00% ricarico).",
    ),
    "humanity-1-spark": ModelPricing(
        model_id="humanity-1-spark",
        upstream_model="humanity-1-spark",
        display_name="Humanity 1 Spark",
        input_usd_per_1m=Decimal("0.0323"),
        cache_read_usd_per_1m=Decimal("0.0016"),
        output_usd_per_1m=Decimal("0.1290"),
        context_length=1_048_576,
        description="Profilo ultra-economico per utility, sintesi e automazioni (58,85 AA, 0,00% ricarico).",
    ),
    "humanity-1-vision": ModelPricing(
        model_id="humanity-1-vision",
        upstream_model="humanity-1-vision",
        display_name="Humanity 1 Vision",
        input_usd_per_1m=Decimal("0.3217"),
        cache_read_usd_per_1m=Decimal("0.0319"),
        output_usd_per_1m=Decimal("1.2365"),
        context_length=1_048_576,
        description="Modello multimodale HD (15/15 GDP.pdf v1.1, 0,00% ricarico).",
    ),
    "humanity-1-core-local": ModelPricing(
        model_id="humanity-1-core-local",
        upstream_model="humanity-1-core-local",
        display_name="Humanity 1 Core Local 56B",
        input_usd_per_1m=Decimal("0.0000"),
        cache_read_usd_per_1m=Decimal("0.0000"),
        output_usd_per_1m=Decimal("0.0000"),
        context_length=65_536,
        description="Motore locale sovrano su hardware del nodo ($0,00 cloud, 0,00% ricarico).",
    ),
}

ALIAS_MODELLI: dict[str, str] = {
    "humanity-apex-max": "humanity-1-apex",
    "humanity-apex-pro": "humanity-1-nova",
    "humanity-apex-eco": "humanity-1-pulse",
    "humanity-auto": "humanity-1-pulse",
    "humanity-sovereign-local": "humanity-1-core-local",
}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def hash_api_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def genera_api_key() -> tuple[str, str, str]:
    raw_key = "hai_live_" + secrets.token_hex(20)
    return raw_key, hash_api_key(raw_key), raw_key[:17]


def format_microusd_as_usd(microusd: int) -> str:
    val = Decimal(microusd) / Decimal(MICROUSD_PER_USD)
    return f"{val:.6f}"


def risolvi_modello(model_name: str | None) -> ModelPricing | None:
    if not model_name or not isinstance(model_name, str):
        return CATALOGO_MODELLI["humanity-1"]
    chiave = model_name.strip().lower()
    canonico = ALIAS_MODELLI.get(chiave, chiave)
    return CATALOGO_MODELLI.get(canonico)


def stima_prompt_tokens(messages: Any) -> int:
    if not isinstance(messages, list):
        return 64
    total_chars = 0
    for msg in messages:
        if not isinstance(msg, dict):
            continue
        content = msg.get("content")
        if isinstance(content, str):
            total_chars += len(content)
        elif isinstance(content, list):
            for part in content:
                if isinstance(part, dict):
                    if isinstance(part.get("text"), str):
                        total_chars += len(part["text"])
                    elif part.get("type") == "image_url":
                        total_chars += 1024  # stima conservativa token immagine
    return max(16, math.ceil(total_chars / 3.5))


def calcola_costo_vivo_microusd(
    pricing: ModelPricing,
    prompt_tokens: int,
    completion_tokens: int,
    cached_prompt_tokens: int = 0,
) -> int:
    """
    Calcola il costo vivo esatto in microdollari (1 USD = 1_000_000 microusd)
    con ricarico strettamente pari a 0,00%.
    Nota matematica: prezzo USD per 1.000.000 token == prezzo microUSD per 1 token.
    """
    if pricing.is_free:
        return 0
    prompt_safe = max(0, int(prompt_tokens))
    cached_safe = min(prompt_safe, max(0, int(cached_prompt_tokens)))
    non_cached = prompt_safe - cached_safe
    completion_safe = max(0, int(completion_tokens))

    costo_dec = (
        Decimal(non_cached) * pricing.input_usd_per_1m
        + Decimal(cached_safe) * pricing.cache_read_usd_per_1m
        + Decimal(completion_safe) * pricing.output_usd_per_1m
    )
    if costo_dec <= 0:
        return 0
    rounded = int(costo_dec.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    return max(1, rounded)


def calcola_stima_e_cap_tokens(
    pricing: ModelPricing,
    messages: Any,
    requested_max_tokens: int | None,
    saldo_disponibile_microusd: int,
) -> tuple[int, int, int]:
    """
    Ritorna `(stima_minima_microusd, prenotazione_microusd, max_tokens_sicuro)`.
    Impedisce matematicamente al cliente di superare il proprio saldo precaricato.
    """
    if pricing.is_free:
        cap = requested_max_tokens if (requested_max_tokens and requested_max_tokens > 0) else 2048
        return 0, 0, min(cap, MAX_CAP_OUTPUT_TOKENS)

    prompt_est = stima_prompt_tokens(messages)
    costo_prompt_est = calcola_costo_vivo_microusd(pricing, prompt_est, 0, 0)
    stima_minima = max(MIN_HOLD_NON_FREE_MICROUSD, costo_prompt_est + calcola_costo_vivo_microusd(pricing, 0, 32, 0))

    if saldo_disponibile_microusd < stima_minima:
        return stima_minima, 0, 0

    budget_output_microusd = max(0, saldo_disponibile_microusd - costo_prompt_est)
    if pricing.output_usd_per_1m > 0:
        max_out_da_saldo = int(Decimal(budget_output_microusd) / pricing.output_usd_per_1m)
    else:
        max_out_da_saldo = MAX_CAP_OUTPUT_TOKENS

    req = requested_max_tokens if (isinstance(requested_max_tokens, int) and requested_max_tokens > 0) else DEFAULT_ESTIMATED_OUTPUT_TOKENS
    max_tokens_sicuro = max(16, min(req, max_out_da_saldo, MAX_CAP_OUTPUT_TOKENS))

    # Prenotiamo la stima del prompt + output effettivamente consentito (mai superiore al saldo)
    costo_riserva = calcola_costo_vivo_microusd(pricing, prompt_est, max_tokens_sicuro, 0)
    prenotazione = min(saldo_disponibile_microusd, max(stima_minima, costo_riserva))
    return stima_minima, prenotazione, max_tokens_sicuro


def verifica_firma_stripe(
    raw_body: bytes,
    signature_header: str,
    webhook_secret: str,
    tolerance_sec: int = STRIPE_TOLERANCE_SEC_DEFAULT,
    now_ts: int | None = None,
) -> tuple[bool, str]:
    """
    Verifica reale dell'header `Stripe-Signature` (`t=<timestamp>,v1=<hmac_sha256>`).
    Usa `hmac.compare_digest` in tempo costante e controlla la finestra anti-replay.
    """
    if not webhook_secret:
        return False, "STRIPE_WEBHOOK_SECRET non configurato."
    if not signature_header:
        return False, "Header Stripe-Signature mancante."

    timestamp_str: str | None = None
    signatures_v1: list[str] = []
    for part in signature_header.split(","):
        piece = part.strip()
        if "=" not in piece:
            continue
        k, v = piece.split("=", 1)
        k = k.strip()
        v = v.strip()
        if k == "t":
            timestamp_str = v
        elif k == "v1":
            signatures_v1.append(v)

    if not timestamp_str or not signatures_v1:
        return False, "Formato Stripe-Signature non valido (attesi campi t e v1)."

    try:
        ts_val = int(timestamp_str)
    except ValueError:
        return False, "Timestamp Stripe-Signature non numerico."

    corrente = int(time.time()) if now_ts is None else int(now_ts)
    if abs(corrente - ts_val) > tolerance_sec:
        return False, "Timestamp Stripe-Signature fuori finestra anti-replay."

    signed_payload = f"{timestamp_str}.".encode("utf-8") + raw_body
    expected_sig = hmac.new(
        webhook_secret.encode("utf-8"),
        signed_payload,
        hashlib.sha256,
    ).hexdigest()

    for candidate in signatures_v1:
        if hmac.compare_digest(expected_sig, candidate):
            return True, "ok"

    return False, "Firma HMAC-SHA256 Stripe non valida."


class PrepaidLedgerDB:
    """
    Gestore SQLite WAL thread-safe e zero-ResourceWarning per i conti prepagati at-cost.
    Ogni connessione viene aperta e chiusa esplicitamente nel context manager `_conn()`.
    """

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._init_schema()

    @contextlib.contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(
            str(self.db_path),
            timeout=10.0,
            isolation_level=None,  # gestione transazioni esplicita con BEGIN IMMEDIATE
        )
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA foreign_keys=ON;")
            conn.execute("PRAGMA busy_timeout=5000;")
            conn.execute("PRAGMA synchronous=NORMAL;")
            yield conn
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._lock, self._conn() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS utenti (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    api_key_hash TEXT NOT NULL UNIQUE,
                    key_prefix TEXT NOT NULL,
                    email TEXT NOT NULL,
                    saldo_microusd INTEGER NOT NULL DEFAULT 0 CHECK (saldo_microusd >= 0),
                    totale_ricaricato_microusd INTEGER NOT NULL DEFAULT 0 CHECK (totale_ricaricato_microusd >= 0),
                    totale_speso_microusd INTEGER NOT NULL DEFAULT 0 CHECK (totale_speso_microusd >= 0),
                    piano TEXT NOT NULL DEFAULT 'prepaid_at_cost',
                    attivo INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_utenti_email ON utenti(email);

                CREATE TABLE IF NOT EXISTS ricariche (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    utente_id INTEGER NOT NULL REFERENCES utenti(id),
                    external_tx_id TEXT NOT NULL UNIQUE,
                    stripe_session_id TEXT UNIQUE,
                    opencollective_tx_id TEXT UNIQUE,
                    provider TEXT NOT NULL,
                    importo_microusd INTEGER NOT NULL CHECK (importo_microusd > 0),
                    valuta_originale TEXT NOT NULL DEFAULT 'USD',
                    importo_originale_cent INTEGER NOT NULL DEFAULT 0,
                    note TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_ricariche_utente ON ricariche(utente_id, id DESC);

                CREATE TABLE IF NOT EXISTS consumi_token (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    utente_id INTEGER NOT NULL REFERENCES utenti(id),
                    request_id TEXT NOT NULL UNIQUE,
                    model TEXT NOT NULL,
                    upstream_model TEXT NOT NULL,
                    prompt_tokens INTEGER NOT NULL DEFAULT 0 CHECK (prompt_tokens >= 0),
                    cached_prompt_tokens INTEGER NOT NULL DEFAULT 0 CHECK (cached_prompt_tokens >= 0),
                    completion_tokens INTEGER NOT NULL DEFAULT 0 CHECK (completion_tokens >= 0),
                    costo_vivo_microusd INTEGER NOT NULL DEFAULT 0 CHECK (costo_vivo_microusd >= 0),
                    ricarico_microusd INTEGER NOT NULL DEFAULT 0 CHECK (ricarico_microusd = 0),
                    saldo_dopo_microusd INTEGER NOT NULL CHECK (saldo_dopo_microusd >= 0),
                    timestamp TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_consumi_utente ON consumi_token(utente_id, id DESC);
                """
            )

    def verifica_integrita_wal(self) -> dict[str, Any]:
        with self._lock, self._conn() as conn:
            mode = conn.execute("PRAGMA journal_mode;").fetchone()[0]
            utenti_n = conn.execute("SELECT COUNT(*) FROM utenti;").fetchone()[0]
            ricariche_n = conn.execute("SELECT COUNT(*) FROM ricariche;").fetchone()[0]
            consumi_n = conn.execute("SELECT COUNT(*) FROM consumi_token;").fetchone()[0]
            return {
                "journal_mode": str(mode),
                "utenti": int(utenti_n),
                "ricariche": int(ricariche_n),
                "consumi_token": int(consumi_n),
            }

    def crea_utente(
        self,
        email: str,
        piano: str = "prepaid_at_cost",
        saldo_iniziale_microusd: int = 0,
        tx_id_iniziale: str | None = None,
    ) -> dict[str, Any]:
        email_clean = email.strip().lower()
        if not email_clean or "@" not in email_clean:
            raise ValueError("Email non valida.")
        if saldo_iniziale_microusd < 0:
            raise ValueError("Il saldo iniziale non può essere negativo.")

        raw_key, key_hash, key_prefix = genera_api_key()
        now = utc_now_iso()

        with self._lock, self._conn() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            try:
                cur = conn.execute(
                    """
                    INSERT INTO utenti (
                        api_key_hash, key_prefix, email,
                        saldo_microusd, totale_ricaricato_microusd, totale_speso_microusd,
                        piano, attivo, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, 0, ?, 1, ?, ?)
                    """,
                    (
                        key_hash,
                        key_prefix,
                        email_clean,
                        int(saldo_iniziale_microusd),
                        int(saldo_iniziale_microusd),
                        piano.strip() or "prepaid_at_cost",
                        now,
                        now,
                    ),
                )
                utente_id = int(cur.lastrowid)
                if saldo_iniziale_microusd > 0:
                    ext_id = tx_id_iniziale or f"init_{utente_id}_{secrets.token_hex(6)}"
                    conn.execute(
                        """
                        INSERT INTO ricariche (
                            utente_id, external_tx_id, provider,
                            importo_microusd, valuta_originale, importo_originale_cent,
                            note, created_at
                        ) VALUES (?, ?, 'manual', ?, 'USD', ?, 'Credito iniziale', ?)
                        """,
                        (
                            utente_id,
                            ext_id,
                            int(saldo_iniziale_microusd),
                            int(round(saldo_iniziale_microusd / 10_000)),
                            now,
                        ),
                    )
                conn.execute("COMMIT;")
            except Exception:
                conn.execute("ROLLBACK;")
                raise

        return {
            "utente_id": utente_id,
            "email": email_clean,
            "piano": piano.strip() or "prepaid_at_cost",
            "api_key": raw_key,  # restituita UNA SOLA VOLTA alla creazione
            "api_key_hash": key_hash,
            "key_prefix": key_prefix,
            "saldo_microusd": int(saldo_iniziale_microusd),
            "saldo_usd": format_microusd_as_usd(int(saldo_iniziale_microusd)),
            "created_at": now,
        }

    def autentica_chiave(self, raw_key: str) -> dict[str, Any] | None:
        if not raw_key or not raw_key.startswith("hai_live_"):
            return None
        key_hash = hash_api_key(raw_key)
        with self._lock, self._conn() as conn:
            row = conn.execute(
                """
                SELECT id, api_key_hash, key_prefix, email, saldo_microusd,
                       totale_ricaricato_microusd, totale_speso_microusd,
                       piano, attivo, created_at, updated_at
                FROM utenti
                WHERE api_key_hash = ? AND attivo = 1
                """,
                (key_hash,),
            ).fetchone()
            return dict(row) if row is not None else None

    def trova_utente_id(
        self,
        utente_id: int | None = None,
        api_key_hash: str | None = None,
        email: str | None = None,
    ) -> int | None:
        with self._lock, self._conn() as conn:
            if utente_id is not None:
                row = conn.execute("SELECT id FROM utenti WHERE id = ?", (int(utente_id),)).fetchone()
                if row:
                    return int(row["id"])
            if api_key_hash:
                row = conn.execute("SELECT id FROM utenti WHERE api_key_hash = ?", (api_key_hash.strip(),)).fetchone()
                if row:
                    return int(row["id"])
            if email:
                row = conn.execute(
                    "SELECT id FROM utenti WHERE email = ? ORDER BY id DESC LIMIT 1",
                    (email.strip().lower(),),
                ).fetchone()
                if row:
                    return int(row["id"])
            return None

    def accredita_ricarica(
        self,
        utente_id: int,
        importo_microusd: int,
        provider: str,
        external_tx_id: str,
        stripe_session_id: str | None = None,
        opencollective_tx_id: str | None = None,
        valuta_originale: str = "USD",
        importo_originale_cent: int = 0,
        note: str = "",
    ) -> dict[str, Any]:
        if importo_microusd <= 0:
            raise ValueError("L'importo della ricarica deve essere positivo.")
        ext_clean = external_tx_id.strip()
        if not ext_clean:
            raise ValueError("external_tx_id obbligatorio per idempotenza.")

        now = utc_now_iso()
        with self._lock, self._conn() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            try:
                # Controllo idempotenza esplicito prima dell'inserimento
                existing = conn.execute(
                    """
                    SELECT r.id, r.utente_id, r.external_tx_id, r.importo_microusd, u.saldo_microusd
                    FROM ricariche r
                    JOIN utenti u ON u.id = r.utente_id
                    WHERE r.external_tx_id = ?
                       OR (? IS NOT NULL AND r.stripe_session_id = ?)
                       OR (? IS NOT NULL AND r.opencollective_tx_id = ?)
                    """,
                    (ext_clean, stripe_session_id, stripe_session_id, opencollective_tx_id, opencollective_tx_id),
                ).fetchone()
                if existing is not None:
                    conn.execute("ROLLBACK;")
                    return {
                        "ok": True,
                        "idempotent_replay": True,
                        "ricarica_id": int(existing["id"]),
                        "utente_id": int(existing["utente_id"]),
                        "external_tx_id": str(existing["external_tx_id"]),
                        "importo_microusd": int(existing["importo_microusd"]),
                        "saldo_microusd": int(existing["saldo_microusd"]),
                        "saldo_usd": format_microusd_as_usd(int(existing["saldo_microusd"])),
                    }

                user_row = conn.execute("SELECT id, saldo_microusd FROM utenti WHERE id = ?", (int(utente_id),)).fetchone()
                if user_row is None:
                    conn.execute("ROLLBACK;")
                    raise KeyError(f"Utente id={utente_id} non trovato.")

                cur = conn.execute(
                    """
                    INSERT INTO ricariche (
                        utente_id, external_tx_id, stripe_session_id, opencollective_tx_id,
                        provider, importo_microusd, valuta_originale, importo_originale_cent,
                        note, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        int(utente_id),
                        ext_clean,
                        stripe_session_id,
                        opencollective_tx_id,
                        provider.strip(),
                        int(importo_microusd),
                        valuta_originale.upper(),
                        int(importo_originale_cent),
                        note,
                        now,
                    ),
                )
                conn.execute(
                    """
                    UPDATE utenti
                    SET saldo_microusd = saldo_microusd + ?,
                        totale_ricaricato_microusd = totale_ricaricato_microusd + ?,
                        updated_at = ?
                    WHERE id = ?
                    """,
                    (int(importo_microusd), int(importo_microusd), now, int(utente_id)),
                )
                nuovo_saldo = int(
                    conn.execute("SELECT saldo_microusd FROM utenti WHERE id = ?", (int(utente_id),)).fetchone()[0]
                )
                conn.execute("COMMIT;")
                return {
                    "ok": True,
                    "idempotent_replay": False,
                    "ricarica_id": int(cur.lastrowid),
                    "utente_id": int(utente_id),
                    "external_tx_id": ext_clean,
                    "importo_microusd": int(importo_microusd),
                    "importo_usd": format_microusd_as_usd(int(importo_microusd)),
                    "saldo_microusd": nuovo_saldo,
                    "saldo_usd": format_microusd_as_usd(nuovo_saldo),
                }
            except Exception:
                try:
                    conn.execute("ROLLBACK;")
                except sqlite3.Error:
                    pass
                raise

    def riserva_credito_atomico(
        self,
        utente_id: int,
        pricing: ModelPricing,
        messages: Any,
        requested_max_tokens: int | None,
    ) -> dict[str, Any]:
        """
        Transazione atomica `BEGIN IMMEDIATE`:
        verifica che il saldo sia sufficiente e prenota la stima per prevenire race condition.
        """
        now = utc_now_iso()
        with self._lock, self._conn() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            try:
                row = conn.execute(
                    "SELECT saldo_microusd, attivo FROM utenti WHERE id = ?",
                    (int(utente_id),),
                ).fetchone()
                if row is None or int(row["attivo"]) != 1:
                    conn.execute("ROLLBACK;")
                    return {"autorizzato": False, "motivo": "account_non_attivo", "saldo_microusd": 0}

                saldo = int(row["saldo_microusd"])
                stima_minima, prenotazione, max_tokens_sicuro = calcola_stima_e_cap_tokens(
                    pricing=pricing,
                    messages=messages,
                    requested_max_tokens=requested_max_tokens,
                    saldo_disponibile_microusd=saldo,
                )

                if not pricing.is_free and (saldo <= 0 or saldo < stima_minima):
                    conn.execute("ROLLBACK;")
                    return {
                        "autorizzato": False,
                        "motivo": "credito_esaurito",
                        "saldo_microusd": saldo,
                        "stima_minima_microusd": stima_minima,
                    }

                if prenotazione > 0:
                    conn.execute(
                        "UPDATE utenti SET saldo_microusd = saldo_microusd - ?, updated_at = ? WHERE id = ?",
                        (int(prenotazione), now, int(utente_id)),
                    )
                conn.execute("COMMIT;")
                return {
                    "autorizzato": True,
                    "saldo_prima_microusd": saldo,
                    "prenotazione_microusd": int(prenotazione),
                    "stima_minima_microusd": int(stima_minima),
                    "max_tokens_sicuro": int(max_tokens_sicuro),
                }
            except Exception:
                conn.execute("ROLLBACK;")
                raise

    def rilascia_prenotazione(self, utente_id: int, prenotazione_microusd: int) -> None:
        """Restituisce interamente il credito prenotato in caso di fallimento upstream."""
        if prenotazione_microusd <= 0:
            return
        now = utc_now_iso()
        with self._lock, self._conn() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            try:
                conn.execute(
                    "UPDATE utenti SET saldo_microusd = saldo_microusd + ?, updated_at = ? WHERE id = ?",
                    (int(prenotazione_microusd), now, int(utente_id)),
                )
                conn.execute("COMMIT;")
            except Exception:
                conn.execute("ROLLBACK;")
                raise

    def finalizza_consumo(
        self,
        utente_id: int,
        request_id: str,
        model: str,
        upstream_model: str,
        prompt_tokens: int,
        cached_prompt_tokens: int,
        completion_tokens: int,
        costo_vivo_microusd: int,
        prenotazione_microusd: int,
    ) -> dict[str, Any]:
        """
        Riconcilia la prenotazione con il costo vivo reale (ricarico SEMPRE = 0)
        e registra la ricevuta immutabile in `consumi_token`.
        """
        now = utc_now_iso()
        with self._lock, self._conn() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            try:
                saldo_corrente = int(
                    conn.execute("SELECT saldo_microusd FROM utenti WHERE id = ?", (int(utente_id),)).fetchone()[0]
                )
                # Ripristiniamo logicamente la prenotazione e addebitiamo il costo effettivo
                # con protezione assoluta saldo >= 0 (nessun saldo negativo possibile).
                disponibile_totale = saldo_corrente + int(prenotazione_microusd)
                addebito_effettivo = min(disponibile_totale, max(0, int(costo_vivo_microusd)))
                nuovo_saldo = disponibile_totale - addebito_effettivo

                conn.execute(
                    """
                    UPDATE utenti
                    SET saldo_microusd = ?,
                        totale_speso_microusd = totale_speso_microusd + ?,
                        updated_at = ?
                    WHERE id = ?
                    """,
                    (nuovo_saldo, addebito_effettivo, now, int(utente_id)),
                )
                conn.execute(
                    """
                    INSERT INTO consumi_token (
                        utente_id, request_id, model, upstream_model,
                        prompt_tokens, cached_prompt_tokens, completion_tokens,
                        costo_vivo_microusd, ricarico_microusd, saldo_dopo_microusd, timestamp
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                    """,
                    (
                        int(utente_id),
                        request_id,
                        model,
                        upstream_model,
                        max(0, int(prompt_tokens)),
                        max(0, int(cached_prompt_tokens)),
                        max(0, int(completion_tokens)),
                        addebito_effettivo,
                        nuovo_saldo,
                        now,
                    ),
                )
                conn.execute("COMMIT;")
                return {
                    "costo_vivo_microusd": addebito_effettivo,
                    "ricarico_microusd": 0,
                    "saldo_dopo_microusd": nuovo_saldo,
                    "timestamp": now,
                }
            except Exception:
                conn.execute("ROLLBACK;")
                raise

    def stato_conto_completo(self, utente_id: int, limit_storico: int = 50) -> dict[str, Any]:
        with self._lock, self._conn() as conn:
            u = conn.execute(
                """
                SELECT id, key_prefix, email, saldo_microusd,
                       totale_ricaricato_microusd, totale_speso_microusd,
                       piano, created_at, updated_at
                FROM utenti WHERE id = ?
                """,
                (int(utente_id),),
            ).fetchone()
            ricariche = conn.execute(
                """
                SELECT id, external_tx_id, stripe_session_id, opencollective_tx_id,
                       provider, importo_microusd, valuta_originale,
                       importo_originale_cent, note, created_at
                FROM ricariche
                WHERE utente_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (int(utente_id), int(limit_storico)),
            ).fetchall()
            consumi = conn.execute(
                """
                SELECT id, request_id, model, upstream_model, prompt_tokens,
                       cached_prompt_tokens, completion_tokens,
                       costo_vivo_microusd, ricarico_microusd, saldo_dopo_microusd, timestamp
                FROM consumi_token
                WHERE utente_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (int(utente_id), int(limit_storico)),
            ).fetchall()

        saldo_m = int(u["saldo_microusd"])
        ric_m = int(u["totale_ricaricato_microusd"])
        speso_m = int(u["totale_speso_microusd"])
        saldo_eur = (Decimal(saldo_m) / Decimal(MICROUSD_PER_USD) * TASSO_USD_A_EUR_DEFAULT).quantize(
            Decimal("0.0001"), rounding=ROUND_HALF_UP
        )

        return {
            "account": {
                "utente_id": int(u["id"]),
                "email": str(u["email"]),
                "key_prefix": str(u["key_prefix"]),
                "piano": str(u["piano"]),
                "markup_pct": 0.0,
                "saldo_microusd": saldo_m,
                "saldo_usd": format_microusd_as_usd(saldo_m),
                "saldo_eur_indicativo": f"{saldo_eur:.4f}",
                "totale_ricaricato_microusd": ric_m,
                "totale_ricaricato_usd": format_microusd_as_usd(ric_m),
                "totale_speso_microusd": speso_m,
                "totale_speso_usd": format_microusd_as_usd(speso_m),
                "created_at": str(u["created_at"]),
                "updated_at": str(u["updated_at"]),
            },
            "ricariche": [
                {
                    **dict(r),
                    "importo_usd": format_microusd_as_usd(int(r["importo_microusd"])),
                }
                for r in ricariche
            ],
            "consumi_recenti": [
                {
                    **dict(c),
                    "costo_vivo_usd": format_microusd_as_usd(int(c["costo_vivo_microusd"])),
                    "ricarico_usd": "0.000000",
                    "saldo_dopo_usd": format_microusd_as_usd(int(c["saldo_dopo_microusd"])),
                }
                for c in consumi
            ],
        }


@dataclass
class GatewayConfig:
    host: str = "127.0.0.1"
    port: int = 8789
    db_path: Path = Path(__file__).resolve().parent / "crediti_utenti.sqlite"
    upstream_url: str = "http://127.0.0.1:8788/v1/chat/completions"
    upstream_timeout_sec: float = 120.0
    admin_secret: str = ""
    stripe_webhook_secret: str = ""
    topup_url: str = "https://humanityopen.ai/try/#topup"


class AtCostGatewayServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, server_address: tuple[str, int], config: GatewayConfig, db: PrepaidLedgerDB) -> None:
        self.config = config
        self.db = db
        super().__init__(server_address, AtCostGatewayHandler)


class AtCostGatewayHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        if os.environ.get("GATEWAY_AT_COST_QUIET", "") == "1":
            return
        sys.stderr.write(f"[gateway_at_cost] {self.address_string()} - {format % args}\n")

    @property
    def gw(self) -> AtCostGatewayServer:
        return self.server  # type: ignore[return-value]

    def _cors_headers(self) -> dict[str, str]:
        origin = self.headers.get("Origin", "").strip()
        headers = {
            "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
            "Access-Control-Allow-Headers": "Authorization, Content-Type, X-Admin-Secret, Stripe-Signature",
            "Access-Control-Expose-Headers": (
                "X-Humanity-Cost-USD, X-Humanity-Cost-MicroUSD, X-Humanity-Markup, "
                "X-Humanity-Balance-Remaining-USD, X-Humanity-Request-Id"
            ),
            "X-Content-Type-Options": "nosniff",
        }
        if origin in CORS_ALLOWED_ORIGINS:
            headers["Access-Control-Allow-Origin"] = origin
            headers["Vary"] = "Origin"
        return headers

    def _send_json(
        self,
        status: int,
        payload: dict[str, Any],
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(int(status))
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Connection", "close")
        for k, v in self._cors_headers().items():
            self.send_header(k, v)
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(raw)

    def _read_raw_body(self) -> tuple[bytes | None, str | None]:
        raw_len = self.headers.get("Content-Length", "0").strip()
        try:
            length = int(raw_len)
        except ValueError:
            return None, "Header Content-Length non valido."
        if length < 0 or length > MAX_BODY_BYTES:
            return None, f"Payload fuori limite massimo ({MAX_BODY_BYTES} byte)."
        data = self.rfile.read(length) if length > 0 else b""
        return data, None

    def _read_json_body(self) -> tuple[dict[str, Any] | None, bytes | None, str | None]:
        raw, err = self._read_raw_body()
        if err is not None or raw is None:
            return None, None, err
        if not raw:
            return {}, raw, None
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            return None, raw, f"JSON non valido: {exc}"
        if not isinstance(parsed, dict):
            return None, raw, "Il corpo JSON deve essere un oggetto."
        return parsed, raw, None

    def _extract_bearer_token(self) -> str:
        auth = self.headers.get("Authorization", "").strip()
        if auth.lower().startswith("bearer "):
            return auth[7:].strip()
        return ""

    def _check_admin_access(self) -> tuple[bool, int, str]:
        client_ip = self.client_address[0] if self.client_address else ""
        if client_ip not in LOOPBACK_HOSTS:
            return False, int(HTTPStatus.FORBIDDEN), "Endpoint /admin consentito solo da loopback 127.0.0.1."
        # Blocca anche richieste proxy/tunnel con X-Forwarded-For esterno
        if self.headers.get("CF-Connecting-IP") or self.headers.get("X-Forwarded-For"):
            return False, int(HTTPStatus.FORBIDDEN), "Endpoint /admin bloccato dietro proxy/tunnel esterno."
        secret_atteso = self.gw.config.admin_secret
        if not secret_atteso:
            return False, int(HTTPStatus.SERVICE_UNAVAILABLE), "ADMIN_SECRET non configurato sul server."
        fornito = self.headers.get("X-Admin-Secret", "").strip()
        if not fornito or not hmac.compare_digest(secret_atteso, fornito):
            return False, int(HTTPStatus.UNAUTHORIZED), "X-Admin-Secret mancante o non valido."
        return True, int(HTTPStatus.OK), ""

    def do_OPTIONS(self) -> None:
        self.send_response(int(HTTPStatus.NO_CONTENT))
        self.send_header("Content-Length", "0")
        self.send_header("Connection", "close")
        for k, v in self._cors_headers().items():
            self.send_header(k, v)
        self.end_headers()

    def do_GET(self) -> None:
        path = urllib.parse.urlsplit(self.path).path.rstrip("/") or "/"
        if path == "/health":
            self._handle_health()
        elif path == "/v1/models":
            self._handle_models()
        elif path == "/v1/account/balance":
            self._handle_account_balance()
        else:
            self._send_json(
                HTTPStatus.NOT_FOUND,
                {"error": {"message": f"Endpoint GET non trovato: {path}", "type": "not_found_error"}},
            )

    def do_POST(self) -> None:
        path = urllib.parse.urlsplit(self.path).path.rstrip("/") or "/"
        if path == "/v1/chat/completions":
            self._handle_chat_completions()
        elif path == "/v1/billing/webhook/stripe":
            self._handle_stripe_webhook()
        elif path == "/admin/create_key":
            self._handle_admin_create_key()
        elif path == "/admin/topup_manual":
            self._handle_admin_topup_manual()
        else:
            self._send_json(
                HTTPStatus.NOT_FOUND,
                {"error": {"message": f"Endpoint POST non trovato: {path}", "type": "not_found_error"}},
            )

    def _handle_health(self) -> None:
        stats = self.gw.db.verifica_integrita_wal()
        self._send_json(
            HTTPStatus.OK,
            {
                "ok": True,
                "service": "humanity-at-cost-gateway",
                "version": VERSIONE_GATEWAY_AT_COST,
                "billing_mode": "prepaid_at_cost",
                "markup_pct": 0.0,
                "upstream_url": self.gw.config.upstream_url,
                "sqlite": stats,
                "timestamp": utc_now_iso(),
            },
            extra_headers={"X-Humanity-Markup": "0.00%"},
        )

    def _handle_models(self) -> None:
        now_ts = int(time.time())
        data = []
        for m in CATALOGO_MODELLI.values():
            data.append(
                {
                    "id": m.model_id,
                    "object": "model",
                    "created": now_ts,
                    "owned_by": "humanityopen-nonprofit",
                    "name": m.display_name,
                    "upstream_model": m.upstream_model,
                    "context_length": m.context_length,
                    "billing_mode": "prepaid_at_cost",
                    "markup_pct": 0.0,
                    "pricing_usd_per_1m": {
                        "input": float(m.input_usd_per_1m),
                        "input_cache_read": float(m.cache_read_usd_per_1m),
                        "output": float(m.output_usd_per_1m),
                    },
                    "description": m.description,
                }
            )
        self._send_json(
            HTTPStatus.OK,
            {"object": "list", "data": data},
            extra_headers={"X-Humanity-Markup": "0.00%"},
        )

    def _handle_account_balance(self) -> None:
        token = self._extract_bearer_token()
        utente = self.gw.db.autentica_chiave(token)
        if utente is None:
            self._send_json(
                HTTPStatus.UNAUTHORIZED,
                {"error": {"message": "API key mancante o non valida.", "type": "authentication_error"}},
            )
            return
        stato = self.gw.db.stato_conto_completo(int(utente["id"]))
        self._send_json(
            HTTPStatus.OK,
            stato,
            extra_headers={
                "X-Humanity-Markup": "0.00%",
                "X-Humanity-Balance-Remaining-USD": stato["account"]["saldo_usd"],
            },
        )

    def _handle_admin_create_key(self) -> None:
        ok, status, msg = self._check_admin_access()
        if not ok:
            self._send_json(status, {"error": {"message": msg, "type": "admin_auth_error"}})
            return
        body, _, err = self._read_json_body()
        if err is not None or body is None:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": {"message": err or "Body non valido."}})
            return
        email = str(body.get("email", "")).strip()
        piano = str(body.get("piano", "prepaid_at_cost")).strip()
        saldo_iniziale = int(body.get("saldo_iniziale_microusd", 0) or 0)
        if "saldo_iniziale_usd" in body and saldo_iniziale == 0:
            saldo_iniziale = int(
                (Decimal(str(body["saldo_iniziale_usd"])) * Decimal(MICROUSD_PER_USD)).quantize(
                    Decimal("1"), rounding=ROUND_HALF_UP
                )
            )
        try:
            creato = self.gw.db.crea_utente(
                email=email,
                piano=piano,
                saldo_iniziale_microusd=saldo_iniziale,
            )
        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": {"message": str(exc)}})
            return
        self._send_json(HTTPStatus.CREATED, {"ok": True, **creato})

    def _handle_admin_topup_manual(self) -> None:
        ok, status, msg = self._check_admin_access()
        if not ok:
            self._send_json(status, {"error": {"message": msg, "type": "admin_auth_error"}})
            return
        body, _, err = self._read_json_body()
        if err is not None or body is None:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": {"message": err or "Body non valido."}})
            return

        utente_id = self.gw.db.trova_utente_id(
            utente_id=body.get("utente_id"),
            api_key_hash=body.get("api_key_hash"),
            email=body.get("email"),
        )
        if utente_id is None:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": {"message": "Utente non trovato."}})
            return

        provider = str(body.get("provider", "manual")).strip().lower()
        oc_tx = body.get("opencollective_tx_id")
        ext_tx = str(body.get("external_tx_id") or oc_tx or f"manual_{uuid.uuid4().hex}").strip()

        if "importo_microusd" in body:
            importo_microusd = int(body["importo_microusd"])
            valuta = str(body.get("valuta", "USD")).upper()
            cent = int(round(importo_microusd / 10_000))
        elif "importo_usd" in body:
            val_usd = Decimal(str(body["importo_usd"]))
            importo_microusd = int((val_usd * Decimal(MICROUSD_PER_USD)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
            valuta = "USD"
            cent = int((val_usd * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        elif "importo_eur" in body:
            val_eur = Decimal(str(body["importo_eur"]))
            val_usd = val_eur * TASSO_EUR_A_USD_DEFAULT
            importo_microusd = int((val_usd * Decimal(MICROUSD_PER_USD)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
            valuta = "EUR"
            cent = int((val_eur * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        else:
            self._send_json(
                HTTPStatus.BAD_REQUEST,
                {"error": {"message": "Specificare importo_microusd, importo_usd oppure importo_eur."}},
            )
            return

        try:
            esito = self.gw.db.accredita_ricarica(
                utente_id=utente_id,
                importo_microusd=importo_microusd,
                provider=provider,
                external_tx_id=ext_tx,
                opencollective_tx_id=str(oc_tx).strip() if oc_tx else None,
                valuta_originale=valuta,
                importo_originale_cent=cent,
                note=str(body.get("note", "Ricarica manuale / Open Collective")),
            )
        except (ValueError, KeyError) as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": {"message": str(exc)}})
            return
        self._send_json(HTTPStatus.OK, esito)

    def _handle_stripe_webhook(self) -> None:
        raw_body, err = self._read_raw_body()
        if err is not None or raw_body is None:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": {"message": err or "Body non leggibile."}})
            return

        sig_header = self.headers.get("Stripe-Signature", "").strip()
        valido, motivo = verifica_firma_stripe(
            raw_body=raw_body,
            signature_header=sig_header,
            webhook_secret=self.gw.config.stripe_webhook_secret,
        )
        if not valido:
            self._send_json(
                HTTPStatus.UNAUTHORIZED,
                {"error": {"message": motivo, "type": "stripe_signature_error"}},
            )
            return

        try:
            event = json.loads(raw_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": {"message": f"JSON Stripe non valido: {exc}"}})
            return

        event_type = str(event.get("type", ""))
        if event_type != "checkout.session.completed":
            self._send_json(HTTPStatus.OK, {"ok": True, "ignored_event_type": event_type})
            return

        session_obj = (event.get("data") or {}).get("object") or {}
        stripe_session_id = str(session_obj.get("id", "")).strip()
        if not stripe_session_id:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": {"message": "checkout.session id mancante."}})
            return

        payment_status = str(session_obj.get("payment_status", "paid")).lower()
        if payment_status != "paid":
            self._send_json(HTTPStatus.OK, {"ok": True, "ignored_payment_status": payment_status})
            return

        metadata = session_obj.get("metadata") or {}
        customer_details = session_obj.get("customer_details") or {}
        utente_id = self.gw.db.trova_utente_id(
            utente_id=metadata.get("utente_id"),
            api_key_hash=metadata.get("api_key_hash"),
            email=metadata.get("email") or session_obj.get("customer_email") or customer_details.get("email"),
        )
        if utente_id is None:
            self._send_json(
                HTTPStatus.NOT_FOUND,
                {"error": {"message": "Utente associato alla sessione Stripe non trovato."}},
            )
            return

        amount_total_cent = int(session_obj.get("amount_total", 0) or 0)
        currency = str(session_obj.get("currency", "usd")).upper()
        if amount_total_cent <= 0:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": {"message": "amount_total non valido."}})
            return

        val_base = Decimal(amount_total_cent) / Decimal("100")
        if currency == "EUR":
            val_usd = val_base * TASSO_EUR_A_USD_DEFAULT
        else:
            val_usd = val_base
        importo_microusd = int((val_usd * Decimal(MICROUSD_PER_USD)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

        esito = self.gw.db.accredita_ricarica(
            utente_id=utente_id,
            importo_microusd=importo_microusd,
            provider="stripe",
            external_tx_id=stripe_session_id,
            stripe_session_id=stripe_session_id,
            valuta_originale=currency,
            importo_originale_cent=amount_total_cent,
            note=f"Stripe Checkout {stripe_session_id}",
        )
        self._send_json(HTTPStatus.OK, esito)

    def _forward_to_upstream(self, payload: dict[str, Any]) -> tuple[int, dict[str, Any] | None, str]:
        parsed = urllib.parse.urlsplit(self.gw.config.upstream_url)
        scheme = parsed.scheme or "http"
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or (443 if scheme == "https" else 80)
        path = parsed.path or "/v1/chat/completions"
        if parsed.query:
            path = f"{path}?{parsed.query}"

        raw_req = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        conn: http.client.HTTPConnection
        if scheme == "https":
            conn = http.client.HTTPSConnection(host, port, timeout=self.gw.config.upstream_timeout_sec)
        else:
            conn = http.client.HTTPConnection(host, port, timeout=self.gw.config.upstream_timeout_sec)

        try:
            conn.request(
                "POST",
                path,
                body=raw_req,
                headers={
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                    "Content-Length": str(len(raw_req)),
                    "Connection": "close",
                },
            )
            resp = conn.getresponse()
            resp_body = resp.read()
            status = int(resp.status)
        except Exception as exc:
            return int(HTTPStatus.BAD_GATEWAY), None, f"Backend upstream non raggiungibile: {exc}"
        finally:
            conn.close()

        try:
            data = json.loads(resp_body.decode("utf-8")) if resp_body else {}
        except (UnicodeDecodeError, json.JSONDecodeError):
            return status, None, resp_body.decode("utf-8", errors="replace")[:500]
        return status, data if isinstance(data, dict) else {"raw": data}, ""

    def _handle_chat_completions(self) -> None:
        token = self._extract_bearer_token()
        utente = self.gw.db.autentica_chiave(token)
        if utente is None:
            self._send_json(
                HTTPStatus.UNAUTHORIZED,
                {
                    "error": {
                        "message": "Autenticazione fallita: fornire header 'Authorization: Bearer hai_live_...'",
                        "type": "authentication_error",
                        "code": "invalid_api_key",
                    }
                },
            )
            return

        body, _, err = self._read_json_body()
        if err is not None or body is None:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": {"message": err or "Body JSON non valido."}})
            return

        if body.get("stream") is True:
            self._send_json(
                HTTPStatus.BAD_REQUEST,
                {
                    "error": {
                        "message": "Modalità stream=true disabilitata nella v1 sincrona at-cost; inviare stream=false.",
                        "type": "invalid_request_error",
                    }
                },
            )
            return

        requested_model = str(body.get("model") or "humanity-1").strip()
        pricing = risolvi_modello(requested_model)
        if pricing is None:
            self._send_json(
                HTTPStatus.BAD_REQUEST,
                {
                    "error": {
                        "message": f"Modello non supportato: {requested_model}. Consulta GET /v1/models.",
                        "type": "invalid_request_error",
                    }
                },
            )
            return

        messages = body.get("messages")
        if not isinstance(messages, list) or not messages:
            self._send_json(
                HTTPStatus.BAD_REQUEST,
                {"error": {"message": "Campo 'messages' obbligatorio (lista non vuota)."}},
            )
            return

        req_max_tokens = body.get("max_tokens")
        if req_max_tokens is not None:
            try:
                req_max_tokens = int(req_max_tokens)
            except (TypeError, ValueError):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": {"message": "max_tokens deve essere un intero."}})
                return

        riserva = self.gw.db.riserva_credito_atomico(
            utente_id=int(utente["id"]),
            pricing=pricing,
            messages=messages,
            requested_max_tokens=req_max_tokens,
        )
        if not riserva["autorizzato"]:
            saldo_att = int(riserva.get("saldo_microusd", 0))
            stima_min = int(riserva.get("stima_minima_microusd", 0))
            self._send_json(
                HTTPStatus.PAYMENT_REQUIRED,
                {
                    "error": {
                        "message": (
                            "Credito precaricato insufficiente. Ricarica il tuo account al costo vivo "
                            "(0,00% ricarico) per continuare: nessun addebito automatico o debito."
                        ),
                        "type": "insufficient_credit",
                        "code": "payment_required",
                        "balance_remaining_usd": format_microusd_as_usd(saldo_att),
                        "minimum_estimated_usd": format_microusd_as_usd(stima_min),
                        "topup_url": self.gw.config.topup_url,
                    }
                },
                extra_headers={
                    "X-Humanity-Markup": "0.00%",
                    "X-Humanity-Balance-Remaining-USD": format_microusd_as_usd(saldo_att),
                },
            )
            return

        prenotazione = int(riserva["prenotazione_microusd"])
        max_tokens_sicuro = int(riserva["max_tokens_sicuro"])
        request_id = f"hai_req_{uuid.uuid4().hex[:16]}"

        upstream_payload = dict(body)
        upstream_payload["model"] = pricing.upstream_model
        upstream_payload["stream"] = False
        upstream_payload["max_tokens"] = max_tokens_sicuro

        status, resp_data, upstream_err = self._forward_to_upstream(upstream_payload)
        if status != int(HTTPStatus.OK) or resp_data is None:
            self.gw.db.rilascia_prenotazione(int(utente["id"]), prenotazione)
            self._send_json(
                status if 400 <= status <= 599 else HTTPStatus.BAD_GATEWAY,
                {
                    "error": {
                        "message": upstream_err or f"Errore backend upstream (HTTP {status}). Prenotazione rimborsata.",
                        "type": "upstream_error",
                        "upstream_body": resp_data,
                    }
                },
                extra_headers={"X-Humanity-Markup": "0.00%"},
            )
            return

        usage = resp_data.get("usage") if isinstance(resp_data.get("usage"), dict) else {}
        prompt_tokens = int(usage.get("prompt_tokens") or stima_prompt_tokens(messages))
        prompt_details = usage.get("prompt_tokens_details") if isinstance(usage.get("prompt_tokens_details"), dict) else {}
        cached_tokens = int(prompt_details.get("cached_tokens") or usage.get("cached_tokens") or 0)
        completion_tokens = int(usage.get("completion_tokens") or 0)

        if completion_tokens == 0 and isinstance(resp_data.get("choices"), list) and resp_data["choices"]:
            msg_out = (resp_data["choices"][0] or {}).get("message") or {}
            txt_out = str(msg_out.get("content") or "")
            if txt_out:
                completion_tokens = max(1, math.ceil(len(txt_out) / 4.0))

        costo_vivo_microusd = calcola_costo_vivo_microusd(
            pricing=pricing,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            cached_prompt_tokens=cached_tokens,
        )

        contabilita = self.gw.db.finalizza_consumo(
            utente_id=int(utente["id"]),
            request_id=request_id,
            model=pricing.model_id,
            upstream_model=pricing.upstream_model,
            prompt_tokens=prompt_tokens,
            cached_prompt_tokens=cached_tokens,
            completion_tokens=completion_tokens,
            costo_vivo_microusd=costo_vivo_microusd,
            prenotazione_microusd=prenotazione,
        )

        costo_eff_str = format_microusd_as_usd(int(contabilita["costo_vivo_microusd"]))
        saldo_res_str = format_microusd_as_usd(int(contabilita["saldo_dopo_microusd"]))

        # Arricchiamo la risposta con ricevuta trasparente at-cost mantenendo 100% compatibilità OpenAI
        resp_out = dict(resp_data)
        resp_out["humanity_billing"] = {
            "request_id": request_id,
            "model": pricing.model_id,
            "upstream_model": pricing.upstream_model,
            "prompt_tokens": prompt_tokens,
            "cached_prompt_tokens": cached_tokens,
            "completion_tokens": completion_tokens,
            "cost_usd": costo_eff_str,
            "cost_microusd": int(contabilita["costo_vivo_microusd"]),
            "markup_pct": 0.0,
            "markup_microusd": 0,
            "balance_remaining_usd": saldo_res_str,
            "balance_remaining_microusd": int(contabilita["saldo_dopo_microusd"]),
        }

        self._send_json(
            HTTPStatus.OK,
            resp_out,
            extra_headers={
                "X-Humanity-Cost-USD": costo_eff_str,
                "X-Humanity-Cost-MicroUSD": str(contabilita["costo_vivo_microusd"]),
                "X-Humanity-Markup": "0.00%",
                "X-Humanity-Balance-Remaining-USD": saldo_res_str,
                "X-Humanity-Request-Id": request_id,
            },
        )


def crea_server(config: GatewayConfig) -> AtCostGatewayServer:
    db = PrepaidLedgerDB(config.db_path)
    return AtCostGatewayServer((config.host, int(config.port)), config, db)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="HumanityAI Prepaid At-Cost API Gateway (0.00% markup)")
    parser.add_argument("--host", default=os.environ.get("GATEWAY_AT_COST_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("GATEWAY_AT_COST_PORT", "8789")))
    parser.add_argument(
        "--db",
        default=os.environ.get(
            "GATEWAY_AT_COST_DB",
            str(Path(__file__).resolve().parent / "crediti_utenti.sqlite"),
        ),
    )
    parser.add_argument(
        "--upstream-url",
        default=os.environ.get("GATEWAY_UPSTREAM_URL", "http://127.0.0.1:8788/v1/chat/completions"),
    )
    args = parser.parse_args(argv)

    config = GatewayConfig(
        host=args.host,
        port=args.port,
        db_path=Path(args.db),
        upstream_url=args.upstream_url,
        admin_secret=os.environ.get("ADMIN_SECRET", "").strip(),
        stripe_webhook_secret=os.environ.get("STRIPE_WEBHOOK_SECRET", "").strip(),
    )

    server = crea_server(config)

    def _stop(_signum: int, _frame: Any) -> None:
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)

    print(
        f"[gateway_at_cost] Avviato su http://{config.host}:{config.port} -> upstream={config.upstream_url} "
        f"(db={config.db_path}, markup=0.00%)",
        flush=True,
    )
    try:
        server.serve_forever(poll_interval=0.25)
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
