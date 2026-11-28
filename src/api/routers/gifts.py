"""REQ-007: Gift trending and audit routes."""

import re

from fastapi import APIRouter, HTTPException, Query

from src.api.schemas import (
    GiftAuditResponse,
    SignalAuditRow,
    TrendingGiftRow,
    TrendingGiftsResponse,
)
from src.warehouse.engine import query_gift_audit, query_scored_gift, query_trending

router = APIRouter(prefix="/api/v1/gifts", tags=["gifts"])
SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


@router.get("/trending", response_model=TrendingGiftsResponse)
def trending_gifts(limit: int = Query(default=25, ge=1, le=100)) -> TrendingGiftsResponse:
    raw = query_trending(limit=limit)
    items = [TrendingGiftRow.model_validate(r) for r in raw]
    return TrendingGiftsResponse(items=items, count=len(items))


@router.get("/{slug}/audit", response_model=GiftAuditResponse)
def gift_audit(slug: str) -> GiftAuditResponse:
    if not SLUG_PATTERN.match(slug):
        raise HTTPException(status_code=400, detail="Invalid gift slug")
    scored_raw = query_scored_gift(slug)
    if not scored_raw:
        raise HTTPException(status_code=404, detail="Gift not found")
    signals_raw = query_gift_audit(slug)
    scored = [TrendingGiftRow.model_validate(r) for r in scored_raw]
    signals = []
    for row in signals_raw:
        captured = row.get("captured_at")
        if captured is not None:
            captured = str(captured)
        signals.append(SignalAuditRow(**{**row, "captured_at": captured}))
    return GiftAuditResponse(gift_slug=slug, scored=scored, signals=signals)