#!/usr/bin/env python3
"""Rebuild assets/geo/ni-outline.json from Natural Earth 1:10m admin-1 (public domain)."""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path

from shapely.geometry import shape
from shapely.ops import unary_union

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "assets" / "geo" / "ni-outline.json"
NE_URL = (
    "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/"
    "geojson/ne_10m_admin_1_states_provinces.geojson"
)

NI_DISTRICTS = {
    "Derry", "Strabane", "Fermanagh", "Dungannon", "Armagh", "Newry and Mourne",
    "Limavady", "Coleraine", "Moyle", "Larne", "Carrickfergus", "Newtownabbey",
    "Belfast", "North Down", "Ards", "Down", "Magherafelt", "Omagh", "Mid Ulster",
    "Craigavon", "Banbridge", "Antrim", "Lisburn", "Ballymoney", "Ballymena", "Castlereagh",
}


def main() -> None:
    with urllib.request.urlopen(NE_URL, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    polys = [
        shape(f["geometry"])
        for f in data["features"]
        if f["properties"].get("adm0_a3") == "GBR" and f["properties"].get("name") in NI_DISTRICTS
    ]
    merged = unary_union(polys)
    if merged.geom_type == "MultiPolygon":
        merged = max(merged.geoms, key=lambda g: g.area)
    ring = list(merged.simplify(0.02).exterior.coords)
    simp = ring[:: max(1, len(ring) // 85)]
    payload = {
        "source": "Natural Earth 1:10m Admin 1 (public domain)",
        "licence": "Public domain — naturalearthdata.com",
        "attribution": "Made with Natural Earth.",
        "name": "Northern Ireland (union of NE admin-1 districts)",
        "coordinates": [[float(lon), float(lat)] for lon, lat in simp],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Wrote {OUT} ({len(simp)} vertices, {len(polys)} districts)")


if __name__ == "__main__":
    main()