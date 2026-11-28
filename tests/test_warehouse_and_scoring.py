"""REQ-015: Warehouse and scoring tests (REQ-001, REQ-005, REQ-006)."""

from pathlib import Path

import pytest

from src.config import LGD_REGISTRY, resolve_lgd, settings
from src.warehouse.engine import build_warehouse, query_scored_gift, query_trending


@pytest.fixture(scope="module")
def warehouse(tmp_path_factory):
  db = tmp_path_factory.mktemp("wh") / "warehouse.duckdb"
  settings.warehouse_path = db
  counts = build_warehouse()
  yield counts
  if db.is_file():
    db.unlink(missing_ok=True)


def test_lgd_resolution_req001():
  assert resolve_lgd("belfast") == "N09000003"
  assert resolve_lgd("londonderry") == "N09000005"
  assert resolve_lgd("N09000010") == "N09000010"
  assert resolve_lgd("unknown-city") is None


def test_five_cities_req001(warehouse):
  assert warehouse["cities"] == 5
  assert len(LGD_REGISTRY) == 5


def test_validated_rule_req006(warehouse):
  rows = query_trending(limit=200)
  assert rows
  validated = [r for r in rows if r["validation_status"] == "VALIDATED"]
  assert validated, "Expected VALIDATED rows with >=2 sources"
  for r in validated:
    assert r["source_count"] >= 2
    assert 0 <= float(r["validated_demand_score"]) <= 100


def test_scored_rows_present(warehouse):
  assert warehouse["scored_rows"] >= 5


def test_experience_voucher_lisburn_proxy_spread_not_scoring_bug(warehouse):
  """Document deterministic proxy spread: Lisburn scores lower for this slug (not a formula bug)."""
  by_city = {r["city_name"]: r for r in query_scored_gift("experience-voucher")}
  lisburn = float(by_city["Lisburn"]["validated_demand_score"])
  belfast = float(by_city["Belfast"]["validated_demand_score"])
  assert lisburn < belfast
  assert abs(lisburn - 52.74) < 0.01
  assert abs(belfast - 87.83) < 0.01