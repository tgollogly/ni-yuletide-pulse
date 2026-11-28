"""REQ-007, REQ-008: Pydantic v2 API models."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from src.config import LEGAL_DISCLAIMER_SHORT, OGL_ATTRIBUTION


class ComplianceMeta(BaseModel):
    attribution: str = Field(default=OGL_ATTRIBUTION)
    disclaimer: str = Field(default=LEGAL_DISCLAIMER_SHORT)


class TrendingGiftRow(BaseModel):
    gift_slug: str
    gift_label: str
    lgd_code: str
    city_name: str
    color_hex: str
    cohort: str
    source_count: int
    validated_demand_score: float
    validation_status: Literal["VALIDATED", "EMERGING_UNVERIFIED"]
    confidence_band: Literal["HIGH", "MEDIUM", "LOW"]


class TrendingGiftsResponse(ComplianceMeta):
    items: list[TrendingGiftRow]
    count: int


class SignalAuditRow(BaseModel):
    lgd_code: str
    gift_slug: str
    source_key: str
    source_family: str | None = None
    signal_value: float
    captured_at: str | None = None


class GiftAuditResponse(ComplianceMeta):
    gift_slug: str
    scored: list[TrendingGiftRow]
    signals: list[SignalAuditRow]


class DemographicRow(BaseModel):
    lgd_code: str
    city_name: str
    color_hex: str
    cohort: str
    population_share: float
    households_with_children_pct: float
    source: str | None = None


class DemographicsResponse(ComplianceMeta):
    lgd_code: str
    city_name: str
    rows: list[DemographicRow]


class HealthResponse(ComplianceMeta):
    status: str
    warehouse_ready: bool


class PipelineRefreshResponse(ComplianceMeta):
    ok: bool
    counts: dict[str, int]


class PdfReportResponse(ComplianceMeta):
    path: str
    generated: bool


class ApiMetadata(BaseModel):
    name: str
    version: str
    attribution: str = OGL_ATTRIBUTION
    disclaimer: str = LEGAL_DISCLAIMER_SHORT