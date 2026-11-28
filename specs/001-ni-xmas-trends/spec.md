# NI Yuletide Pulse — Functional Specification (001)

## Scope
Statistical gift-trend research engine for five NI council areas (LGD): Belfast, Derry/Londonderry, Newry Mourne & Down, Lisburn & Castlereagh, Armagh City Banbridge & Craigavon, by demographic cohort, using only open/public data.

## Requirements

| ID | Category | Requirement |
|----|----------|-------------|
| REQ-001 | Data | Map city aliases to canonical LGD codes: N09000003, N09000005, N09000010, N09000007, N09000002. |
| REQ-002 | Data | Ingest aggregated NISRA/OpenDataNI demographic statistics; no personal identifiers. |
| REQ-003 | Data | Ingest ≥2 independent trend signal families per gift (Google Trends proxy, Wikimedia, Reddit public JSON, DiscoverNI/OpenDataNI hints). |
| REQ-004 | Data | Cache raw snapshots under `data/raw/` with retry/backoff on fetch. |
| REQ-005 | Warehouse | DuckDB star schema in `warehouse/schema.sql`. |
| REQ-006 | Scoring | `validated_demand_score` via vectorized SQL: z-scores, demographic fit, ≥2 sources → VALIDATED; single source → EMERGING_UNVERIFIED. |
| REQ-007 | API | FastAPI `/api/v1/gifts/trending`, `/api/v1/gifts/{slug}/audit`, `/api/v1/cities/{city}/demographics`, pipeline & PDF routes, `/health`. |
| REQ-008 | API | Every JSON response includes `attribution` (OGL) and `disclaimer` fields. |
| REQ-009 | UI | `/dashboard` HTML with city colors, status badges, disclaimer. |
| REQ-010 | PDF | Color-coded PDF with charts, tables, hero image, OGL line, legal footer. |
| REQ-011 | CLI | Ingestion runner with rich color CLI aligned to city palette. |
| REQ-012 | Compliance | MIT LICENSE; README & LEGAL_DISCLAIMER; no fake POS sales. |
| REQ-013 | Security | No secrets in repo; validate inputs; read-only external fetches; SQL parameterization. |
| REQ-014 | Colors | Belfast #0EA5E9, Derry #10B981, Newry #F59E0B, Lisburn #6366F1, Armagh #F43F5E; badges VALIDATED #16A34A, EMERGING #D97706, HIGH #0284C7. |
| REQ-015 | Tests | Warehouse/scoring, API/PDF, security/compliance tests traceable to REQ IDs. |
| REQ-016 | Docs | SECURITY_AUDIT.md with findings and verification. |
| REQ-017 | Asset | Non-empty `assets/hero-ni-yuletide-pulse-v2026xmas.png`. |

## Non-Goals
Official government endorsement, retail POS ingestion, financial advice, or PII processing.