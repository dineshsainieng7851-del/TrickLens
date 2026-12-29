-- =====================================================================================
-- Materialized views for the web app (project.md §16 Q10). The app reads ONLY these.
-- They follow app_config.best_model through v_fact_best; refresh after every load:
--   python -m etl.etl_pipeline --refresh      (or the REFRESH statements at the bottom)
-- Prevalence only counts websites with full_coverage (decision D-16).
-- =====================================================================================

-- % of websites with >= 1 predicted unfavorable term, per popularity band (RQ4)
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_band_prevalence AS
WITH site_flags AS (
    SELECT f.website_id, f.popularity_id, MAX(f.pred_label) AS has_unfav,
           SUM(f.pred_label) AS unfav_terms, COUNT(*) AS terms
    FROM v_fact_best f
    JOIN dim_website w ON w.website_id = f.website_id
    WHERE w.full_coverage
    GROUP BY f.website_id, f.popularity_id
)
SELECT p.band_name, p.sort_order,
       COUNT(*) AS websites,
       SUM(s.has_unfav) AS websites_with_unfav,
       ROUND(100.0 * SUM(s.has_unfav) / NULLIF(COUNT(*), 0), 1) AS pct_sites_with_unfav,
       SUM(s.unfav_terms) AS unfav_terms,
       SUM(s.terms) AS terms
FROM site_flags s
JOIN dim_popularity p ON p.popularity_id = s.popularity_id
GROUP BY p.band_name, p.sort_order;

-- Predicted unfavorable terms per category / type
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_category_counts AS
SELECT c.category_name, c.term_type, c.type_code, c.severity, COUNT(*) AS n
FROM v_fact_best f
JOIN dim_category c ON c.category_id = f.pred_category_id
WHERE f.pred_label = 1
GROUP BY c.category_name, c.term_type, c.type_code, c.severity;

-- One row per fully covered website: for the Sample Sites page
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_site_summary AS
SELECT w.website_id, w.domain, w.tld, w.tranco_rank, p.band_name, p.sort_order,
       COUNT(*) AS total_terms,
       SUM(f.pred_label) AS flagged_terms,
       COALESCE(SUM(c.severity) FILTER (WHERE f.pred_label = 1), 0) AS trick_score
FROM v_fact_best f
JOIN dim_website w    ON w.website_id = f.website_id
JOIN dim_popularity p ON p.popularity_id = f.popularity_id
LEFT JOIN dim_category c ON c.category_id = f.pred_category_id
WHERE w.full_coverage
GROUP BY w.website_id, w.domain, w.tld, w.tranco_rank, p.band_name, p.sort_order;

-- Model quality on the held-out TEST split only (never train/val: leakage guard, D-15)
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_model_quality AS
SELECT m.model_name, m.model_family,
       COUNT(*) AS n,
       SUM(CASE WHEN f.true_label = 1 AND f.pred_label = 1 THEN 1 ELSE 0 END) AS tp,
       SUM(CASE WHEN f.true_label = 0 AND f.pred_label = 1 THEN 1 ELSE 0 END) AS fp,
       SUM(CASE WHEN f.true_label = 1 AND f.pred_label = 0 THEN 1 ELSE 0 END) AS fn,
       SUM(CASE WHEN f.true_label = 0 AND f.pred_label = 0 THEN 1 ELSE 0 END) AS tn
FROM fact_term_detection f
JOIN dim_model m ON m.model_id = f.model_id
JOIN dim_term t  ON t.term_id = f.term_id
WHERE f.is_labeled AND t.label_split = 'test' AND m.model_name <> 'GroundTruth'
GROUP BY m.model_name, m.model_family;

CREATE UNIQUE INDEX IF NOT EXISTS ux_mv_band     ON mv_band_prevalence (band_name);
CREATE UNIQUE INDEX IF NOT EXISTS ux_mv_category ON mv_category_counts (category_name, term_type) NULLS NOT DISTINCT;
CREATE UNIQUE INDEX IF NOT EXISTS ux_mv_site     ON mv_site_summary (website_id);
CREATE UNIQUE INDEX IF NOT EXISTS ux_mv_quality  ON mv_model_quality (model_name);

-- name: refresh
REFRESH MATERIALIZED VIEW mv_band_prevalence;
REFRESH MATERIALIZED VIEW mv_category_counts;
REFRESH MATERIALIZED VIEW mv_site_summary;
REFRESH MATERIALIZED VIEW mv_model_quality;
