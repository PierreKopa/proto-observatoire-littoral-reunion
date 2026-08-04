# Script PyQGIS — exporter la carte visible et la publier sur GitHub
#
# Usage :
#   1. Cadre la vue dans QGIS
#   2. Console Python → Éditeur → ouvrir ce fichier → exécuter
#
# Effet :
#   - qgis/exports/carte_qgis_YYYYMMDD_HHMMSS.png
#   - qgis/exports/carte_qgis_YYYYMMDD_HHMMSS.json  (métadonnées de la capture)
#   - qgis/exports/latest.png / latest.json         (écrasés à chaque fois)
#   - git commit + push

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime
from pathlib import Path

from qgis.core import (
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsMapRendererParallelJob,
    QgsProject,
    QgsWkbTypes,
)
from qgis.PyQt.QtCore import QSize
from qgis.PyQt.QtGui import QColor, QImage, QPainter
from qgis.utils import iface

# --- À adapter si besoin -------------------------------------------------------
REPO_DIR = Path("/Users/pierrekopa/Documents/CV CNRS/proto-observatoire-littoral-reunion")
EXPORTS_DIR = REPO_DIR / "qgis" / "exports"
PUSH = True
# ------------------------------------------------------------------------------


def run_git(args: list[str]) -> None:
    result = subprocess.run(
        ["git", *args],
        cwd=str(REPO_DIR),
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"git {' '.join(args)} a échoué:\n{result.stderr or result.stdout}"
        )
    if result.stdout.strip():
        print(result.stdout.strip())


def file_md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()[:12]


def extent_dict(extent) -> dict:
    return {
        "xmin": round(extent.xMinimum(), 6),
        "ymin": round(extent.yMinimum(), 6),
        "xmax": round(extent.xMaximum(), 6),
        "ymax": round(extent.yMaximum(), 6),
        "width": round(extent.width(), 6),
        "height": round(extent.height(), 6),
        "center": {
            "x": round(extent.center().x(), 6),
            "y": round(extent.center().y(), 6),
        },
    }


def transform_extent(extent, src_crs, dst_crs):
    if src_crs == dst_crs:
        return extent
    xform = QgsCoordinateTransform(src_crs, dst_crs, QgsProject.instance())
    return xform.transformBoundingBox(extent)


def layer_info(layer, visible: bool) -> dict:
    source = layer.source() if layer.source() else None
    if source:
        # Relativiser / tronquer pour ne pas exposer le chemin absolu local
        try:
            src_path = Path(source.split("|")[0])
            if src_path.is_absolute() and (
                REPO_DIR in src_path.parents or src_path == REPO_DIR
            ):
                rel = src_path.relative_to(REPO_DIR)
                extras = source[len(str(src_path)) :]
                source = str(rel) + extras
            else:
                source = src_path.name + (
                    source[len(str(src_path)) :] if "|" in source else ""
                )
        except Exception:
            source = Path(source.split("|")[0]).name
        source = source[:300]

    info = {
        "id": layer.id(),
        "name": layer.name(),
        "visible": visible,
        "type": layer.type().name if hasattr(layer.type(), "name") else str(layer.type()),
        "crs": layer.crs().authid() if layer.crs().isValid() else None,
        "source": source,
    }
    # Vecteur
    if hasattr(layer, "featureCount"):
        try:
            info["feature_count"] = int(layer.featureCount())
        except Exception:
            info["feature_count"] = None
    if hasattr(layer, "geometryType"):
        try:
            info["geometry"] = QgsWkbTypes.geometryDisplayString(layer.geometryType())
        except Exception:
            pass
    if hasattr(layer, "fields"):
        try:
            info["fields"] = [f.name() for f in layer.fields()][:40]
        except Exception:
            pass
    # Étendue de la couche
    try:
        le = layer.extent()
        if not le.isEmpty():
            info["extent"] = extent_dict(le)
    except Exception:
        pass
    return info


def collect_capture_metadata(stamp: str, out_path: Path, png_md5: str, changed: bool) -> dict:
    canvas = iface.mapCanvas()
    project = QgsProject.instance()
    map_crs = canvas.mapSettings().destinationCrs()
    if not map_crs.isValid():
        map_crs = project.crs()

    extent = canvas.extent()
    wgs84 = QgsCoordinateReferenceSystem("EPSG:4326")
    extent_wgs84 = transform_extent(extent, map_crs, wgs84)

    root = project.layerTreeRoot()
    layers = []
    for layer in project.mapLayers().values():
        node = root.findLayer(layer.id())
        visible = bool(node.isVisible()) if node is not None else layer in canvas.layers()
        layers.append(layer_info(layer, visible))

    # Ordre d'affichage (bas → haut côté canvas = reverse souvent)
    render_order = [lyr.name() for lyr in canvas.layers()]

    return {
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        "stamp": stamp,
        "file": out_path.name,
        "bytes": out_path.stat().st_size,
        "md5_12": png_md5,
        "changed": changed,
        "project": {
            "title": project.title() or Path(project.fileName()).stem or None,
            "path": project.fileName() or None,
            "crs": project.crs().authid() if project.crs().isValid() else None,
        },
        "map": {
            "crs": map_crs.authid() if map_crs.isValid() else None,
            "scale": round(canvas.scale(), 2),
            "rotation_deg": round(canvas.rotation(), 3),
            "canvas_size_px": {
                "width": canvas.width(),
                "height": canvas.height(),
            },
            "extent": extent_dict(extent),
            "extent_wgs84": extent_dict(extent_wgs84),
            "bbox_wgs84": [
                round(extent_wgs84.xMinimum(), 6),
                round(extent_wgs84.yMinimum(), 6),
                round(extent_wgs84.xMaximum(), 6),
                round(extent_wgs84.yMaximum(), 6),
            ],
        },
        "layers_visible_count": sum(1 for L in layers if L["visible"]),
        "layers_total_count": len(layers),
        "render_order_top_to_bottom": list(reversed(render_order)),
        "layers": layers,
        "script": "qgis/scripts/export_map_to_github.py",
        "notes": "Métadonnées de la vue canvas QGIS au moment de l'export.",
    }


def render_canvas_to_png(path: Path) -> None:
    """Rendu propre de la carte visible (plus fiable que saveAsImage seul)."""
    canvas = iface.mapCanvas()
    canvas.redrawAllLayers()
    canvas.refresh()

    settings = canvas.mapSettings()
    settings.setOutputSize(QSize(max(canvas.width(), 800), max(canvas.height(), 600)))
    settings.setBackgroundColor(QColor(255, 255, 255))

    job = QgsMapRendererParallelJob(settings)
    job.start()
    job.waitForFinished()

    image = job.renderedImage()
    if image.isNull():
        print("Rendu parallèle vide — repli sur saveAsImage().")
        canvas.saveAsImage(str(path))
        return

    out = QImage(image.size(), QImage.Format_ARGB32_Premultiplied)
    out.fill(QColor(255, 255, 255))
    painter = QPainter(out)
    painter.drawImage(0, 0, image)
    painter.end()

    if not out.save(str(path), "PNG"):
        raise RuntimeError(f"Impossible d'écrire {path}")


def main() -> None:
    if not REPO_DIR.is_dir():
        raise RuntimeError(f"REPO_DIR introuvable : {REPO_DIR}")

    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = EXPORTS_DIR / f"carte_qgis_{stamp}.png"
    meta_stamp_path = EXPORTS_DIR / f"carte_qgis_{stamp}.json"
    latest_path = EXPORTS_DIR / "latest.png"
    meta_path = EXPORTS_DIR / "latest.json"

    old_md5 = file_md5(latest_path) if latest_path.exists() else None

    render_canvas_to_png(out_path)
    if not out_path.exists() or out_path.stat().st_size == 0:
        raise RuntimeError("Échec de l'export image (fichier vide ou absent).")

    if latest_path.exists():
        latest_path.unlink()
    latest_path.write_bytes(out_path.read_bytes())

    new_md5 = file_md5(latest_path)
    meta = collect_capture_metadata(
        stamp=stamp,
        out_path=out_path,
        png_md5=new_md5,
        changed=old_md5 != new_md5,
    )
    payload = json.dumps(meta, ensure_ascii=False, indent=2)
    meta_path.write_text(payload, encoding="utf-8")
    meta_stamp_path.write_text(payload, encoding="utf-8")

    print(f"Export OK → {out_path}")
    print(f"Meta       → {meta_path}")
    print(f"           → {meta_stamp_path}")
    print(
        f"Vue CRS={meta['map']['crs']} scale=1:{meta['map']['scale']} "
        f"bbox_wgs84={meta['map']['bbox_wgs84']}"
    )
    print(
        f"Couches visibles : {meta['layers_visible_count']}/{meta['layers_total_count']} "
        f"→ {[L['name'] for L in meta['layers'] if L['visible']]}"
    )
    if old_md5 == new_md5:
        print(
            "ATTENTION : latest.png a le même contenu que l'ancien "
            "(la vue QGIS n'a peut‑être pas changé)."
        )
    else:
        print(f"Contenu bien mis à jour (ancien md5={old_md5}).")

    if not PUSH:
        print("PUSH=False — arrêt après export local.")
        return

    run_git(["rev-parse", "--is-inside-work-tree"])
    run_git(
        [
            "add",
            "-f",
            "qgis/exports/latest.png",
            "qgis/exports/latest.json",
            f"qgis/exports/{out_path.name}",
            f"qgis/exports/{meta_stamp_path.name}",
        ]
    )

    status = subprocess.run(
        ["git", "status", "--porcelain", "--", "qgis/exports"],
        cwd=str(REPO_DIR),
        capture_output=True,
        text=True,
    )
    if not status.stdout.strip():
        print("Rien de nouveau à committer (git ne voit pas de diff).")
        return

    print("Changements git :")
    print(status.stdout)
    run_git(["commit", "-m", f"Publier capture QGIS ({stamp})."])
    run_git(["push", "origin", "HEAD"])

    print("Publié sur GitHub.")
    print(
        "Image :\n"
        f"https://raw.githubusercontent.com/PierreKopa/proto-observatoire-littoral-reunion/main/qgis/exports/latest.png?t={stamp}"
    )
    print(
        "Métadonnées :\n"
        "https://raw.githubusercontent.com/PierreKopa/proto-observatoire-littoral-reunion/main/qgis/exports/latest.json"
    )


main()
