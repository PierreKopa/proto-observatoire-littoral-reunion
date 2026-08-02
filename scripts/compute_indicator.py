#!/usr/bin/env python3
"""
Pipeline prototype — indicateur d'exposition côtière (La Réunion).

Étapes :
1. Charger trait de côte (GéoLittoral) + communes 974
2. Buffer 50 / 100 / 200 m autour du trait de côte
3. Intersection communes → surface exposée (ha, % commune)
4. Extraire zones d'érosion (taux < 0) pour la carte
5. Exporter GeoJSON (WGS84) pour Leaflet + CSV synthèse
"""

from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
WEB_DATA = ROOT / "web" / "data"
EPSG = 2975
BUFFERS_M = (50, 100, 200)


def find_shp(folder: Path) -> Path:
    matches = list(folder.glob("*.shp"))
    if not matches:
        raise FileNotFoundError(f"Aucun shapefile dans {folder}")
    return matches[0]


def load_inputs() -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame, gpd.GeoDataFrame]:
    shoreline = gpd.read_file(find_shp(RAW / "nature_cote")).to_crs(EPSG)
    shoreline = shoreline[shoreline.geometry.notna() & ~shoreline.geometry.is_empty].copy()
    shoreline["length_m"] = shoreline.geometry.length

    communes = gpd.read_file(RAW / "communes_974.geojson").to_crs(EPSG)
    # geo.api.gouv.fr : code / nom
    communes = communes.rename(columns={"code": "code_insee", "nom": "nom"})
    if "code_insee" not in communes.columns:
        # fallback éventuel
        for c in ("codeInsee", "INSEE_COM", "code"):
            if c in communes.columns:
                communes = communes.rename(columns={c: "code_insee"})
                break
    if "nom" not in communes.columns:
        for c in ("nom", "name", "NOM"):
            if c in communes.columns:
                communes = communes.rename(columns={c: "nom"})
                break
    communes["nom"] = communes.get("nom", communes["code_insee"])
    communes = communes[["code_insee", "nom", "geometry"]].copy()

    erosion = gpd.read_file(find_shp(RAW / "evolution_tdc")).to_crs(EPSG)
    erosion = erosion[erosion.geometry.notna() & ~erosion.geometry.is_empty].copy()
    return shoreline, communes, erosion


def compute_exposure(
    shoreline: gpd.GeoDataFrame, communes: gpd.GeoDataFrame, distance_m: int
) -> gpd.GeoDataFrame:
    union_geom = (
        shoreline.union_all()
        if hasattr(shoreline, "union_all")
        else shoreline.unary_union
    )
    buf = gpd.GeoDataFrame(geometry=[union_geom.buffer(distance_m)], crs=EPSG)
    inter = gpd.overlay(communes, buf, how="intersection", keep_geom_type=False)
    inter = inter[~inter.geometry.is_empty].copy()
    inter["buffer_m"] = distance_m
    inter["area_m2"] = inter.geometry.area
    inter["area_ha"] = inter["area_m2"] / 10000.0
    commune_area = communes.set_index("code_insee").geometry.area
    inter["pct_commune"] = (
        inter["area_m2"] / inter["code_insee"].map(commune_area) * 100.0
    ).round(2)
    return inter


def erosion_hotspots(erosion: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    # taux en m/an ; -9999 = pas de mesure
    hot = erosion[(erosion["taux"] > -9999) & (erosion["taux"] < 0)].copy()
    hot["area_ha"] = hot.geometry.area / 10000.0
    return hot[["taux", "duree", "area_ha", "geometry"]]


def to_wgs84(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    return gdf.to_crs(4326)


def write_geojson(gdf: gpd.GeoDataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # simplify légèrement pour le web
    out = gdf.copy()
    out["geometry"] = out.geometry.simplify(tolerance=5, preserve_topology=True)
    out = to_wgs84(out)
    out.to_file(path, driver="GeoJSON")
    print(f"  GeoJSON → {path}")


def main() -> None:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    WEB_DATA.mkdir(parents=True, exist_ok=True)

    print("Chargement…")
    shoreline, communes, erosion = load_inputs()
    print(f"  trait de côte : {len(shoreline)} segments ({shoreline.length_m.sum()/1000:.1f} km)")
    print(f"  communes      : {len(communes)}")
    print(f"  érosion       : {len(erosion)} polygones")

    exposures = []
    for d in BUFFERS_M:
        print(f"Calcul buffer {d} m…")
        exp = compute_exposure(shoreline, communes, d)
        exposures.append(exp)
        write_geojson(
            exp[["code_insee", "nom", "buffer_m", "area_ha", "pct_commune", "geometry"]],
            WEB_DATA / f"exposure_{d}m.geojson",
        )
        exp.drop(columns="geometry").sort_values("area_ha", ascending=False).to_csv(
            PROCESSED / f"exposure_{d}m.csv", index=False
        )

    exposure_100 = exposures[1]
    summary = (
        exposure_100.groupby(["code_insee", "nom"], as_index=False)
        .agg(area_ha=("area_ha", "sum"), pct_commune=("pct_commune", "sum"))
        .sort_values("area_ha", ascending=False)
    )
    summary.to_csv(PROCESSED / "exposure_100m_by_commune.csv", index=False)

    print("Zones d'érosion (taux < 0)…")
    hot = erosion_hotspots(erosion)
    write_geojson(hot, WEB_DATA / "erosion_negative.geojson")

    # Couches de contexte pour la carte
    write_geojson(
        shoreline[["geom_macro", "cat_geol", "length_m", "geometry"]].rename(
            columns={"length_m": "long_m"}
        ),
        WEB_DATA / "shoreline.geojson",
    )
    write_geojson(communes, WEB_DATA / "communes.geojson")

    stats = {
        "projection_travail": "EPSG:2975",
        "shoreline_km": round(float(shoreline.length_m.sum() / 1000), 2),
        "n_communes": int(len(communes)),
        "buffer_m_default": 100,
        "exposure_100m_total_ha": round(float(exposure_100.area_ha.sum()), 2),
        "n_erosion_polygons_negative": int(len(hot)),
        "top_communes_100m": summary.head(5).to_dict(orient="records"),
        "disclaimer": (
            "Prototype pédagogique. Le buffer est bilatéral (terre+mer) puis "
            "intersecté avec les communes ; ce n'est pas un modèle de submersion."
        ),
    }
    (PROCESSED / "stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (WEB_DATA / "stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print("\nSynthèse buffer 100 m (top 5) :")
    print(summary.head(5).to_string(index=False))
    print(f"\nTotal exposé (100 m ∩ communes) : {stats['exposure_100m_total_ha']} ha")
    print("OK — pipeline terminé.")


if __name__ == "__main__":
    main()
