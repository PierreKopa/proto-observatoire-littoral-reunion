# proto-observatoire-littoral-reunion

Export automatique d’une carte QGIS vers GitHub (PNG + métadonnées JSON).

**Démo :** https://pierrekopa.github.io/proto-observatoire-littoral-reunion/

## Usage

Dans QGIS : console Python → ouvrir `qgis/scripts/export_map_to_github.py` → exécuter.

Produit :
- `qgis/exports/latest.png`
- `qgis/exports/latest.json` (calques, CRS, échelle, bbox)

## Contenu du dépôt

| Dossier | Rôle |
| --- | --- |
| `qgis/scripts/` | Scripts PyQGIS (export, buffer) |
| `qgis/exports/` | Captures publiées |
| `web/` | Page GitHub Pages |
| `scripts/` | Pipeline données / API locale |
| `sql/` | Schéma PostGIS optionnel |

## Données

Trait de côte et érosion : [GéoLittoral](https://www.geolittoral.developpement-durable.gouv.fr/telechargement-en-ligne-donnees-geolittoral-a802.html) (EPSG:2975).  
Communes 974 : [geo.api.gouv.fr](https://geo.api.gouv.fr).
