# QGIS

## Charger les couches

`Couche → Ajouter une couche → Vecteur` :

- `web/data/communes.geojson`
- `web/data/exposure_100m.geojson`
- `web/data/erosion_negative.geojson`
- `web/data/shoreline.geojson`

Fond optionnel (WMTS IGN) :
`https://data.geopf.fr/wmts?SERVICE=WMTS&REQUEST=GetCapabilities`
→ `ORTHOIMAGERY.ORTHOPHOTOS`

## Export vers GitHub

Script : `qgis/scripts/export_map_to_github.py`

1. Cadre la carte
2. Console Python → ouvrir le script → exécuter (`PUSH = True`)

Génère `qgis/exports/latest.png` et `latest.json`, puis commit/push.
