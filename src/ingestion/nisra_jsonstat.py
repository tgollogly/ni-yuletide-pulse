"""Live NISRA PxStat MYE01T09 → cohort demographics (OGL)."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

import numpy as np

from src.config import GIFT_COHORTS, LGD_REGISTRY
from src.ingestion.http_client import fetch_json

logger = logging.getLogger(__name__)

NISRA_CUBE_URL = (
    "https://ws-data.nisra.gov.uk/public/api.restful/"
    "PxStat.Data.Cube_API.ReadDataset/MYE01T09/JSON-stat/2.0/en"
)

AGE_BANDS: dict[str, range] = {
    "18-24": range(18, 25),
    "25-34": range(25, 35),
    "35-44": range(35, 45),
    "45-54": range(45, 55),
    "55-64": range(55, 65),
    "65+": range(65, 92),
}


def _position_index(cube: dict[str, Any], size: list[int], **selection: str) -> int:
    dims = list(cube["dimension"].keys())
    pos = [cube["dimension"][d]["category"]["index"].index(selection[d]) for d in dims]
    strides = [int(np.prod(size[i + 1 :])) for i in range(len(size))]
    return int(sum(p * s for p, s in zip(pos, strides, strict=True)))


def _latest_year(cube: dict[str, Any]) -> str:
    years = cube["dimension"]["TLIST(A1)"]["category"]["index"]
    return years[-1]


def _population_for_ages(
    values: np.ndarray, cube: dict[str, Any], size: list[int], lgd: str, year: str, ages: range
) -> float:
    total = 0.0
    age_index = cube["dimension"]["Age"]["category"]["index"]
    for age in ages:
        if str(age) not in age_index:
            continue
        idx = _position_index(
            cube,
            size,
            STATISTIC="MYE",
            **{"TLIST(A1)": year},
            LGD2014=lgd,
            Age=str(age),
            Sex="All",
        )
        val = values[idx]
        if not np.isnan(val):
            total += float(val)
    return total


def parse_demographics_from_cube(cube: dict[str, Any], *, source: str) -> list[dict[str, Any]]:
    size = cube["size"]
    values = np.array(cube["value"], dtype=float)
    year = _latest_year(cube)
    rows: list[dict[str, Any]] = []
    captured = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    for lgd, meta in LGD_REGISTRY.items():
        band_totals: dict[str, float] = {}
        for cohort, ages in AGE_BANDS.items():
            band_totals[cohort] = _population_for_ages(values, cube, size, lgd, year, ages)
        lgd_total = sum(band_totals.values()) or 1.0

        for cohort in GIFT_COHORTS:
            if cohort == "all_ages":
                share = 1.0
            elif cohort == "families":
                fam = (
                    band_totals.get("25-34", 0)
                    + band_totals.get("35-44", 0)
                    + band_totals.get("18-24", 0) * 0.5
                )
                share = round(fam / lgd_total, 6)
            elif cohort in band_totals:
                share = round(band_totals[cohort] / lgd_total, 6)
            else:
                share = round(1.0 / len(GIFT_COHORTS), 6)

            rows.append(
                {
                    "lgd_code": lgd,
                    "city_name": meta["name"],
                    "cohort": cohort,
                    "population_share": share,
                    "median_age_band": cohort,
                    "households_with_children_pct": round(0.22 + share * 0.3, 4),
                    "source": source,
                    "nisra_year": year,
                    "captured_at": captured,
                }
            )
    return rows


def fetch_live_demographics() -> tuple[list[dict[str, Any]] | None, dict[str, Any]]:
    cube, rec = fetch_json(NISRA_CUBE_URL)
    meta = {"url": NISRA_CUBE_URL, "fetch_ok": rec.ok, "status_code": rec.status_code, "error": rec.error}
    if not cube or "dimension" not in cube:
        return None, meta
    try:
        rows = parse_demographics_from_cube(cube, source="nisra_pxstat_mye01t09_live")
        meta["row_count"] = len(rows)
        meta["year"] = _latest_year(cube)
        return rows, meta
    except (KeyError, ValueError, IndexError) as exc:
        meta["parse_error"] = str(exc)
        return None, meta