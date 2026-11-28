# NI Yuletide Pulse — live results report

> **Not retail sales data.** These are public **signals** scored into `validated_demand_score` — useful for the portfolio pipeline, not the high street ledger.

**Data fetched:** `2026-11-28T16:25:00Z`  
**Wikipedia series ends:** `2026-11-27`  
**Repro snapshot:** `data/raw/snapshots/20261128T162500/`  
**Engine:** 0.1.0

## Key findings at a glance

- **#1 gift category:** **Board Games** (**71.71** mean score), then **Local Experience Voucher** (**71.08**) and **Insulated Thermal Mug** (**70.43**).
- **Council scores (modelled spread, not local live demand):** Means **69.50** (Lisburn) → **68.74** (Newry), **0.76** apart—driven by **NISRA mid-year population estimates** and cohort fit, not council-specific trend APIs. Each council’s top row is **Board Games** (**72.27**–**71.28**). Matrix range **64.5–72.27**.
- **Wikipedia (global `en.wikipedia`, same value every council):** 7-day means — **Board_game** **530 → 585** into mid-November, **545** at **2026-11-27**; **Gin** daily low **676** on **2026-11-09**, 7-day mean **875** by **2026-11-27**; **Gift_card**, **STEM**, **Smart_speaker** ease to **58**, **46**, **38** vs early-November **72**, **59**, **44**.
- **Ingest mix:** **60 / 120** trend rows live-enriched; **60** proxy. Wikimedia **30/30**, OpenDataNI **30/30**; Reddit **0/30** (403); Google Trends **0/30** live (429).

> [!TIP]
> **Expert verdict:** Ranks favour **at-home and experience-style gifts** in this **heuristic blend**—not audited NI retail demand. **Wikipedia series are worldwide English Wikipedia traffic**, copied to every council; they do not prove local appetite. **NISRA MYE figures are annual mid-year population estimates**, so per-council differences are demographic weighting, not live council-level signals. **60/120** live trend rows and absent Reddit/Trends keep confidence **moderate**; rule-based HIGH flags are not market proof. Better NI insight needs geo-specific data and sales aggregates we do not ingest.

## Data sources & scope

| Layer | Dataset | Geographic / temporal honesty |
|-------|---------|------------------------------|
| Demographics | NISRA PxStat **`MYE01T09`** (MYE **2025** in this run) | **Annual mid-year estimates** by council and age band (OGL v3)—not real-time population. |
| Wikimedia | Pageviews REST, six articles | **Global** `en.wikipedia` daily views; **not** filtered to Northern Ireland. Ingest stores **one series per gift** and applies it to **all five councils**. |
| OpenDataNI | CKAN `package_show` | Metadata / provenance for MYE package. |
| Google Trends / Reddit | `pytrends` / public JSON | **No live rows** in this snapshot (429 / 403); proxy values used in scoring. |

**Lineage:** `data fetched 2026-11-28T16:25:00Z` · **Wikipedia data runs to `2026-11-27`** · [`fetch_manifest.json`](../data/raw/snapshots/20261128T162500/fetch_manifest.json)

## Why the earlier run had 0/120 live rows

The Wikimedia URL used `en.wikipedia.org` in the path segment. The Pageviews API requires **`en.wikipedia`** (no `.org`). That returned **HTTP 404** `invalid route`, so enrichment never ran. Reddit returned **HTTP 403 Blocked** in this environment.

## Live ingest summary (this run)

| Layer | Live rows | Source | HTTP / notes |
|-------|----------:|--------|----------------|
| Demographics | **40 / 40** | NISRA PxStat **`MYE01T09` mid-year estimates** | `ws-data.nisra.gov.uk` **200**, reference year **2025** |
| Wikimedia pageviews | **30 / 30** | 6 gifts × 5 councils (**same global series per gift**) | `en.wikipedia` **worldwide** traffic; **59** daily points through **2026-11-27** |
| OpenDataNI package | **30 / 30** | `package_show?id=mye01t09` | `admin.opendatani.gov.uk` **200** |
| Google Trends (`pytrends`) | **0 / 30** live | `GB-NIR` keywords | **429** in this snapshot—proxy fallback only |
| Reddit r/northernireland | **0 / 30** | public JSON | **403 Blocked** (`www` + `old`) |
| **Trend signals total** | **60 / 120** live-enriched (latest) | | **60** proxy fallback rows |
| Scored warehouse | 30 city × gift | DuckDB | |

Per-origin live counts (latest): `wikimedia_pageviews_live` **30**, `opendata_ni_package_live` **30** (Google Trends **429** in this ingest).

### Wikimedia gift → article map

| Gift (slug) | en.wikipedia article | Label in charts |
|-------------|---------------------|-----------------|
| `smart-home-speaker` | `Smart_speaker` | Smart speaker |
| `board-games` | `Board_game` | Board games |
| `craft-gin-set` | `Gin` | Craft gin |
| `experience-voucher` | `Gift_card` | Gift card |
| `kids-stem-kit` | `STEM` | STEM |
| `thermal-mug` | `Vacuum_flask` | Vacuum flask |

### Wikimedia articles (last daily views in series)

Global **`en.wikipedia`** traffic (not NI-specific); the same daily value is attached to each council in the warehouse.

| Gift | Article | Last views |
|------|---------|----------:|
| Craft Gin Gift Set | `Gin` | 942 |
| Board Games | `Board_game` | 524 |
| Local Experience Voucher | `Gift_card` | 52 |
| Kids STEM Kit | `STEM` | 49 |
| Smart Home Speaker | `Smart_speaker` | 33 |
| Insulated Thermal Mug | `Vacuum_flask` | (see live series) |

### Google Trends (GB-NIR)

| Keyword | Result |
|---------|--------|
| All six gift keywords | **429** in this snapshot → **proxy fallback** (0 live trend rows) |

Full HTTP diagnostics: [`fetch_manifest.json`](../data/raw/snapshots/20261128T162500/fetch_manifest.json).

## Key findings (live warehouse, fetched 2026-11-28)

Caveat: scores blend **live** and **proxy** signals; they are **not** audited Christmas sales.

1. **Board Games** leads on average (**71.71** mean across councils).
2. **Local Experience Voucher** second (**71.08** mean).
3. **Insulated Thermal Mug** third (**70.43** mean) with Wikipedia article **`Vacuum_flask`** (replacing sparse `Travel_mug` series).

### Scoring note (Board Games vs live pageviews)

High Wikipedia daily views on `Board_game` did not imply a high score under the old `recent_mean / peak` Wikimedia transform (recent average was small relative to a seasonal peak). The warehouse also mixed in per-council **proxy** Reddit values when Reddit returned **403**. Scores are a **blend of four sources plus cohort fit** — not pageviews alone. See `src/ingestion/trend_signals.py` and `scoring.sql`.

## Charts

Generated by [`scripts/generate_report_charts.py`](../scripts/generate_report_charts.py) at **280 DPI** (2× export).

![Top gifts](../assets/report/top-gifts-overall.png)

*How to read:* Bars rank mean demand score (0–100) across councils; colour = shared score bands; **#1** is bold; not retail sales data.

![Per council leader](../assets/report/per-city-top-signal.png)

*How to read:* Top gift per council; bar colour = score band; coloured council labels identify place only.

![Score heatmap](../assets/report/score-heatmap.png)

*How to read:* Every cell is a council×gift score; colour uses the same ≥70 / 67–69.9 / &lt;67 bands as the bar charts.

![Live Wikipedia trend](../assets/report/live-pageviews-trend.png)

*How to read:* Smoothed Wikipedia pageview trends per mapped article—public attention proxy, not the warehouse score.

![Live vs proxy rows](../assets/report/live-vs-proxy-signals.png)

*How to read:* Count of signal rows fetched live versus deterministic fallbacks in the latest ingest snapshot.

![Cohort view](../assets/report/cohort-breakdown.png)

*How to read:* Population share by cohort (bars) beside mean demand score for gifts tagged to that cohort (right axis).

## Top 12 city × gift scores

| Gift | Council | Score | Confidence |
|------|---------|------:|------------|
| Smart Home Speaker | Lisburn | 82.85 | HIGH |
| Smart Home Speaker | Newry | 82.85 | HIGH |
| Smart Home Speaker | Derry | 82.85 | HIGH |
| Smart Home Speaker | Belfast | 82.85 | HIGH |
| Smart Home Speaker | Armagh | 82.85 | HIGH |
| Insulated Thermal Mug | Lisburn | 75.88 | HIGH |
| Insulated Thermal Mug | Derry | 75.55 | HIGH |
| Insulated Thermal Mug | Belfast | 75.22 | HIGH |
| Insulated Thermal Mug | Armagh | 75.05 | HIGH |
| Insulated Thermal Mug | Newry | 74.88 | HIGH |
| Craft Gin Gift Set | Lisburn | 71.75 | HIGH |
| Craft Gin Gift Set | Derry | 70.69 | HIGH |

## Reproduce

```bash
pip install -e ".[dev]"
NIYP_ALLOW_LIVE_FETCH=true ni-yuletide-ingest
python scripts/generate_report_charts.py
python scripts/make_hero.py
```

To replay without network: use `data/raw/snapshots/20261128T162043/` and set `NIYP_ALLOW_LIVE_FETCH=false`.

## Attribution

Contains public sector information licensed under the **Open Government Licence v3.0**. **Source: NISRA / OpenDataNI** (mid-year population estimates). Wikimedia [Pageviews API](https://wikimedia.org/api/rest_v1/) provides **global English Wikipedia** article traffic—not NI-specific; replicated per council in this pipeline. See [LEGAL_DISCLAIMER.md](../LEGAL_DISCLAIMER.md).