# Note méthodologique — prototype d’exposition côtière

**Auteur :** Pierre Kopaczewski  
**Date :** août 2026  
**Statut :** prototype pédagogique (initiation géomatique)

---

## 1. Objectif

Produire un **indicateur simplifié d’exposition côtière** à La Réunion pour :

- apprendre la chaîne **données ouvertes → traitement spatial → BDD / exports → Web map**
- se familiariser avec les notions utiles à un observatoire des risques côtiers
  (trait de côte, indicateur, croisement d’enjeux)

Ce document assume explicitement des **hypothèses simplificatrices**.

---

## 2. Données

| Couche | Source | EPSG source | Usage |
| --- | --- | --- | --- |
| Nature du trait de côte | GéoLittoral (Cerema) | 2975 | Ligne de rivage |
| Évolution du trait de côte | GéoLittoral / indicateur national d’érosion | 2975 | Zones à taux négatif |
| Communes 974 | geo.api.gouv.fr | 4326 → 2975 | Enjeux administratifs |

Toutes les analyses sont faites en **EPSG:2975** (mètres).

---

## 3. Indicateur principal — buffer d’exposition

### Définition

Pour une distance \(d \in \{50, 100, 200\}\) mètres :

1. Union des segments de trait de côte
2. Buffer de rayon \(d\) (bilatéral)
3. Intersection avec chaque polygone de commune
4. Calcul de la surface résultante (m² / ha) et du % de la commune

### Lecture

La surface « exposée » représente la portion de commune située à moins de \(d\) mètres
du trait de côte **dans cette hypothèse naïve**.

### Limites

- Le buffer est **bilatéral** : une partie tombe en mer avant clip communal
- Ce n’est **pas** une emprise de submersion (pas de MNT, pas de niveau marin, pas de rugosité)
- Les enjeux (bâti, infrastructures, population) ne sont pas encore croisés
- Aucune validation terrain / expert

---

## 4. Couche secondaire — érosion (taux < 0)

Les polygones d’évolution du trait de côte dont le champ `taux` est **strictement négatif**
(et différent de la sentinelle `-9999`) sont extraits pour la carte.

Cela illustre un **indicateur d’érosion** déjà produit nationalement, sans le recalculer.

---

## 5. Chaîne technique

```text
Shapefile / GeoJSON
   → GeoPandas (Python)  [chemin actuel, sans Docker]
   → exports GeoJSON + CSV
   → carte Leaflet

Parallèle prévu :
   → PostGIS (sql/01_schema.sql + 02_indicateur.sql)
   → QGIS (contrôle qualité / mise en page)
```

---

## 6. Résultats indicatifs (run local)

- Trait de côte : ~266 km
- Exposition 100 m ∩ communes : ~2 459 ha
- Communes les plus concernées en surface (buffer 100 m) :
  Saint-Philippe, Saint-Paul, Sainte-Rose, Saint-Pierre, Saint-Leu

Ces chiffres dépendent des données sources et des hypothèses ; ils servent de
**démonstration de pipeline**, pas de référence opérationnelle.

---

## 7. Pistes d’amélioration (si le poste le demande)

1. Buffer **côté terre uniquement** (différence avec plan d’eau / orientation)
2. Croisement avec **bâti OSM** ou fichiers locaux de gestion
3. Intégration d’un **MNT / Litto3D** pour un proxy de submersion
4. Industrialisation PostGIS (vues matérialisées, ETL, droits)
5. Publication via stack Web-SIG (GeoServer / MapStore / etc.)

---

## 8. Positionnement candidature

Ce projet montre une capacité à :

- entrer vite dans un **écosystème données littorales** réunionnais
- manipuler **traitements spatiaux**, exports et **Web mapping**
- documenter des **hypothèses et limites** (pratique de l’observatoire)

Il ne remplace pas une formation SIG confirmée ; il en constitue une **amorce concrète**.
