# NI Yuletide Pulse

Spec-driven research engine for **Christmas gift trend signals** across five Northern Ireland council areas—**Belfast**, **Derry/Londonderry**, **Newry**, **Lisburn**, and **Armagh**—by demographic cohort, using **Python 3.12+**, **DuckDB**, **FastAPI**, and **100% open/public data**.

![NI Yuletide Pulse](assets/hero-ni-yuletide-pulse.png)

## Spec-Driven Development (SDD)

| Document | Purpose |
|----------|---------|
| [specs/001-ni-xmas-trends/spec.md](specs/001-ni-xmas-trends/spec.md) | Requirements `REQ-001` … `REQ-017` |
| [specs/001-ni-xmas-trends/plan.md](specs/001-ni-xmas-trends/plan.md) | Architecture & threat model |
| [specs/001-ni-xmas-trends/tasks.md](specs/001-ni-xmas-trends/tasks.md) | Implementation checklist |

## City color system

| City | LGD | Color |
|------|-----|-------|
| Belfast | `N09000003` | `#0EA5E9` |
| Derry | `N09000005` | `#10B981` |
| Newry | `N09000010` | `#F59E0B` |
| Lisburn | `N09000007` | `#6366F1` |
| Armagh | `N09000002` | `#F43F5E` |

**Status badges:** `VALIDATED` `#16A34A` · `EMERGING_UNVERIFIED` `#D97706` · HIGH confidence `#0284C7`

## Quickstart

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Ingest open signals + build warehouse.duckdb
NIYP_ALLOW_LIVE_FETCH=false ni-yuletide-ingest

# API + dashboard
uvicorn src.api.main:app --reload --host 127.0.0.1 --port 8080
```

- Dashboard: http://127.0.0.1:8080/dashboard  
- Trending: http://127.0.0.1:8080/api/v1/gifts/trending  
- PDF: `POST /api/v1/reports/pdf` or `GET /api/v1/reports/pdf/download`

## Licensing & attribution

- **Source code:** [MIT LICENSE](LICENSE)
- **Public data:** Contains public sector information licensed under the **Open Government Licence v3.0**. **Source: NISRA / OpenDataNI.** This project does not imply official government endorsement.

## Legal & analytical disclaimer

`validated_demand_score` values are **statistical/heuristic estimates** from public demographic and trend signals—not audited retail POS sales, financial advice, or investment recommendations. **No personal data** is processed; inputs are aggregated only. Third-party trademarks belong to their owners. Software is provided **"AS IS"** under MIT. See [LEGAL_DISCLAIMER.md](LEGAL_DISCLAIMER.md).

## Security

See [SECURITY_AUDIT.md](SECURITY_AUDIT.md) for findings, mitigations, and test verification.