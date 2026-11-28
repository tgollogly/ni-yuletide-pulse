"""REQ-004, REQ-011: Ingestion orchestration with rich CLI."""

from __future__ import annotations

import logging
import sys

from rich.console import Console
from rich.table import Table

from src.config import LGD_REGISTRY
from src.ingestion.nisra_demographics import load_demographics
from src.ingestion.trend_signals import collect_trend_signals
from src.warehouse.engine import build_warehouse

console = Console()
logger = logging.getLogger(__name__)


def _city_table() -> Table:
    table = Table(title="NI Yuletide Pulse — Canonical LGD palette (REQ-001)")
    table.add_column("LGD")
    table.add_column("City")
    table.add_column("Color")
    for lgd, meta in LGD_REGISTRY.items():
        table.add_row(lgd, meta["name"], meta["color"])
    return table


def run_ingestion(*, skip_warehouse: bool = False) -> dict[str, int]:
    """Run full ingest pipeline."""
    from pathlib import Path
    import json

    from src.config import RAW_DIR

    console.print(_city_table())
    console.print("[bold cyan]Fetching demographics…[/]")
    demo = load_demographics(use_cache=False)
    demo_live = sum(1 for r in demo if r.get("live_enriched"))
    console.print(f"[green]✓[/] {len(demo)} demographic rows ({demo_live} live)")

    console.print("[bold cyan]Collecting trend signals…[/]")
    signals = collect_trend_signals()
    sig_live = sum(1 for r in signals if r.get("live_enriched"))
    console.print(f"[green]✓[/] {len(signals)} signal rows ({sig_live} live-enriched)")
    latest = RAW_DIR / "latest_snapshot.txt"
    if latest.is_file():
        console.print(f"[dim]Snapshot:[/] data/raw/{latest.read_text(encoding='utf-8').strip()}")
    manifest_globs = sorted((RAW_DIR / "snapshots").glob("*/fetch_manifest.json"))
    if manifest_globs:
        manifest = json.loads(manifest_globs[-1].read_text(encoding="utf-8"))
        by_host = manifest.get("fetch_diagnostics") or {}
        if by_host:
            console.print("[dim]HTTP hosts:[/]" + ", ".join(f"{h}={d.get('last_status')}" for h, d in by_host.items()))

    counts = {"demographics": len(demo), "signals": len(signals)}
    if not skip_warehouse:
        console.print("[bold cyan]Building DuckDB warehouse…[/]")
        wh = build_warehouse(demo_rows=demo, signal_rows=signals)
        counts.update(wh)
        console.print(f"[green]✓[/] Warehouse ready: {wh}")
    return counts


def main() -> int:
    logging.basicConfig(level=logging.INFO)
    try:
        run_ingestion()
        console.print("[bold green]Ingestion complete.[/]")
        return 0
    except Exception as exc:
        console.print(f"[bold red]Ingestion failed:[/] {exc}")
        logger.exception("ingestion failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())