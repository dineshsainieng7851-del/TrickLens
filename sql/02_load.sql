-- =====================================================================================
-- TrickLens ETL - load statements (project.md §15)
--
-- The Python ETL (etl/etl_pipeline.py) COPYs cleaned CSV data into the staging tables
-- below, then runs these named blocks in order. Each block is plain SQL, so the load can
-- also be done by hand in psql / the Neon SQL editor:
--   1. run "staging"            2. \copy stg_sites / stg_terms / stg_facts FROM '...csv' CSV HEADER
--   3. run the load_* blocks    4. run sql/04_materialized_views.sql
-- Fixed dimension rows (popularity bands, categories + 23 types, models, run date) are
-- seeded from src/constants.py and src/taxonomy.py by the ETL (single source of truth).
--
-- Blocks are separated by lines "-- name: <block>". Bind parameters use :name.
-- =====================================================================================

-- name: staging
CREATE UNLOGGED TABLE IF NOT EXISTS stg_sites (
    domain        VARCHAR(255),
    tld           VARCHAR(20),
    market        VARCHAR(20),
    tranco_rank   INT,
    full_coverage BOOLEAN
);
CREATE UNLOGGED TABLE IF NOT EXISTS stg_terms (
    term_id      VARCHAR(20),
    text         TEXT,
    word_count   INT,
    kw_candidate BOOLEAN,
    text_hash    CHAR(16),
    label_split  VARCHAR(5)
);
CREATE UNLOGGED TABLE IF NOT EXISTS stg_facts (
    term_id        VARCHAR(20),
    domain         VARCHAR(255),
    band_name      VARCHAR(20),
    model_name     VARCHAR(50),
    date_id        INT,
    true_label     SMALLINT,
    true_category  VARCHAR(50),
    true_type_code VARCHAR(5),
    pred_label     SMALLINT,
    pred_category  VARCHAR(50),
    pred_type_code VARCHAR(5),
    confidence     NUMERIC(5, 4)
);
TRUNCATE stg_sites, stg_terms, stg_facts;

-- name: load_dim_website
-- New sites are inserted; existing sites get refreshed attributes. full_coverage only
-- ever goes FALSE -> TRUE (a later full load of the site upgrades it).
INSERT INTO dim_website (domain, tld, market, tranco_rank, full_coverage)
SELECT DISTINCT ON (domain) domain, tld, COALESCE(market, 'Global'), tranco_rank, full_coverage
FROM stg_sites
ORDER BY domain, full_coverage DESC
ON CONFLICT (domain) DO UPDATE
SET tld = EXCLUDED.tld,
    market = EXCLUDED.market,
    tranco_rank = EXCLUDED.tranco_rank,
    full_coverage = dim_website.full_coverage OR EXCLUDED.full_coverage
WHERE (dim_website.tld, dim_website.market, dim_website.tranco_rank, dim_website.full_coverage)
      IS DISTINCT FROM
      (EXCLUDED.tld, EXCLUDED.market, EXCLUDED.tranco_rank,
       dim_website.full_coverage OR EXCLUDED.full_coverage);

-- name: load_dim_term
-- Term text never changes; only the label split can be added later (after labeling).
-- The WHERE skips no-op updates, so a re-run writes nothing (no table bloat).
INSERT INTO dim_term (term_id, text, word_count, kw_candidate, text_hash, label_split)
SELECT term_id, text, word_count, kw_candidate, text_hash, label_split
FROM stg_terms
ON CONFLICT (term_id) DO UPDATE
SET label_split = EXCLUDED.label_split
WHERE EXCLUDED.label_split IS NOT NULL
  AND dim_term.label_split IS DISTINCT FROM EXCLUDED.label_split;

-- name: fact_rejects
-- Staged fact rows whose keys can't be resolved (reported in etl/etl_log.txt, not loaded).
SELECT s.term_id,
       CASE
           WHEN t.term_id IS NULL       THEN 'unknown term_id'
           WHEN w.website_id IS NULL    THEN 'unknown website'
           WHEN p.popularity_id IS NULL THEN 'unknown popularity band'
           WHEN m.model_id IS NULL      THEN 'unknown model'
           WHEN d.date_id IS NULL       THEN 'unknown date'
           WHEN s.pred_category IS NOT NULL AND pc.category_id IS NULL THEN 'unknown pred category/type'
           WHEN s.true_category IS NOT NULL AND tc.category_id IS NULL THEN 'unknown true category/type'
       END AS reason
FROM stg_facts s
LEFT JOIN dim_term t       ON t.term_id = s.term_id
LEFT JOIN dim_website w    ON w.domain = s.domain
LEFT JOIN dim_popularity p ON p.band_name = s.band_name
LEFT JOIN dim_model m      ON m.model_name = s.model_name
LEFT JOIN dim_date d       ON d.date_id = s.date_id
LEFT JOIN dim_category pc  ON pc.category_name = s.pred_category
                          AND pc.type_code IS NOT DISTINCT FROM s.pred_type_code
LEFT JOIN dim_category tc  ON tc.category_name = s.true_category
                          AND tc.type_code IS NOT DISTINCT FROM s.true_type_code
WHERE t.term_id IS NULL OR w.website_id IS NULL OR p.popularity_id IS NULL
   OR m.model_id IS NULL OR d.date_id IS NULL
   OR (s.pred_category IS NOT NULL AND pc.category_id IS NULL)
   OR (s.true_category IS NOT NULL AND tc.category_id IS NULL);

-- name: delete_model_facts
-- Used with --replace when a model is retrained: drop its old facts first.
DELETE FROM fact_term_detection
WHERE model_id = (SELECT model_id FROM dim_model WHERE model_name = :model_name);

-- name: load_facts
-- Surrogate-key lookup by joining staged natural keys to the dimensions.
-- Incremental: (term_id, model_id) pairs already present are skipped.
INSERT INTO fact_term_detection (
    term_id, website_id, popularity_id, true_category_id, pred_category_id, model_id, date_id,
    true_label, pred_label, confidence, is_correct, is_labeled
)
SELECT s.term_id, w.website_id, p.popularity_id, tc.category_id, pc.category_id, m.model_id,
       s.date_id, s.true_label, s.pred_label, s.confidence,
       CASE WHEN s.true_label IS NULL THEN NULL ELSE (s.true_label = s.pred_label)::int END,
       s.true_label IS NOT NULL
FROM stg_facts s
JOIN dim_term t       ON t.term_id = s.term_id
JOIN dim_website w    ON w.domain = s.domain
JOIN dim_popularity p ON p.band_name = s.band_name
JOIN dim_model m      ON m.model_name = s.model_name
JOIN dim_date d       ON d.date_id = s.date_id
LEFT JOIN dim_category pc ON pc.category_name = s.pred_category
                         AND pc.type_code IS NOT DISTINCT FROM s.pred_type_code
LEFT JOIN dim_category tc ON tc.category_name = s.true_category
                         AND tc.type_code IS NOT DISTINCT FROM s.true_type_code
WHERE (s.pred_category IS NULL OR pc.category_id IS NOT NULL)
  AND (s.true_category IS NULL OR tc.category_id IS NOT NULL)
ON CONFLICT (term_id, model_id) DO NOTHING;

-- name: audit_counts
SELECT 'dim_website' AS table_name, COUNT(*) AS n_rows FROM dim_website
UNION ALL SELECT 'dim_popularity', COUNT(*) FROM dim_popularity
UNION ALL SELECT 'dim_category', COUNT(*) FROM dim_category
UNION ALL SELECT 'dim_model', COUNT(*) FROM dim_model
UNION ALL SELECT 'dim_term', COUNT(*) FROM dim_term
UNION ALL SELECT 'dim_date', COUNT(*) FROM dim_date
UNION ALL SELECT 'fact_term_detection', COUNT(*) FROM fact_term_detection;

-- name: facts_per_model
SELECT m.model_name, COUNT(f.detection_id) AS facts,
       COUNT(*) FILTER (WHERE f.is_labeled) AS labeled_facts,
       COALESCE(SUM(f.pred_label), 0) AS predicted_unfavorable
FROM dim_model m
LEFT JOIN fact_term_detection f ON f.model_id = m.model_id
GROUP BY m.model_name
ORDER BY m.model_name;
