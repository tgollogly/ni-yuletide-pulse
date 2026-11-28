"""REQ-007: City demographics route."""

from fastapi import APIRouter, HTTPException

from src.api.schemas import DemographicRow, DemographicsResponse
from src.config import LGD_REGISTRY, resolve_lgd
from src.warehouse.engine import query_city_demographics

router = APIRouter(prefix="/api/v1/cities", tags=["demographics"])


@router.get("/{city}/demographics", response_model=DemographicsResponse)
def city_demographics(city: str) -> DemographicsResponse:
    lgd = resolve_lgd(city)
    if not lgd:
        raise HTTPException(status_code=404, detail="Unknown city or LGD")
    rows_raw = query_city_demographics(lgd)
    if not rows_raw:
        raise HTTPException(status_code=404, detail="No demographics for city")
    meta = LGD_REGISTRY[lgd]
    rows = [DemographicRow.model_validate(r) for r in rows_raw]
    return DemographicsResponse(lgd_code=lgd, city_name=meta["name"], rows=rows)