-- =====================================================================================
-- TrickLens data warehouse - star schema (PostgreSQL 15+; tested on 16)
-- project.md §14, with fixes from context/open_issues.md #1-#3, #10 and the
-- test-split leakage guard (decision D-15).
--
-- Grain of the fact table: one term (sentence on one website) scored by one model.
-- Ground truth is stored as the model 'GroundTruth'.
--
-- Run:  psql "$DATABASE_URL" -f sql/01_schema.sql     (or: python -m etl.etl_pipeline --schema)
-- Idempotent: safe to re-run; it never drops data (use etl --reset for a clean rebuild).
-- =====================================================================================

-- ---------------------------------------------------------------- dimensions

CREATE TABLE IF NOT EXISTS dim_website (
    website_id    SERIAL PRIMARY KEY,
    domain        VARCHAR(255) UNIQUE NOT NULL,
    tld           VARCHAR(20),
    market        VARCHAR(20) NOT NULL DEFAULT 'Global',   -- Global / India
    tranco_rank   INT,                                     -- NULL = not in the Tranco list
    -- TRUE when ALL of the site's sentences are loaded. Prevalence ("% of sites with >= 1
    -- unfavorable term") only counts these sites; on Neon some sites carry only their
    -- labeled sentences (decision D-16).
    full_coverage BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS dim_popularity (
    popularity_id SERIAL PRIMARY KEY,
    band_name     VARCHAR(20) UNIQUE NOT NULL,             -- Top 1K ... Not ranked
    rank_min      INT,
    rank_max      INT,
    sort_order    SMALLINT NOT NULL
);

-- One row per category (term_type NULL, used by category-only models) and one row per
-- term type. NULLS NOT DISTINCT makes (category, NULL) unique too (open issue #1).
CREATE TABLE IF NOT EXISTS dim_category (
    category_id   SERIAL PRIMARY KEY,
    category_name VARCHAR(50) NOT NULL,                    -- Purchase & Billing, ..., Not Unfavorable
    term_type     VARCHAR(100),                            -- exact paper Table 2 name, or NULL
    type_code     VARCHAR(5),                              -- PB1 ... LG4, or NULL
    severity      SMALLINT NOT NULL CHECK (severity BETWEEN 0 AND 3),  -- our rating
    is_unfavorable BOOLEAN NOT NULL,
    CONSTRAINT uq_category_type UNIQUE NULLS NOT DISTINCT (category_name, term_type)
);

CREATE TABLE IF NOT EXISTS dim_model (
    model_id        SERIAL PRIMARY KEY,
    model_name      VARCHAR(50) UNIQUE NOT NULL,           -- GroundTruth, Rules, NB, LR, SVM, DistilBERT
    model_family    VARCHAR(10) NOT NULL,                  -- Human, Rules, ML, DL, LLM
    params_millions NUMERIC(8, 2)
);

CREATE TABLE IF NOT EXISTS dim_term (
    term_id      VARCHAR(20) PRIMARY KEY,                  -- T_0000001
    text         TEXT NOT NULL,
    word_count   INT,
    kw_candidate BOOLEAN,
    text_hash    CHAR(16),                                 -- same text on different sites = same hash
    label_split  VARCHAR(5) CHECK (label_split IN ('train', 'val', 'test'))  -- NULL = unlabeled
);

CREATE TABLE IF NOT EXISTS dim_date (
    date_id   INT PRIMARY KEY,                             -- YYYYMMDD of the run
    full_date DATE NOT NULL,
    month     SMALLINT NOT NULL,
    quarter   SMALLINT NOT NULL,
    year      SMALLINT NOT NULL
);

-- ---------------------------------------------------------------- fact

CREATE TABLE IF NOT EXISTS fact_term_detection (
    detection_id     BIGSERIAL PRIMARY KEY,
    term_id          VARCHAR(20) NOT NULL REFERENCES dim_term (term_id),
    website_id       INT NOT NULL REFERENCES dim_website (website_id),
    popularity_id    INT NOT NULL REFERENCES dim_popularity (popularity_id),
    true_category_id INT REFERENCES dim_category (category_id),     -- NULL when unlabeled
    pred_category_id INT REFERENCES dim_category (category_id),
    model_id         INT NOT NULL REFERENCES dim_model (model_id),
    date_id          INT NOT NULL REFERENCES dim_date (date_id),
    true_label       SMALLINT CHECK (true_label IN (0, 1)),          -- NULL when unlabeled
    pred_label       SMALLINT NOT NULL CHECK (pred_label IN (0, 1)),
    confidence       NUMERIC(5, 4) CHECK (confidence BETWEEN 0 AND 1), -- NULL for GroundTruth
    is_correct       SMALLINT CHECK (is_correct IN (0, 1)),          -- NULL when true_label is NULL
    is_labeled       BOOLEAN NOT NULL,
    CONSTRAINT uq_fact_term_model UNIQUE (term_id, model_id),
    CONSTRAINT ck_correct CHECK (
        (true_label IS NULL AND is_correct IS NULL)
        OR (true_label IS NOT NULL AND is_correct = (true_label = pred_label)::int)
    )
);

CREATE INDEX IF NOT EXISTS idx_fact_model      ON fact_term_detection (model_id);
CREATE INDEX IF NOT EXISTS idx_fact_site       ON fact_term_detection (website_id);
CREATE INDEX IF NOT EXISTS idx_fact_pop        ON fact_term_detection (popularity_id);
CREATE INDEX IF NOT EXISTS idx_fact_predcat    ON fact_term_detection (pred_category_id);
CREATE INDEX IF NOT EXISTS idx_fact_model_pred ON fact_term_detection (model_id, pred_label);
CREATE INDEX IF NOT EXISTS idx_fact_labeled    ON fact_term_detection (model_id) WHERE is_labeled;

-- ---------------------------------------------------------------- config + helper views

-- Which model the OLAP queries / dashboard treat as "best". Starts as 'Rules' and is
-- switched to 'DistilBERT' in Phase 6 without editing any query.
CREATE TABLE IF NOT EXISTS app_config (
    key   VARCHAR(50) PRIMARY KEY,
    value VARCHAR(200) NOT NULL
);
INSERT INTO app_config (key, value) VALUES ('best_model', 'Rules')
ON CONFLICT (key) DO NOTHING;

-- Facts of the best model only.
CREATE OR REPLACE VIEW v_fact_best AS
SELECT f.*
FROM fact_term_detection f
JOIN dim_model m  ON m.model_id = f.model_id
JOIN app_config c ON c.key = 'best_model' AND c.value = m.model_name;

-- Wide, analyst-friendly view (all names resolved). Handy for ad-hoc queries.
CREATE OR REPLACE VIEW v_fact_wide AS
SELECT f.detection_id, f.term_id, t.text, t.label_split,
       w.domain, w.tld, w.market, w.tranco_rank,
       p.band_name, p.sort_order AS band_order,
       m.model_name, m.model_family,
       tc.category_name AS true_category, tc.term_type AS true_type,
       pc.category_name AS pred_category, pc.term_type AS pred_type, pc.severity AS pred_severity,
       f.true_label, f.pred_label, f.confidence, f.is_correct, f.is_labeled, d.full_date
FROM fact_term_detection f
JOIN dim_term t       ON t.term_id = f.term_id
JOIN dim_website w    ON w.website_id = f.website_id
JOIN dim_popularity p ON p.popularity_id = f.popularity_id
JOIN dim_model m      ON m.model_id = f.model_id
JOIN dim_date d       ON d.date_id = f.date_id
LEFT JOIN dim_category tc ON tc.category_id = f.true_category_id
LEFT JOIN dim_category pc ON pc.category_id = f.pred_category_id;
