-- =====================================================================================
-- TrickLens OLAP queries (project.md §16). Each block names its OLAP operation.
--
-- All queries read v_fact_best = facts of app_config.best_model ('Rules' in Phase 3,
-- 'DistilBERT' from Phase 6), so they never need editing when the best model changes.
-- Prevalence queries count only websites with full_coverage (decision D-16).
-- Run all and save results: python -m etl.olap   (writes docs/olap_results.md)
-- =====================================================================================

-- name: q1_rollup
-- Q1 ROLL-UP: predicted unfavorable terms by category -> type -> grand total.
-- ROLLUP adds a subtotal row per category (term_type NULL) and a grand total (both NULL).
SELECT COALESCE(c.category_name, '(all categories)') AS category,
       CASE
           WHEN GROUPING(c.category_name) = 1 THEN '(total)'
           WHEN GROUPING(COALESCE(c.term_type, '(category only)')) = 1 THEN '(subtotal)'
           ELSE COALESCE(c.term_type, '(category only)')
       END AS term_type,
       COUNT(*) AS n
FROM v_fact_best f
JOIN dim_category c ON c.category_id = f.pred_category_id
WHERE f.pred_label = 1
GROUP BY ROLLUP (c.category_name, COALESCE(c.term_type, '(category only)'))
ORDER BY GROUPING(c.category_name), c.category_name,
         GROUPING(COALESCE(c.term_type, '(category only)')), n DESC;

-- name: q2_band_prevalence
-- Q2 RQ4: % of websites with >= 1 predicted unfavorable term, by popularity band.
WITH site_flags AS (
    SELECT f.website_id, f.popularity_id, MAX(f.pred_label) AS has_unfav,
           SUM(f.pred_label) AS unfav_terms, COUNT(*) AS terms
    FROM v_fact_best f
    JOIN dim_website w ON w.website_id = f.website_id
    WHERE w.full_coverage
    GROUP BY f.website_id, f.popularity_id
)
SELECT p.band_name,
       COUNT(*) AS websites,
       SUM(s.has_unfav) AS websites_with_unfav,
       ROUND(100.0 * SUM(s.has_unfav) / COUNT(*), 1) AS pct_sites_with_unfav,
       ROUND(AVG(s.unfav_terms), 1) AS avg_unfav_terms_per_site,
       ROUND(100.0 * SUM(s.unfav_terms) / SUM(s.terms), 2) AS pct_terms_unfav
FROM site_flags s
JOIN dim_popularity p ON p.popularity_id = s.popularity_id
GROUP BY p.band_name, p.sort_order
ORDER BY p.sort_order;

-- name: q3_slice_legal
-- Q3 SLICE: fix one dimension value (category = Legal) -> its term types.
SELECT COALESCE(c.term_type, '(category only)') AS term_type, c.type_code, COUNT(*) AS n
FROM v_fact_best f
JOIN dim_category c ON c.category_id = f.pred_category_id
WHERE f.pred_label = 1 AND c.category_name = 'Legal'
GROUP BY c.term_type, c.type_code
ORDER BY n DESC;

-- name: q4_dice_postpurchase_lowpop
-- Q4 DICE: fix values on two dimensions (category = Post-Purchase AND band in the two
-- least-popular bands) -> term types, split by band.
SELECT p.band_name, COALESCE(c.term_type, '(category only)') AS term_type, COUNT(*) AS n
FROM v_fact_best f
JOIN dim_category c   ON c.category_id = f.pred_category_id
JOIN dim_popularity p ON p.popularity_id = f.popularity_id
WHERE f.pred_label = 1
  AND c.category_name = 'Post-Purchase'
  AND p.band_name IN ('50K-100K', 'Not ranked')
GROUP BY p.band_name, p.sort_order, c.term_type
ORDER BY p.sort_order, n DESC;

-- name: q5a_drill_band
-- Q5 DRILL-DOWN, level 1: popularity band.
SELECT p.band_name, COUNT(DISTINCT f.website_id) AS websites,
       SUM(f.pred_label) AS unfav_terms, COUNT(*) AS total_terms,
       ROUND(100.0 * SUM(f.pred_label) / COUNT(*), 2) AS unfav_pct
FROM v_fact_best f
JOIN dim_popularity p ON p.popularity_id = f.popularity_id
GROUP BY p.band_name, p.sort_order
ORDER BY p.sort_order;

-- name: q5b_drill_band_tld
-- Q5 DRILL-DOWN, level 2: band -> TLD (TLDs with >= 5 sites in the band).
SELECT p.band_name, w.tld, COUNT(DISTINCT f.website_id) AS websites,
       SUM(f.pred_label) AS unfav_terms, COUNT(*) AS total_terms,
       ROUND(100.0 * SUM(f.pred_label) / COUNT(*), 2) AS unfav_pct
FROM v_fact_best f
JOIN dim_website w    ON w.website_id = f.website_id
JOIN dim_popularity p ON p.popularity_id = f.popularity_id
GROUP BY p.band_name, p.sort_order, w.tld
HAVING COUNT(DISTINCT f.website_id) >= 5
ORDER BY p.sort_order, unfav_pct DESC;

-- name: q5c_drill_band_tld_site
-- Q5 DRILL-DOWN, level 3: band -> TLD -> website (top 5 sites per band by unfav %,
-- sites with >= 20 sentences so a tiny page can't top the list).
WITH per_site AS (
    SELECT p.band_name, p.sort_order, w.tld, w.domain,
           SUM(f.pred_label) AS unfav_terms, COUNT(*) AS total_terms,
           ROUND(100.0 * SUM(f.pred_label) / COUNT(*), 2) AS unfav_pct
    FROM v_fact_best f
    JOIN dim_website w    ON w.website_id = f.website_id
    JOIN dim_popularity p ON p.popularity_id = f.popularity_id
    WHERE w.full_coverage
    GROUP BY p.band_name, p.sort_order, w.tld, w.domain
    HAVING COUNT(*) >= 20
), ranked AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY band_name ORDER BY unfav_pct DESC, domain) AS rk
    FROM per_site
)
SELECT band_name, tld, domain, unfav_terms, total_terms, unfav_pct
FROM ranked
WHERE rk <= 5
ORDER BY sort_order, rk;
