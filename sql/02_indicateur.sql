-- Indicateur simplifié d'exposition côtière (prototype pédagogique)
-- Hypothèse : buffer de 100 m autour du trait de côte ∩ communes = surface potentiellement exposée

DROP TABLE IF EXISTS indicators.exposure_buffer_100m;
CREATE TABLE indicators.exposure_buffer_100m AS
WITH shoreline_buf AS (
    SELECT ST_Union(ST_Buffer(geom, 100)) AS geom
    FROM raw.shoreline
)
SELECT
    c.code_insee,
    c.nom,
    ST_Multi(ST_CollectionExtract(ST_Intersection(c.geom, b.geom), 3)) AS geom,
    ST_Area(ST_Intersection(c.geom, b.geom)) AS area_m2,
    ST_Area(ST_Intersection(c.geom, b.geom)) / 10000.0 AS area_ha,
    ROUND(
        (ST_Area(ST_Intersection(c.geom, b.geom)) / NULLIF(ST_Area(c.geom), 0) * 100.0)::numeric,
        2
    ) AS pct_commune
FROM raw.communes c
CROSS JOIN shoreline_buf b
WHERE ST_Intersects(c.geom, b.geom)
  AND NOT ST_IsEmpty(ST_Intersection(c.geom, b.geom));

CREATE INDEX exposure_buffer_100m_geom_idx
    ON indicators.exposure_buffer_100m USING GIST (geom);

-- Synthèse érosion (taux < 0, hors valeur sentinelle -9999)
DROP TABLE IF EXISTS indicators.erosion_summary;
CREATE TABLE indicators.erosion_summary AS
SELECT
    c.code_insee,
    c.nom,
    COUNT(e.gid) AS n_segments,
    SUM(ST_Area(ST_Intersection(c.geom, e.geom))) / 10000.0 AS erosion_area_ha,
    AVG(e.taux) FILTER (WHERE e.taux > -9999 AND e.taux < 0) AS taux_moyen_negatif
FROM raw.communes c
JOIN raw.erosion e
  ON ST_Intersects(c.geom, e.geom)
 AND e.taux IS NOT NULL
 AND e.taux > -9999
 AND e.taux < 0
GROUP BY c.code_insee, c.nom;
