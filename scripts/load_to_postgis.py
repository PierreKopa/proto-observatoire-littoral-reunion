#!/usr/bin/env python3
"""Charge les GeoJSON traités dans PostGIS (si Docker est dispo)."""

from __future__ import annotations

import os
from pathlib import Path

import geopandas as gpd
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web" / "data"
DSN = os.getenv(
    "LITTORAL_DSN",
    "postgresql+psycopg2://littoral:littoral@localhost:5433/littoral",
)


def main() -> None:
    engine = create_engine(DSN)
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS raw"))
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS indicators"))

    layers = {
        ("raw", "shoreline"): WEB / "shoreline.geojson",
        ("raw", "communes"): WEB / "communes.geojson",
        ("raw", "erosion"): WEB / "erosion_negative.geojson",
        ("indicators", "exposure_buffer_100m"): WEB / "exposure_100m.geojson",
    }
    for (schema, table), path in layers.items():
        gdf = gpd.read_file(path).to_crs(2975)
        gdf.to_postgis(table, engine, schema=schema, if_exists="replace", index=False)
        print(f"OK {schema}.{table} ← {path.name} ({len(gdf)} entités)")


if __name__ == "__main__":
    main()
