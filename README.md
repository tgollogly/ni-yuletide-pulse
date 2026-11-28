# NI Yuletide Pulse

[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://www.python.org/downloads/)
[![MIT License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-pytest-brightgreen.svg)](tests/)

Spec-driven research engine for **Christmas gift trend signals** across five Northern Ireland council areas—**Belfast**, **Derry/Londonderry**, **Newry**, **Lisburn**, and **Armagh**—aligned to demographic cohorts. Built with **Python 3.12+**, **DuckDB**, and **FastAPI**, using **open and aggregated public data** only.

![NI Yuletide Pulse — Christmas 2026 banner](assets/hero-ni-yuletide-pulse.png)

## What this is

NI Yuletide Pulse ingests open demographic tables and multi-source trend proxies, stores them in a local **DuckDB** warehouse, applies a documented scoring model to produce a `validated_demand_score` per gift and city, and serves results through a **REST API**, **HTML dashboard**, and **PDF report**. It is a portfolio-grade demonstration of **spec-driven development (SDD)**: requirements, architecture, and tasks live under `specs/` and are reflected in tests and compliance docs. Scores are **statistical estimates** for research and visualization—not audited retail sales data.

## Live results (fetched 2026-11-28)

> Public **signals**, not retail POS data. Full provenance, HTTP codes, and failures are in **[reports/2026-christmas-report.md](reports/2026-christmas-report.md)** and [`data/raw/snapshots/20261128T162500/fetch_manifest.json`](data/raw/snapshots/20261128T162500/fetch_manifest.json).

**Live row counts (120 signal rows total):**

| Source | Live rows | Status |
|--------|----------:|--------|
| NISRA PxStat demographics | 40 / 40 | `ws-data.nisra.gov.uk` 200 |
| Wikimedia Pageviews (6 articles; thermal mug → `Vacuum_flask`) | 30 / 30 | `wikimedia.org` 200 |
| OpenDataNI package metadata | 30 / 30 | `admin.opendatani.gov.uk` 200 |
| Google Trends (`pytrends`, GB-NIR) | 0–10 / 30 | often **429** in automation |
| Reddit public JSON | 0 / 30 | 403 Blocked — flat fallback when blocked |
| **Total live-enriched signals** | **60 / 120** (latest run) | 60 proxy fallback rows |

From the latest live warehouse run (log-scaled Wikimedia + neutral Reddit fallback):

1. **Board Games** leads (**71.71** mean score across councils).
2. **Local Experience Voucher** second (**71.08** mean).
3. **Insulated Thermal Mug** third (**70.43** mean).
3. All **30** scored rows remain **VALIDATED** (≥2 source keys present); **HIGH** confidence — rule satisfaction, not market proof.

![Top gifts overall](assets/report/top-gifts-overall.png)

![Per-city leading signal](assets/report/per-city-top-signal.png)

![Live Wikipedia attention](assets/report/live-pageviews-trend.png)

## How it works

```mermaid
flowchart LR
  subgraph ingest [Ingest]
    A[NISRA / OpenDataNI demographics]
    B[Trend signals<br/>Reddit · Wikimedia · proxies]
  end
  subgraph store [DuckDB warehouse]
    C[(dim_city · dim_gift · facts)]
    D[v_scored_gifts<br/>validated_demand_score]
  end
  subgraph serve [Serve]
    E[FastAPI /api/v1/*]
    F[HTML /dashboard]
    G[PDF via ReportLab]
  end
  A --> C
  B --> C
  C --> D
  D --> E
  D --> F
  D --> G
```

1. **`ni-yuletide-ingest`** loads demographics and trend signals (live HTTP when allowed and successful, otherwise bundled snapshots / deterministic proxies).
2. **DuckDB** applies `schema.sql` and `scoring.sql` (≥2 source rule, cohort fit, confidence bands).
3. **FastAPI** exposes trending gifts, city demographics, audits, health, and report routes.
4. **Dashboard** and **PDF** reuse the same scored views for a consistent story.

## Quickstart

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Build warehouse (set NIYP_ALLOW_LIVE_FETCH=false to skip live HTTP)
NIYP_ALLOW_LIVE_FETCH=true ni-yuletide-ingest

# Optional: refresh README/report charts and hero art
python scripts/generate_report_charts.py
python scripts/make_hero.py

# API + dashboard
uvicorn src.api.main:app --reload --host 127.0.0.1 --port 8080
```

| URL | Purpose |
|-----|---------|
| http://127.0.0.1:8080/dashboard | Colour-coded HTML summary + legal footer |
| http://127.0.0.1:8080/api/v1/gifts/trending | JSON trending list |
| http://127.0.0.1:8080/api/v1/reports/pdf/download | Download PDF report |
| http://127.0.0.1:8080/health | Health + attribution |

```bash
pytest
```

## Spec-driven development (SDD)

| Document | Purpose |
|----------|---------|
| [specs/001-ni-xmas-trends/spec.md](specs/001-ni-xmas-trends/spec.md) | Requirements `REQ-001` … `REQ-017` |
| [specs/001-ni-xmas-trends/plan.md](specs/001-ni-xmas-trends/plan.md) | Architecture & threat model |
| [specs/001-ni-xmas-trends/tasks.md](specs/001-ni-xmas-trends/tasks.md) | Implementation checklist |

## City colour system

| City | LGD | Colour |
|------|-----|--------|
| Belfast | `N09000003` | `#0072B2` |
| Derry | `N09000005` | `#009E73` |
| Newry | `N09000010` | `#E69F00` |
| Lisburn | `N09000007` | `#CC79A7` |
| Armagh | `N09000002` | `#D55E00` |

**Status badges:** `VALIDATED` `#16A34A` · `EMERGING_UNVERIFIED` `#D97706` · HIGH confidence `#0284C7`

## FAQ

**How was this built?**  
Requirements-first SDD under `specs/001-ni-xmas-trends/`, implemented in `src/` with pytest coverage and security/compliance tests.

**Which data does it use?**  
Live-first when `NIYP_ALLOW_LIVE_FETCH=true`: **NISRA PxStat** cube `MYE01T09`, **Wikimedia Pageviews REST**, **OpenDataNI CKAN**, optional **Google Trends** (`pytrends`, GB-NIR), and Reddit when not blocked. Each run writes a dated folder under `data/raw/snapshots/` plus `fetch_manifest.json` (HTTP status per host). Tests replay the committed snapshot with live fetch disabled.

**Why did v0.1 show 0 live rows?**  
Wikimedia used the wrong project segment (`en.wikipedia.org` → **404 invalid route**). Reddit often returns **403** without OAuth.

**How do scores work?**  
`validated_demand_score` (0–100) combines mean signal strength, demographic cohort fit, and a stability term. Gifts need signals from **at least two** source families to be `VALIDATED`. See `src/warehouse/scoring.sql`.

**Is this real sales data?**  
**No.** It is explicit in API responses and [LEGAL_DISCLAIMER.md](LEGAL_DISCLAIMER.md): heuristic estimates, not POS or financial advice.

**Personal data?**  
**None.** Only aggregated cohort and geography fields are stored.

**How do I run it?**  
`pip install -e ".[dev]"`, `ni-yuletide-ingest`, then `uvicorn src.api.main:app` as above.

**How was it tested?**  
`pytest` (warehouse, API, PDF, security/compliance). The [2026 Christmas report](reports/2026-christmas-report.md) documents an additional manual end-to-end run.

**AI-assisted build?**  
Yes—developed with **Cursor** Cloud Agents using the spec-driven workflow (spec → plan → tasks → code → tests).

## Licensing & attribution

- **Source code:** [MIT LICENSE](LICENSE)
- **Public data:** Contains public sector information licensed under the **Open Government Licence v3.0**. **Source: NISRA / OpenDataNI.** This project does not imply official government endorsement.

## Legal & analytical disclaimer

`validated_demand_score` values are **statistical/heuristic estimates** from public demographic and trend signals—not audited retail POS sales, financial advice, or investment recommendations. **No personal data** is processed; inputs are aggregated only. Third-party trademarks belong to their owners. Software is provided **"AS IS"** under MIT. See [LEGAL_DISCLAIMER.md](LEGAL_DISCLAIMER.md).

## Security

See [SECURITY_AUDIT.md](SECURITY_AUDIT.md) for findings, mitigations, and test verification. Ingest HTTP is restricted to an allowlist (`NIYP_*` settings in `src/config.py`).