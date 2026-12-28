# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in HumanityAI software, the prepaid at-cost API gateway (`api.humanityopen.ai`), the desktop application, or our public infrastructure (`humanityopen.ai`), please report it privately before public disclosure:

- **Email:** `security@humanityopen.ai`
- **RFC 9116 security.txt:** `https://humanityopen.ai/.well-known/security.txt`
- **Preferred languages:** English, Italian

Please include:
1. A concise description of the issue and affected component/version.
2. Minimal reproduction steps or proof-of-concept.
3. Expected security impact.

We aim to acknowledge reports within **48 hours** and provide a remediation plan or patch timeline within **7 days**.

## Security Guarantees of the At-Cost API Gateway

- **Hashed API keys only:** User API keys (`hai_live_...`) are hashed with SHA-256 before storage in SQLite. Plaintext keys are shown once at creation and never logged or stored.
- **Hard balance enforcement:** Calls with insufficient balance are rejected with `HTTP 402 Payment Required` before forwarding to upstream compute, preventing abuse or unbounded billing.
- **Cryptographic webhook verification:** Payment webhooks (e.g., Stripe) require valid `HMAC-SHA256` signatures with constant-time comparison (`hmac.compare_digest`), timestamp replay protection, and database-level idempotency constraints.
- **Localhost-only administration:** Admin endpoints are restricted to loopback (`127.0.0.1`) and protected by a constant-time `ADMIN_SECRET` check.

## Scope

In scope:
- `humanity-1` repository code and `gateway_at_cost.py`
- `HumanityAI Desktop` Electron IPC boundary and preload bridge
- `humanityopen.ai` and `api.humanityopen.ai` endpoints

Out of scope:
- Denial-of-service volumetric flooding or social engineering
- Third-party upstream model providers' own infrastructure (please report directly to them)
