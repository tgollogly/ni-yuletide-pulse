"""REQ-001, REQ-012, REQ-014: Settings, LGD map, palette, legal constants."""

from pathlib import Path
from typing import Final

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT: Final[Path] = Path(__file__).resolve().parent.parent
DATA_DIR: Final[Path] = REPO_ROOT / "data"
RAW_DIR: Final[Path] = DATA_DIR / "raw"
WAREHOUSE_PATH: Final[Path] = DATA_DIR / "warehouse.duckdb"
REPORTS_DIR: Final[Path] = REPO_ROOT / "reports"
ASSETS_DIR: Final[Path] = REPO_ROOT / "assets"
IMAGE_RELEASE_SUFFIX: Final[str] = "-v2026xmas"
HERO_IMAGE: Final[Path] = ASSETS_DIR / f"hero-ni-yuletide-pulse{IMAGE_RELEASE_SUFFIX}.png"
DEFAULT_PDF: Final[Path] = REPORTS_DIR / "ni_xmas_trends_report.pdf"

OGL_ATTRIBUTION: Final[str] = (
    "Contains public sector information licensed under the Open Government Licence v3.0. "
    "Source: NISRA / OpenDataNI."
)

LEGAL_DISCLAIMER_SHORT: Final[str] = (
    "Scores are statistical/heuristic validated_demand_score estimates from public "
    "demographic and trend signals—not audited retail POS sales, financial advice, or "
    "investment recommendations. No personal data is processed; inputs are aggregated only. "
    "Third-party trademarks belong to their owners. Software is provided AS IS under MIT."
)

# Colour-blind-friendly palette (Okabe–Ito inspired, adapted for NI councils)
LGD_REGISTRY: Final[dict[str, dict[str, str]]] = {
    "N09000003": {"name": "Belfast", "color": "#0072B2", "aliases": ["belfast"]},
    "N09000005": {
        "name": "Derry",
        "color": "#009E73",
        "aliases": ["derry", "londonderry", "derry/londonderry", "derry-londonderry"],
    },
    "N09000010": {
        "name": "Newry",
        "color": "#E69F00",
        "aliases": ["newry", "newry mourn and down", "newry-mourne-down"],
    },
    "N09000007": {
        "name": "Lisburn",
        "color": "#CC79A7",
        "aliases": ["lisburn", "lisburn castlereagh", "lisburn-castlereagh"],
    },
    "N09000002": {
        "name": "Armagh",
        "color": "#D55E00",
        "aliases": ["armagh", "armagh banbridge craigavon"],
    },
}

STATUS_COLORS: Final[dict[str, str]] = {
    "VALIDATED": "#16A34A",
    "EMERGING_UNVERIFIED": "#D97706",
    "HIGH": "#0284C7",
}

INGEST_ALLOWLIST_HOSTS: Final[frozenset[str]] = frozenset(
    {
        "www.reddit.com",
        "old.reddit.com",
        "query1.finance.yahoo.com",
        "trends.google.com",
        "trends.google.co.uk",
        "wikimedia.org",
        "api.wikimedia.org",
        "opendatani.gov.uk",
        "admin.opendatani.gov.uk",
        "www.nisra.gov.uk",
        "ws-data.nisra.gov.uk",
        "raw.githubusercontent.com",
    }
)

GIFT_COHORTS: Final[list[str]] = [
    "18-24",
    "25-34",
    "35-44",
    "45-54",
    "55-64",
    "65+",
    "families",
    "all_ages",
]


def resolve_lgd(city_key: str) -> str | None:
    """REQ-001: Normalize city slug or alias to LGD code."""
    key = city_key.strip().lower().replace("_", "-")
    for lgd, meta in LGD_REGISTRY.items():
        if key == lgd.lower():
            return lgd
        if key == meta["name"].lower():
            return lgd
        if key in meta["aliases"]:
            return lgd
    return None


class Settings(BaseSettings):
    """Runtime settings (REQ-013)."""

    model_config = SettingsConfigDict(env_prefix="NIYP_", extra="ignore")

    warehouse_path: Path = Field(default=WAREHOUSE_PATH)
    fetch_timeout_seconds: float = Field(default=15.0)
    ingest_max_retries: int = Field(default=3)
    allow_live_fetch: bool = Field(default=True)


settings = Settings()