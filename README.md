# NI Yuletide Pulse

[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://www.python.org/downloads/)
[![Christmas 2026](https://img.shields.io/badge/season-Christmas%202026-C41E3A?style=flat-square)](#key-findings-at-a-glance)
[![Signals not sales](https://img.shields.io/badge/disclaimer-not%20retail%20sales-1B6B3A?style=flat-square)](LEGAL_DISCLAIMER.md)
[![Data OGL v3](https://img.shields.io/badge/data-OGL%20v3-C9A227?style=flat-square)](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/)
[![MIT License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-pytest-brightgreen.svg)](tests/)

Spec-driven research engine for **Christmas gift trend signals** across five Northern Ireland council areas—**Belfast**, **Derry/Londonderry**, **Newry**, **Lisburn**, and **Armagh**—aligned to demographic cohorts. Built with **Python 3.12+**, **DuckDB**, and **FastAPI**, using **open and aggregated public data** only.

![NI Yuletide Pulse — Christmas 2026 banner](assets/hero-ni-yuletide-pulse-v2026xmas.png)

*Festive open-data signals for five Northern Ireland councils, not shop sales.*

![Festive section divider](assets/christmas-divider-v2026xmas.svg)

> **Validation (2026-11-28T21:20:38Z UTC):** Warehouse, snapshot `20261128T162500`, Wikimedia REST, and NISRA **`MYE01T09`** re-checked — all **pass**; see [Validation](reports/2026-christmas-report.md#validation) in the report.

## 🎄 What this is

NI Yuletide Pulse ingests open demographic tables and multi-source trend proxies, stores them in a local **DuckDB** warehouse, applies a documented scoring model to produce a `validated_demand_score` per gift and city, and serves results through a **REST API**, **HTML dashboard**, and **PDF report**. It is a portfolio-grade demonstration of **spec-driven development (SDD)**: requirements, architecture, and tasks live under `specs/` and are reflected in tests and compliance docs. Scores are **statistical estimates** for research and visualization—not audited retail sales data.

### Key findings at a glance

<!-- Christmas infographic poster: assets/report/christmas-poster-v2026xmas.jpg · embedded here (not in hero). -->

<a id="christmas-poster"></a>

<a href="assets/report/christmas-poster-v2026xmas.jpg"><img src="assets/report/christmas-poster-v2026xmas.jpg" width="480" alt="NI Yuletide Pulse Christmas infographic — gift interest scores, not shop sales" /></a>

*Poster: Thomas Gollogly — [full size](assets/report/christmas-poster-v2026xmas.jpg) (864×1152). Online interest signals, not retail sales. Hero banner stays at the top of this README; the poster sits here under **Key findings at a glance**.*

From the live warehouse build and snapshot [`20261128T162500`](data/raw/snapshots/20261128T162500/). **Data fetched `2026-11-28T16:25:00Z`; Wikipedia daily series runs through `2026-11-27`.**

- **Top gift overall:** **Board Games** (**71.71** mean `validated_demand_score` across councils), ahead of **Local Experience Voucher** (**71.08**) and **Insulated Thermal Mug** (**70.43**); weakest category mean is **Kids STEM Kit** (**65.03**).
- **Council score spread (not local live demand):** means run **69.50** (Lisburn) to **68.74** (Newry)—**0.76** points—because **NISRA mid-year population estimates** and cohort fit shift the model per council. **Wikimedia pageviews are global English Wikipedia traffic** (worldwide, not NI-filtered) and the **same series is applied to every council**; small council gaps are **not** evidence of area-specific shopping intent. Every council’s #1 row is **Board Games** (**72.27**–**71.28** leaders; full matrix **64.5**–**72.27**).
- **Wikipedia attention (global en.wikipedia, 7-day rolling mean):** **Board game** rose from **530**/day (week to **2026-11-01**) to **585** by mid-November, then **545** at **2026-11-27**. **Gin** dipped to a **676** daily low on **2026-11-09**, 7-day mean **818** → **875** by **2026-11-27** (latest daily **942**). **Gift card**, **STEM**, and **Smart speaker** 7-day means end lower (**58**, **46**, **38**) than early November (**72**, **59**, **44**).
- **Live vs proxy:** **60 / 120** trend-signal rows live-enriched (**30** Wikimedia + **30** OpenDataNI); **60** proxy rows (Reddit **403**, Google Trends **429** in this snapshot). Demographics live **40 / 40**.

> [!NOTE]
> **Expert verdict:** Category ranks (**board games** and experience-style gifts ahead of tech/STEM) reflect a **blended public-signal model**, not POS data. **Wikipedia inputs are global article traffic**, duplicated across councils—useful for “is this topic hot in English Wikipedia?” not “what is Belfast searching?”. **NISRA MYE inputs are annual mid-year population estimates**, so council shading is demographic structure, not real-time local demand. Confidence stays **moderate** (**60/120** live trend rows, heavy proxying). Stronger NI Christmas briefings would need **geo-specific** search or sales data, stable Reddit/Trends access, and repeated ingests—not available here.

### Data sources (this run)

| Source | What it is | Scope / caveat |
|--------|------------|----------------|
| **NISRA PxStat `MYE01T09`** | [Mid-year population estimates](https://www.nisra.gov.uk/) by council & age band (MYE **2025** in this fetch) | **Annual** official estimates—not live footfall. OGL v3. |
| **Wikimedia Pageviews API** | Daily views for six `en.wikipedia` articles | **Global** English Wikipedia; **not** Northern Ireland–specific. One series per gift **reused for all five councils** in scoring. |
| **OpenDataNI CKAN** | Package metadata for the demographics dataset | Provenance check only. |
| **Google Trends / Reddit** | Optional trend proxies | **0** live Google rows and **0** Reddit rows in snapshot `20261128T162500`; proxies filled in. |

**Provenance:** `data fetched 2026-11-28T16:25:00Z` · **Wikipedia data runs to `2026-11-27`** · manifest [`fetch_manifest.json`](data/raw/snapshots/20261128T162500/fetch_manifest.json)

### Six verified facts (snapshot `20261128T162500`)

1. **30** scored city×gift rows; all **VALIDATED** with **HIGH** rule confidence—not market proof.
2. **60** live + **60** proxy trend signal rows; Wikipedia **global**, not council-specific.
3. **NISRA `MYE01T09`** mid-year estimates, year **2025**, **40** live demographic rows.
4. Top council leader: **Board Games** **72.27** (Lisburn); lowest council mean **68.74** (Newry).
5. Wikipedia last daily point on every article: **2026-11-27** (re-confirmed live **2026-11-28T21:20:38Z**).
6. **Not retail sales**—`validated_demand_score` is a public-signal blend only.

## ❄️ Live results (fetched 2026-11-28)

> Public **signals**, not retail POS data. Full provenance, HTTP codes, and failures are in **[reports/2026-christmas-report.md](reports/2026-christmas-report.md)** and [`data/raw/snapshots/20261128T162500/fetch_manifest.json`](data/raw/snapshots/20261128T162500/fetch_manifest.json).

**Live row counts (120 signal rows total):**

| Source | Live rows | Status |
|--------|----------:|--------|
| NISRA PxStat **mid-year estimates** (`MYE01T09`) | 40 / 40 | `ws-data.nisra.gov.uk` 200 |
| Wikimedia Pageviews (6 articles; **global** `en.wikipedia`; thermal mug → `Vacuum_flask`) | 30 / 30 | same series per gift × all councils |
| OpenDataNI package metadata | 30 / 30 | `admin.opendatani.gov.uk` 200 |
| Google Trends (`pytrends`, GB-NIR) | 0 / 30 | **429** in snapshot `20261128T162500` |
| Reddit public JSON | 0 / 30 | 403 Blocked — flat fallback when blocked |
| **Total live-enriched signals** | **60 / 120** (latest run) | 60 proxy fallback rows |

From the latest live warehouse run (log-scaled Wikimedia + neutral Reddit fallback):

1. **Board Games** leads (**71.71** mean score across councils).
2. **Local Experience Voucher** second (**71.08** mean).
3. **Insulated Thermal Mug** third (**70.43** mean).
4. All **30** scored rows remain **VALIDATED** (≥2 source keys present); **HIGH** confidence — rule satisfaction, not market proof.

![Top gifts overall](assets/report/top-gifts-overall-v2026xmas.png)

*How to read:* Each bar is one gift (Okabe–Ito colour); **★ #1** has a gold edge. The badge shows the demand band (Strong / Moderate / Weaker)—not the bar colour. Scores are not sales.

![Per-city leading signal](assets/report/per-city-top-signal-v2026xmas.png)

*How to read:* Three grouped bars per council (top 3 gifts); legend shows Board Games, Voucher, and Thermal Mug only; y-axis zoom 60–75 (not from zero).

![Live Wikipedia attention](assets/report/live-pageviews-trend-v2026xmas.png)

*How to read:* Each panel uses the same gift colour as the ranking chart; lines are global en.wikipedia 7-day means.

## ⭐ How it works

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

## 🔔 Quickstart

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
Live-first when `NIYP_ALLOW_LIVE_FETCH=true`: **NISRA PxStat mid-year population estimates** (`MYE01T09`), **global English Wikipedia** pageviews via the Pageviews REST API (not geo-filtered to NI—replicated per council in the warehouse), **OpenDataNI CKAN**, optional **Google Trends** (`pytrends`, GB-NIR), and Reddit when not blocked. Each run writes `data/raw/snapshots/<id>/` plus `fetch_manifest.json` (includes `fetched_at` and per-article date ranges). Tests replay the committed snapshot with live fetch disabled.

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

## Verify the timestamp

Release **`main` @ `b948c798ccf44461cf77f791d70b7adfacf22eb9`** (2026-11-28, Christmas README / charts / validation / hero / poster) is sealed under [`seals/`](seals/):

| File | Contents |
|------|----------|
| [`seals/main-b948c79.txt`](seals/main-b948c79.txt) | Commit hash, git tree hash, date, one-line description |
| [`seals/manifest-b948c79.sha256`](seals/manifest-b948c79.sha256) | SHA-256 digest of every file tracked in that commit |

Each file has a companion [OpenTimestamps](https://opentimestamps.org/) proof (`.ots`) anchored in Bitcoin. Proofs are **pending** until they are included in a Bitcoin block (usually a few hours); until then, verification may report that the calendar attestation is not yet complete.

```bash
pip install opentimestamps-client
ots upgrade seals/main-b948c79.txt.ots seals/manifest-b948c79.sha256.ots
ots verify seals/main-b948c79.txt.ots
ots verify seals/manifest-b948c79.sha256.ots
```

`ots verify` checks that the file’s SHA-256 matches the digest attested in the proof.

## Licensing & attribution

- **Source code:** [MIT LICENSE](LICENSE)
- **Public data:** Contains public sector information licensed under the **Open Government Licence v3.0**. **Source: NISRA / OpenDataNI.** This project does not imply official government endorsement.

## Legal & analytical disclaimer

`validated_demand_score` values are **statistical/heuristic estimates** from public demographic and trend signals—not audited retail POS sales, financial advice, or investment recommendations. **No personal data** is processed; inputs are aggregated only. Third-party trademarks belong to their owners. Software is provided **"AS IS"** under MIT. See [LEGAL_DISCLAIMER.md](LEGAL_DISCLAIMER.md).

## Security

See [SECURITY_AUDIT.md](SECURITY_AUDIT.md) for findings, mitigations, and test verification. Ingest HTTP is restricted to an allowlist (`NIYP_*` settings in `src/config.py`).