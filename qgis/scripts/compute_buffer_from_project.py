# Script PyQGIS — à coller dans la console Python de QGIS
# (Extensions → Console Python) ou enregistrer comme script Processing.
#
# Prérequis dans le projet QGIS :
#   - une couche linéaire "shoreline" (ou contenant "shore" / "cote" dans le nom)
#   - une couche polygone "communes"
#
# Effet :
#   - calcule un buffer 100 m ∩ communes
#   - ajoute le résultat comme nouvelle couche mémoire
#   - exporte un GeoJSON dans le dossier du projet (si défini)

from pathlib import Path

from qgis.core import (
    QgsFeature,
    QgsField,
    QgsGeometry,
    QgsProject,
    QgsVectorFileWriter,
    QgsVectorLayer,
    QgsWkbTypes,
)
from qgis.PyQt.QtCore import QVariant

BUFFER_M = 100


def _find_layer(*needles: str):
    needles = tuple(n.lower() for n in needles)
    for layer in QgsProject.instance().mapLayers().values():
        name = layer.name().lower()
        if any(n in name for n in needles):
            return layer
    return None


shore = _find_layer("shoreline", "shore", "cote", "rivage")
communes = _find_layer("communes", "commune")

if shore is None or communes is None:
    raise RuntimeError(
        "Couches introuvables. Renomme-les pour contenir "
        "'shoreline'/'cote' et 'communes', ou adapte _find_layer()."
    )

# Union + buffer du trait de côte
bufs = []
for feat in shore.getFeatures():
    if feat.geometry() and not feat.geometry().isEmpty():
        bufs.append(feat.geometry().buffer(BUFFER_M, 8))

if not bufs:
    raise RuntimeError("Aucune géométrie valide sur la couche rivage.")

merged = bufs[0]
for g in bufs[1:]:
    merged = merged.combine(g)

# Couche résultat
crs = communes.crs().authid()
out = QgsVectorLayer(f"Polygon?crs={crs}", f"exposure_{BUFFER_M}m", "memory")
prov = out.dataProvider()
prov.addAttributes(
    [
        QgsField("code_insee", QVariant.String),
        QgsField("nom", QVariant.String),
        QgsField("buffer_m", QVariant.Int),
        QgsField("area_ha", QVariant.Double),
    ]
)
out.updateFields()

# Champs communes (tolérant)
fields = {f.name().lower(): f.name() for f in communes.fields()}
code_field = fields.get("code_insee") or fields.get("code") or fields.get("insee")
nom_field = fields.get("nom") or fields.get("name") or fields.get("nom_com")

features = []
for feat in communes.getFeatures():
    geom = feat.geometry()
    if geom is None or geom.isEmpty():
        continue
    inter = geom.intersection(merged)
    if inter.isEmpty():
        continue
    area_ha = inter.area() / 10000.0
    f = QgsFeature(out.fields())
    f.setGeometry(inter)
    f.setAttributes(
        [
            str(feat[code_field]) if code_field else "",
            str(feat[nom_field]) if nom_field else feat.id(),
            BUFFER_M,
            round(area_ha, 2),
        ]
    )
    features.append(f)

prov.addFeatures(features)
out.updateExtents()
QgsProject.instance().addMapLayer(out)
print(f"OK — {len(features)} polygones ajoutés (buffer {BUFFER_M} m).")

# Export optionnel à côté du projet
proj_path = QgsProject.instance().fileName()
if proj_path:
    out_path = str(Path(proj_path).with_name(f"exposure_{BUFFER_M}m_qgis.geojson"))
    QgsVectorFileWriter.writeAsVectorFormat(
        out, out_path, "utf-8", out.crs(), "GeoJSON"
    )
    print(f"Export → {out_path}")
else:
    print("Projet non enregistré : pas d'export fichier (couche mémoire uniquement).")
