# Note méthodo — indicateur d’exposition côtière

**Auteur :** Pierre Kopaczewski  
**Date :** août 2026

## Données

| Couche | Source | EPSG |
| --- | --- | --- |
| Nature du trait de côte | GéoLittoral (Cerema) | 2975 |
| Évolution du trait de côte | GéoLittoral | 2975 |
| Communes 974 | geo.api.gouv.fr | 4326 → 2975 |

## Indicateur

Pour \(d \in \{50, 100, 200\}\) m :

1. Union du trait de côte
2. Buffer de rayon \(d\)
3. Intersection avec les communes
4. Surface (ha) et % de la commune

Le buffer est bilatéral (terre + mer), puis clipé par les communes.  
Ce n’est pas un modèle de submersion (pas de MNT).

## Chaîne technique

```text
Shapefile / GeoJSON → GeoPandas → exports GeoJSON/CSV
                     → PostGIS (optionnel)
                     → export carte QGIS (PNG + JSON)
```

Voir `scripts/compute_indicator.py` et `qgis/scripts/export_map_to_github.py`.
