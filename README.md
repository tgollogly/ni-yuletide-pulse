# NI Yuletide Pulse

[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://www.python.org/downloads/)
[![MIT License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-pytest-brightgreen.svg)](tests/)

Spec-driven research engine for **Christmas gift trend signals** across five Northern Ireland council areas—**Belfast**, **Derry/Londonderry**, **Newry**, **Lisburn**, and **Armagh**—aligned to demographic cohorts. Built with **Python 3.12+**, **DuckDB**, and **FastAPI**, using **open and aggregated public data** only.

![NI Yuletide Pulse — Christmas 2026 banner](assets/hero-ni-yuletide-pulse.png)

## What this is

NI Yuletide Pulse ingests open demographic tables and multi-source trend proxies, stores them in a local **DuckDB** warehouse, applies a documented scoring model to produce a `validated_demand_score` per gift and city, and serves results through a **REST API**, **HTML dashboard**, and **PDF report**. It is a portfolio-grade demonstration of **spec-driven development (SDD)**: requirements, architecture, and tasks live under `specs/` and are reflected in tests and compliance docs. Scores are **statistical estimates** for research and visualization—not audited retail sales data.

## Example results (demo run on bundled/proxy data)

> **These figures are not real Christmas 2026 retail trends** — they come from a reproducible demo ingest using bundled demographics and deterministic proxy signals (no live-enriched rows in the documented run).

Full methodology, provenance, and API verification are in **[reports/2026-christmas-report.md](reports/2026-christmas-report.md)** (pipeline run on 2026-11-28).

From that demo run (bundled demographics cache; live fetch attempted but **0** `live_enriched` signal rows):

1. **Smart Home Speaker** leads on average across all cities (**83.66** mean score), followed by **Kids STEM Kit** (**83.48**) and **Board Games** (**81.83**).
2. **Local Experience Voucher** tops **Belfast** (**87.83**), **Armagh** (**87.00**), and **Newry** (**86.18**); **Lisburn** and **Derry** peak on **Smart Home Speaker** (**86.86** / **84.97**).
3. All **30** city–gift rows were **VALIDATED** (≥2 proxy source keys per row) with **HIGH** confidence — a rule check on synthetic data, not proof of market demand.

![Top gifts overall](assets/report/top-gifts-overall.png)

![Per-city leading signal](assets/report/per-city-top-signal.png)

![Validation split](assets/report/validation-status-split.png)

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
| Belfast | `N09000003` | `#0EA5E9` |
| Derry | `N09000005` | `#10B981` |
| Newry | `N09000010` | `#F59E0B` |
| Lisburn | `N09000007` | `#6366F1` |
| Armagh | `N09000002` | `#F43F5E` |

**Status badges:** `VALIDATED` `#16A34A` · `EMERGING_UNVERIFIED` `#D97706` · HIGH confidence `#0284C7`

## FAQ

**How was this built?**  
Requirements-first SDD under `specs/001-ni-xmas-trends/`, implemented in `src/` with pytest coverage and security/compliance tests.

**Which data does it use?**  
Aggregated demographic statistics attributed to **NISRA / OpenDataNI** (OGL v3.0), plus allowlisted open web signals (e.g. Reddit, Wikimedia) when live fetch succeeds. Bundled JSON snapshots ship in `data/raw/` for reproducible offline runs.

**How do scores work?**  
`validated_demand_score` (0–100) combines mean signal strength, demographic cohort fit, and a stability term. Gifts need signals from **at least two** source families to be `VALIDATED`. See `src/warehouse/scoring.sql`.

**Why were 30/30 rows `VALIDATED` in the demo?**  
Each city×gift row includes four deterministic proxy sources (`google_trends`, `wikimedia_pageviews`, `reddit_ukni`, `discoverni_opendata`), so the ≥2-source rule always passes. **`VALIDATED` means “enough source families present,” not “confirmed by live market data.”**

**Why didn’t live enrichment apply?**  
With `NIYP_ALLOW_LIVE_FETCH=true`, Reddit and Wikimedia are still best-effort. If HTTP fails, is blocked, or returns unusable JSON in a given environment, ingest falls back to hashed proxy values in `trend_signals.py` (no `live_enriched` flag). The portfolio run documented in the report had **0** live-enriched rows.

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