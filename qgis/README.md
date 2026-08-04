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

## Fond de carte (contexte)

### Option A — Orthophotos IGN (recommandé, fonctionne)

1. `Couche → Ajouter une couche → Ajouter une couche WMS/WMTS…`
2. **Nouveau** :
   - Nom : `IGN Géoportail`
   - URL : `https://data.geopf.fr/wmts?SERVICE=WMTS&REQUEST=GetCapabilities`
3. **Connecter** → choisir `ORTHOIMAGERY.ORTHOPHOTOS` (ou `GEOGRAPHICALGRIDSYSTEMS.PLANIGNV2`)
4. **Ajouter**, puis placer la couche **tout en bas** du panneau Couches

### Option B — Tuiles XYZ (OSM)

Dans le panneau **Navigateur** → clic droit **XYZ Tiles** → Nouvelle connexion :

- Nom : `OpenStreetMap`
- URL : `https://tile.openstreetmap.org/{z}/{x}/{y}.png`

### Option C — Web-SIG de l’observatoire (navigateur)

Le portail **Nout Bord’Mer / OSI** : https://osi.osureunion.fr/  
Utile pour contextualiser le projet, mais ce n’est pas un flux WMS à brancher dans QGIS.

## WMS Observatoire — indisponible

L’URL documentée sur le site de l’observatoire :

`https://datacarto.observatoire-littoral-lareunion.fr/wms`

renvoie **Host not found (NXDOMAIN)** : le sous-domaine n’existe plus côté DNS.
Ce n’est pas un problème de QGIS ni de ton réseau. Utiliser les options A/B/C ci-dessus.

## Exporter la carte vers GitHub

Script : `qgis/scripts/export_map_to_github.py`

1. Cadre ta carte dans QGIS (zoom + couches visibles)
2. **Extensions → Console Python → Afficher l’éditeur**
3. Ouvre le script, vérifie `REPO_DIR`, exécute (`PUSH = True`)

Ça écrit `qgis/exports/latest.png` puis fait `git commit` + `push`.
