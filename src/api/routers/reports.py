"""REQ-007, REQ-010: PDF report routes."""

from fastapi import APIRouter
from fastapi.responses import FileResponse

from src.api.schemas import PdfReportResponse
from src.config import DEFAULT_PDF
from src.reports.pdf_generator import generate_pdf

router = APIRouter(prefix="/api/v1/reports", tags=["reports"])


@router.post("/pdf", response_model=PdfReportResponse)
def create_pdf_report() -> PdfReportResponse:
    path = generate_pdf(DEFAULT_PDF)
    return PdfReportResponse(path=str(path), generated=True)


@router.get("/pdf/download")
def download_pdf():
    if not DEFAULT_PDF.is_file():
        generate_pdf(DEFAULT_PDF)
    return FileResponse(
        path=DEFAULT_PDF,
        media_type="application/pdf",
        filename="ni_xmas_trends_report.pdf",
    )