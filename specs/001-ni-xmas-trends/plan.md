# Technical Plan (001)

## Architecture
```mermaid
flowchart LR
  subgraph ingest [Ingestion]
    NISRA[nisra_demographics]
    TREND[trend_signals]
    RUN[runner.py]
  end
  subgraph store [Warehouse]
    DDB[(warehouse.duckdb)]
    SCH[schema.sql]
    SCR[scoring.sql]
  end
  subgraph serve [Serve]
    API[FastAPI]
    PDF[pdf_generator]
    DASH[dashboard]
  end
  RUN --> NISRA --> DDB
  RUN --> TREND --> DDB
  SCH --> DDB
  SCR --> DDB
  DDB --> API
  DDB --> PDF
  API --> DASH
```

## Data flow
1. `runner.py` fetches/caches open data → normalizes to staging tables.
2. `engine.py` applies `schema.sql`, runs `scoring.sql`, asserts row counts and LGD integrity.
3. API reads materialized views; PDF POST triggers regeneration from same warehouse.

## Threat model (STRIDE-lite)
| Threat | Mitigation |
|--------|------------|
| Injection (SQL/path) | DuckDB parameterized queries; slug regex on API |
| SSRF on ingest | Allowlist hosts (google, wikimedia, reddit, opendatani, nisra) |
| Data poisoning | Fallback to bundled aggregate samples; mark EMERGING when single source |
| Leak of PII | Only pre-aggregated cohort stats in schema |
| DoS | Timeouts, backoff, local cache |

## Stack
Python 3.12+, DuckDB, FastAPI, Pydantic v2, matplotlib/reportlab, rich CLI.

## Traceability
All modules cite REQ IDs in module docstrings and tests.