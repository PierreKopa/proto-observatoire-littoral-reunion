# QGIS — pas à pas rapide

1. Installer QGIS (https://qgis.org)
2. `Couche → Ajouter une couche → Vecteur` et charger dans l'ordre :
   - `web/data/communes.geojson`
   - `web/data/exposure_100m.geojson`
   - `web/data/erosion_negative.geojson`
   - `web/data/shoreline.geojson`
3. Style suggéré :
   - communes : contour gris, fond transparent
   - exposure : orange semi-transparent, étiquette `nom`
   - erosion : rouge foncé
   - shoreline : trait bleu-vert épais
4. `Projet → Importer/Exporter → Exporter la carte au format image` → `qgis/exports/carte_exposition_100m.png`
5. (Option) Ajouter le WMS Observatoire du littoral pour contextualiser.
