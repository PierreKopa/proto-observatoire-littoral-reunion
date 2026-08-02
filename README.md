# Proto observatoire — exposition côtière (La Réunion)

**Dépôt :** https://github.com/PierreKopa/proto-observatoire-littoral-reunion  
**Carte en ligne :** https://pierrekopa.github.io/proto-observatoire-littoral-reunion/

Prototype pédagogique d’initiation à la géomatique, aligné sur le poste CNRS
[UAR3365-SANVIA-001](https://emploi.cnrs.fr/Offres/CDD/UAR3365-SANVIA-001/Default.aspx)
(ingénieur en science de l’information géographique, OSU-Réunion).

> Ce n’est **pas** un livrable scientifique ni un modèle de submersion.
> Objectif : montrer une montée en compétence rapide sur **QGIS / PostGIS / indicateur / Web map**.

## Ce que fait le prototype

1. Importe le **trait de côte** Réunion ([GéoLittoral](https://www.geolittoral.developpement-durable.gouv.fr/telechargement-en-ligne-donnees-geolittoral-a802.html?lang=fr))
2. Croise avec les **communes 974** ([geo.api.gouv.fr](https://geo.api.gouv.fr))
3. Calcule un indicateur simplifié : **buffer 50 / 100 / 200 m ∩ communes**
4. Affiche aussi les polygones d’**évolution du trait de côte** avec taux négatif (érosion)
5. Publie une petite **carte Leaflet**

Projection de travail : **EPSG:2975** (RGR92 / UTM 40S).

## Résultat rapide (pipeline déjà exécuté)

| Indicateur | Valeur |
| --- | --- |
| Longueur trait de côte | ~266 km |
| Exposition 100 m ∩ communes | ~2 459 ha |
| Top communes (surface buffer 100 m) | Saint-Philippe, Saint-Paul, Sainte-Rose… |

## Démarrage rapide (sans Docker)

```bash
cd proto-observatoire-littoral-reunion
python3 -m pip install -r requirements.txt
python3 scripts/download_data.py      # si data/raw est vide
python3 scripts/compute_indicator.py
cd web && python3 -m http.server 8000
# → http://localhost:8000
```

## Option PostGIS (si Docker installé)

```bash
docker compose up -d
# Puis importer les couches (ogr2ogr / QGIS DB Manager) dans raw.*
# et exécuter sql/02_indicateur.sql
```

Schéma prévu : `raw.shoreline`, `raw.communes`, `raw.erosion`, `indicators.*`.

## QGIS

1. Ouvrir QGIS
2. Ajouter les GeoJSON de `web/data/` **ou** se connecter à PostGIS (`localhost:5433`, db/user/pass `littoral`)
3. Ajouter éventuellement le WMS/WFS de l’[Observatoire du littoral](https://www.observatoire-littoral-lareunion.re/accueil/ressources-pedagogiques/donnees) :
   - WFS `https://datacarto.observatoire-littoral-lareunion.fr/wfs`
   - WMS `https://datacarto.observatoire-littoral-lareunion.fr/wms`
4. Exporter une carte PNG dans `qgis/exports/`

## Structure

```text
proto-observatoire-littoral-reunion/
├── README.md
├── docs/methodo.md
├── docker-compose.yml
├── sql/                 # schéma + indicateur PostGIS
├── scripts/             # download + compute (Python)
├── web/                 # carte Leaflet
├── data/raw|processed/
└── qgis/
```

## Sources de données

- Nature du trait de côte — GéoLittoral / Cerema (EPSG:2975)
- Évolution du trait de côte (indicateur national d’érosion) — GéoLittoral / Cerema
- Communes 974 — API Géo (contours)

## Limites (à rappeler en candidature)

- Buffer **bilatéral** (terre + mer), puis clipé par les communes
- Pas de MNT, pas de modèle hydro / submersion
- Pas de validation terrain
- Initiation personnelle, pas un produit d’observatoire

Voir `docs/methodo.md` pour le détail.
