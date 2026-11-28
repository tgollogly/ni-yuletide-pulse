"""REQ-007: Health and pipeline refresh."""

from fastapi import APIRouter

from src.api.schemas import HealthResponse, PipelineRefreshResponse
from src.config import settings
from src.ingestion.runner import run_ingestion

router = APIRouter(tags=["pipeline"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    ready = settings.warehouse_path.is_file()
    return HealthResponse(status="ok", warehouse_ready=ready)


@router.post("/api/v1/pipeline/refresh", response_model=PipelineRefreshResponse)
def pipeline_refresh() -> PipelineRefreshResponse:
    counts = run_ingestion()
    return PipelineRefreshResponse(ok=True, counts=counts)