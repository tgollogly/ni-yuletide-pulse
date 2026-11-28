"""REQ-010: Color-coded PDF with charts, tables, hero, OGL & legal footer."""

from __future__ import annotations

import io
import logging
from datetime import datetime, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from src.config import (
    DEFAULT_PDF,
    HERO_IMAGE,
    LEGAL_DISCLAIMER_SHORT,
    OGL_ATTRIBUTION,
    REPORTS_DIR,
    STATUS_COLORS,
)
from src.warehouse.engine import query_trending

logger = logging.getLogger(__name__)


def _score_chart_path() -> Path:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    chart_path = REPORTS_DIR / "_score_chart.png"
    rows = query_trending(limit=15)
    if not rows:
        plt.figure(figsize=(8, 4))
        plt.title("No scored data")
        plt.savefig(chart_path, dpi=120, bbox_inches="tight")
        plt.close()
        return chart_path

    labels = [f"{r['city_name'][:3]}-{r['gift_label'][:12]}" for r in rows[:10]]
    scores = [float(r["validated_demand_score"]) for r in rows[:10]]
    bar_colors = [r.get("color_hex", "#64748B") for r in rows[:10]]

    plt.figure(figsize=(9, 4.5))
    plt.bar(range(len(labels)), scores, color=bar_colors)
    plt.xticks(range(len(labels)), labels, rotation=45, ha="right", fontsize=8)
    plt.ylabel("validated_demand_score")
    plt.title("Top NI Yuletide Gift Demand Estimates")
    plt.tight_layout()
    plt.savefig(chart_path, dpi=140, bbox_inches="tight")
    plt.close()
    return chart_path


def generate_pdf(output_path: Path | None = None) -> Path:
    """Build PDF report; returns path written."""
    output_path = output_path or DEFAULT_PDF
    output_path.parent.mkdir(parents=True, exist_ok=True)

    styles = getSampleStyleSheet()
    story: list = []
    doc = SimpleDocTemplate(str(output_path), pagesize=A4)

    story.append(Paragraph("<b>NI Yuletide Pulse — Christmas Gift Trends</b>", styles["Title"]))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(OGL_ATTRIBUTION, styles["Italic"]))
    story.append(Spacer(1, 0.2 * cm))
    story.append(Paragraph(LEGAL_DISCLAIMER_SHORT, styles["BodyText"]))
    story.append(Spacer(1, 0.4 * cm))

    if HERO_IMAGE.is_file() and HERO_IMAGE.stat().st_size > 0:
        story.append(Image(str(HERO_IMAGE), width=16 * cm, height=7 * cm))
        story.append(Spacer(1, 0.3 * cm))

    chart = _score_chart_path()
    if chart.is_file():
        story.append(Image(str(chart), width=16 * cm, height=8 * cm))
        story.append(Spacer(1, 0.3 * cm))

    rows = query_trending(limit=20)
    table_data = [
        ["City", "Gift", "Score", "Status", "Confidence"],
    ]
    for r in rows:
        table_data.append(
            [
                r["city_name"],
                r["gift_label"],
                str(r["validated_demand_score"]),
                r["validation_status"],
                r["confidence_band"],
            ]
        )

    t = Table(table_data, repeatRows=1)
    style_commands = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
    ]
    for i, r in enumerate(rows, start=1):
        status = r.get("validation_status", "")
        badge = STATUS_COLORS.get(status, "#94A3B8")
        style_commands.append(("BACKGROUND", (3, i), (3, i), colors.HexColor(badge)))
    t.setStyle(TableStyle(style_commands))
    story.append(t)

    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph(f"Generated: {ts}", styles["Normal"]))
    story.append(Paragraph(OGL_ATTRIBUTION, styles["Italic"]))

    doc.build(story)
    logger.info("Wrote PDF to %s", output_path)
    return output_path


def generate_pdf_bytes() -> bytes:
    buf = io.BytesIO()
    tmp = REPORTS_DIR / "_tmp_report.pdf"
    generate_pdf(tmp)
    data = tmp.read_bytes()
    buf.write(data)
    return buf.getvalue()