#!/usr/bin/env python3
"""
Mini-service Web mapping — exposition côtière Réunion.

Expose les couches GeoJSON et un calcul d'indicateur à la demande.
Démo pédagogique d'« infrastructure support au Web mapping » (API + données spatiales).

Lancer :
  python3 -m pip install -r requirements.txt
  python3 scripts/serve_api.py
  → http://127.0.0.1:8080/docs
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import geopandas as gpd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
WEB_DATA = WEB / "data"
RAW = ROOT / "data" / "raw"
EPSG = 2975

LAYER_FILES = {
    "communes": WEB_DATA / "communes.geojson",
    "shoreline": WEB_DATA / "shoreline.geojson",
    "erosion_negative": WEB_DATA / "erosion_negative.geojson",
    "exposure_50m": WEB_DATA / "exposure_50m.geojson",
    "exposure_100m": WEB_DATA / "exposure_100m.geojson",
    "exposure_200m": WEB_DATA / "exposure_200m.geojson",
}

app = FastAPI(
    title="Proto Observatoire Littoral — API",
    description=(
        "Service local d'initiation : couches GeoJSON + indicateur d'exposition "
        "(buffer ∩ communes). Prototype pédagogique, pas un modèle de submersion."
    ),
    version="0.1.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _read_json(path: Path) -> dict:
    if not path.exists():
        raise HTTPException(404, f"Fichier introuvable : {path.name}")
    return json.loads(path.read_text(encoding="utf-8"))


def _find_shp(folder: Path) -> Path:
    matches = list(folder.glob("*.shp"))
    if not matches:
        raise FileNotFoundError(folder)
    return matches[0]


def compute_exposure(buffer_m: float) -> gpd.GeoDataFrame:
    """Recalcule l'indicateur pour une distance de buffer libre (mètres)."""
    shoreline = gpd.read_file(_find_shp(RAW / "nature_cote")).to_crs(EPSG)
    communes = gpd.read_file(RAW / "communes_974.geojson").to_crs(EPSG)
    communes = communes.rename(columns={"code": "code_insee", "nom": "nom"})
    communes = communes[["code_insee", "nom", "geometry"]].copy()

    union_geom = (
        shoreline.union_all()
        if hasattr(shoreline, "union_all")
        else shoreline.unary_union
    )
    buf = gpd.GeoDataFrame(geometry=[union_geom.buffer(float(buffer_m))], crs=EPSG)
    inter = gpd.overlay(communes, buf, how="intersection", keep_geom_type=False)
    inter = inter[~inter.geometry.is_empty].copy()
    inter["buffer_m"] = float(buffer_m)
    inter["area_m2"] = inter.geometry.area
    inter["area_ha"] = inter["area_m2"] / 10000.0
    commune_area = communes.set_index("code_insee").geometry.area
    inter["pct_commune"] = (
        inter["area_m2"] / inter["code_insee"].map(commune_area) * 100.0
    ).round(2)
    return inter


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "project": "proto-observatoire-littoral-reunion"}


@app.get("/layers")
def list_layers() -> dict:
    return {
        "layers": [
            {
                "id": name,
                "path": str(path.relative_to(ROOT)),
                "available": path.exists(),
                "url": f"/layers/{name}",
            }
            for name, path in LAYER_FILES.items()
        ]
    }


@app.get("/layers/{layer_id}")
def get_layer(layer_id: str) -> JSONResponse:
    path = LAYER_FILES.get(layer_id)
    if path is None:
        raise HTTPException(404, f"Couche inconnue : {layer_id}")
    return JSONResponse(_read_json(path))


@app.get("/stats")
def stats() -> JSONResponse:
    return JSONResponse(_read_json(WEB_DATA / "stats.json"))


@app.get("/indicator/exposure")
def exposure_summary(
    buffer_m: int = Query(100, description="Distance de buffer prédéfinie : 50, 100 ou 200"),
    commune: Optional[str] = Query(None, description="Filtrer par nom de commune (contient)"),
) -> dict:
    """Synthèse à partir des exports pré-calculés (rapide)."""
    if buffer_m not in (50, 100, 200):
        raise HTTPException(
            400,
            "Pour un buffer libre, utilisez /indicator/compute?buffer_m=… "
            "(précalculs dispo : 50, 100, 200).",
        )
    path = WEB_DATA / f"exposure_{buffer_m}m.geojson"
    gdf = gpd.read_file(path)
    if commune:
        gdf = gdf[gdf["nom"].str.contains(commune, case=False, na=False)]
    rows = (
        gdf.groupby(["code_insee", "nom"], as_index=False)
        .agg(area_ha=("area_ha", "sum"), pct_commune=("pct_commune", "sum"))
        .sort_values("area_ha", ascending=False)
    )
    return {
        "buffer_m": buffer_m,
        "n_communes": int(len(rows)),
        "total_area_ha": round(float(rows["area_ha"].sum()), 2) if len(rows) else 0.0,
        "communes": rows.to_dict(orient="records"),
        "disclaimer": "Indicateur simplifié (buffer ∩ communes), pas un modèle de submersion.",
    }


@app.get("/indicator/compute")
def exposure_compute(
    buffer_m: float = Query(100, gt=0, le=2000, description="Buffer libre en mètres"),
    commune: Optional[str] = Query(None),
) -> dict:
    """
    Recalcule à la volée le buffer ∩ communes (utile pour tester d'autres distances).
    Plus lent que /indicator/exposure (relit les données brutes).
    """
    try:
        gdf = compute_exposure(buffer_m)
    except FileNotFoundError as exc:
        raise HTTPException(500, f"Données brutes manquantes : {exc}") from exc

    if commune:
        gdf = gdf[gdf["nom"].str.contains(commune, case=False, na=False)]

    summary = (
        gdf.groupby(["code_insee", "nom"], as_index=False)
        .agg(area_ha=("area_ha", "sum"), pct_commune=("pct_commune", "sum"))
        .sort_values("area_ha", ascending=False)
    )
    # GeoJSON WGS84 pour consommer depuis Leaflet / QGIS via URL
    geo = gdf[["code_insee", "nom", "buffer_m", "area_ha", "pct_commune", "geometry"]].copy()
    geo["geometry"] = geo.geometry.simplify(5, preserve_topology=True)
    geo = geo.to_crs(4326)

    return {
        "buffer_m": buffer_m,
        "n_communes": int(len(summary)),
        "total_area_ha": round(float(summary["area_ha"].sum()), 2) if len(summary) else 0.0,
        "communes": summary.round(2).to_dict(orient="records"),
        "geojson": json.loads(geo.to_json()),
        "disclaimer": "Calcul à la volée — prototype pédagogique.",
    }


@app.get("/")
def map_home() -> FileResponse:
    index = WEB / "index.html"
    if not index.exists():
        raise HTTPException(404, "web/index.html introuvable")
    return FileResponse(index)


# Données + assets carte (chemins relatifs de index.html : data/…)
if WEB_DATA.exists():
    app.mount("/data", StaticFiles(directory=str(WEB_DATA)), name="data")


def main() -> None:
    import uvicorn

    print("API docs  → http://127.0.0.1:8080/docs")
    print("Carte     → http://127.0.0.1:8080/")
    print("Exemple   → http://127.0.0.1:8080/indicator/exposure?buffer_m=100")
    uvicorn.run(app, host="127.0.0.1", port=8080, reload=False)


if __name__ == "__main__":
    main()
