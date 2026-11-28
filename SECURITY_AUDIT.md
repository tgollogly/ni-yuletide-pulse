# Security Audit — ni-yuletide-pulse

**Date:** 2026-11-28  
**Scope:** REQ-013, REQ-008, REQ-012  
**Method:** Static review, allowlist verification, pytest compliance suite

## Findings & mitigations

| ID | Severity | Finding | Fix / status |
|----|----------|---------|--------------|
| SA-001 | Medium | Unrestricted HTTP fetch could enable SSRF | `INGEST_ALLOWLIST_HOSTS` + `_host_allowed()` in `trend_signals.py` |
| SA-002 | Medium | SQL injection via API slugs | Parameterized DuckDB queries; slug regex `^[a-z0-9]+(?:-[a-z0-9]+)*$` |
| SA-003 | Low | Missing disclaimer on API | `ComplianceMeta` on responses; root metadata + `/dashboard` |
| SA-004 | Info | No secrets in repository | Confirmed; `Settings` uses env prefix `NIYP_` only |
| SA-005 | Info | Aggregated demographics only | Schema enforces cohort aggregates; legal docs state no PII |

## Verification

- `pytest tests/test_security_and_compliance.py` — allowlist, slug validation, OGL/disclaimer text
- `pytest tests/test_api_and_pdf.py` — attribution fields on `/health`
- `ruff` recommended for CI (optional dev dependency)

## Residual risk

Live ingestion depends on third-party API availability; synthetic proxies are statistical signals only (documented in LEGAL_DISCLAIMER.md). Operators should keep `NIYP_ALLOW_LIVE_FETCH` disabled in untrusted networks if needed.