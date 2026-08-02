#!/usr/bin/env python3
"""Télécharge les données ouvertes nécessaires au prototype."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

SOURCES = {
    "nature_cote": {
        "url": "https://geolittoral.din.developpement-durable.gouv.fr/telechargement/couches_sig/N_nature_cote_L_reunion_epsg2975_042019_shape.zip",
        "dir": RAW / "nature_cote",
    },
    "evolution_tdc": {
        "url": "https://geolittoral.din.developpement-durable.gouv.fr/telechargement/couches_sig/N_evolution_trait_cote_S_reunion_epsg2975_062018_shape.zip",
        "dir": RAW / "evolution_tdc",
    },
}

COMMUNES_URL = (
    "https://geo.api.gouv.fr/departements/974/communes?geometry=contour&format=geojson"
)


def download_zip(url: str, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    print(f"→ {url}")
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(r.content)) as zf:
        zf.extractall(dest)
    print(f"  extrait dans {dest}")


def download_communes() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    out = RAW / "communes_974.geojson"
    print(f"→ {COMMUNES_URL}")
    r = requests.get(COMMUNES_URL, timeout=120)
    r.raise_for_status()
    out.write_bytes(r.content)
    print(f"  écrit {out} ({len(r.content)} octets)")


def main() -> None:
    for meta in SOURCES.values():
        download_zip(meta["url"], meta["dir"])
    download_communes()
    print("OK — données brutes prêtes.")


if __name__ == "__main__":
    main()
