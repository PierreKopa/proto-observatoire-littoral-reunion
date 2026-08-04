# Script PyQGIS — exporter la carte visible et la publier sur GitHub
#
# Usage :
#   1. Cadre la vue dans QGIS
#   2. Console Python → Éditeur → ouvrir ce fichier → exécuter
#
# Effet :
#   - qgis/exports/carte_qgis_YYYYMMDD_HHMMSS.png  (nouveau fichier à chaque fois)
#   - qgis/exports/latest.png                       (écrasé à chaque fois)
#   - qgis/exports/latest.json                      (horodatage anti-cache)
#   - git commit + push

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime
from pathlib import Path

from qgis.core import QgsMapRendererParallelJob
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
        # Repli
        print("Rendu parallèle vide — repli sur saveAsImage().")
        canvas.saveAsImage(str(path))
        return

    # Peindre sur fond blanc pour éviter PNG “fantômes”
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
    latest_path = EXPORTS_DIR / "latest.png"
    meta_path = EXPORTS_DIR / "latest.json"

    old_md5 = file_md5(latest_path) if latest_path.exists() else None

    render_canvas_to_png(out_path)
    if not out_path.exists() or out_path.stat().st_size == 0:
        raise RuntimeError("Échec de l'export image (fichier vide ou absent).")

    # Écrasement forcé de latest.png
    if latest_path.exists():
        latest_path.unlink()
    latest_path.write_bytes(out_path.read_bytes())

    new_md5 = file_md5(latest_path)
    meta = {
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        "stamp": stamp,
        "file": out_path.name,
        "bytes": latest_path.stat().st_size,
        "md5_12": new_md5,
        "changed": old_md5 != new_md5,
    }
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")

    print(f"Export OK → {out_path}")
    print(f"latest    → {latest_path} ({meta['bytes']} octets, md5={new_md5})")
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

    # URL avec anti-cache : raw.githubusercontent cache très fort sans query string
    print("Publié sur GitHub.")
    print(
        "Voir l'image (anti-cache) :\n"
        f"https://raw.githubusercontent.com/PierreKopa/proto-observatoire-littoral-reunion/main/qgis/exports/latest.png?t={stamp}"
    )
    print(
        "Ou via GitHub (souvent plus à jour) :\n"
        "https://github.com/PierreKopa/proto-observatoire-littoral-reunion/blob/main/qgis/exports/latest.png"
    )


main()
