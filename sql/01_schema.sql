-- Schéma BDD support (aligné offre CNRS / Web-SIG)
CREATE EXTENSION IF NOT EXISTS postgis;

CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS indicators;

-- Trait de côte (nature du littoral)
CREATE TABLE IF NOT EXISTS raw.shoreline (
    gid serial PRIMARY KEY,
    source_id text,
    geom_macro integer,
    cat_geol text,
    length_m double precision,
    geom geometry(LineString, 2975)
);

-- Communes (enjeux)
CREATE TABLE IF NOT EXISTS raw.communes (
    gid serial PRIMARY KEY,
    code_insee text,
    nom text,
    geom geometry(MultiPolygon, 2975)
);

-- Indicateur national d'évolution du trait de côte (Cerema / GéoLittoral)
CREATE TABLE IF NOT EXISTS raw.erosion (
    gid serial PRIMARY KEY,
    taux double precision,
    duree double precision,
    geom geometry(MultiPolygon, 2975)
);

CREATE INDEX IF NOT EXISTS shoreline_geom_idx ON raw.shoreline USING GIST (geom);
CREATE INDEX IF NOT EXISTS communes_geom_idx ON raw.communes USING GIST (geom);
CREATE INDEX IF NOT EXISTS erosion_geom_idx ON raw.erosion USING GIST (geom);
