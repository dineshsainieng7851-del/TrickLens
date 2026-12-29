# Open Issues — gaps found while analysing project.md

> Problems in the plan that will bite during implementation. Resolve each, then record the
> decision in [decisions.md](decisions.md) and mark it ✅ here.

| # | Area | Issue | Proposed fix | Status |
|---|---|---|---|---|
| 1 | Schema | `dim_category UNIQUE (category_name, term_type)` with `term_type = NULL`: in Postgres NULLs are distinct, so category-only rows (and "Not Unfavorable") can be inserted repeatedly and `ON CONFLICT DO NOTHING` never fires → duplicates | Used `UNIQUE NULLS NOT DISTINCT` (tested on PG 16) → D-6 | ✅ |
| 2 | Schema | Category model predicts only 5 classes, but `pred_category_id` points at (category, type) rows. Need one **category-level row** per category (term_type NULL/sentinel) for predictions | 5 category-level rows (term_type NULL) + 23 type rows = 28; ETL maps (category, type code|NULL) → id → D-6 | ✅ |
| 3 | OLAP | Q1 `ROLLUP (category_name, term_type)` and Q3/Q4 "top term types" are meaningless if predictions are category-only (all term_type NULL) | Q1/Q3/Q4 show a `(category only)` row for category-level predictions; type rows appear where the model (or Rules) gives a type → D-17 | ✅ |
| 4 | Severity | `dim_category.severity` (0–3, "our rating") feeds Q9 and the Trick Score but no rating table exists | Define severity per type/category in `docs/labeling_guide.md`; mirror into model.json | Open |
| 5 | Evaluation | **Pool bias**: half the labeled pool is selected by the same keyword list used by the keyword-rule baseline → its recall is inflated; positives without keywords under-sampled | Report metrics on the random-only half too; mention in limitations (benchmark.md §6) | Open |
| 6 | Evaluation | Test set ≈180 sentences → wide confidence intervals | Bootstrap 95% CI on F1; avoid over-claiming between close models | Open |
| 7 | Parity | `/api/scan` re-implements TF-IDF in TS; any mismatch with sklearn (token_pattern drops 1-char tokens, sublinear tf, smooth idf, l2 norm, bigram construction) silently changes scores | Pin all vectorizer params explicitly; commit a 50-sentence Python→TS parity fixture (system_design.md §7) | Open |
| 8 | Threshold | Plan doesn't say how the binary decision threshold is chosen | Choose on validation (max F1 or a target FPR), store in model.json | Open |
| 9 | SVM | LinearSVC has no probabilities → PR-AUC/confidence | Use `decision_function` for PR-AUC; `CalibratedClassifierCV` if a confidence is needed in facts | Open |
| 10 | Facts | `confidence` for keyword rules and GroundTruth undefined | Rules and GroundTruth: confidence NULL (no probability exists); ML/DL models store their probability → D-17 | ✅ |
| 11 | Facts | `popularity_id` stored in fact although it's a website attribute → OK (denormalised for fewer joins) but must stay consistent if Tranco list changes | Single Tranco list for whole project; document list ID/date | Open |
| 12 | Model mismatch | Scanner uses LR (live), Dashboard/Sample Sites use DistilBERT (precomputed) → users may see different verdicts for the same sentence | Label the model on each page; About page explains | Open |
| 13 | Data | ShopTC column names (`url`, `paragraph`) and the "22 types" list are taken from project.md, not yet verified against the actual dataset/paper | Verified: columns correct; Table 2 has 23 named types → D-9 | ✅ |
| 14 | Free tiers | Neon storage (~0.5 GB) and Vercel Hobby limits quoted from memory | Re-check pricing pages; record date in README | Open |
| 15 | Security | Optional `/api/fetch` = SSRF surface | Allow http(s) only, block private/link-local IPs, 5 s timeout, 2 MB cap, no redirects to private IPs | Open |
| 16 | Splitting | Sentence splitter in TS differs from how ShopTC sentences were split upstream → domain shift at scan time | Test scanner on raw T&C pages; tune regex; note in limitations | Open |
| 18 | Demo content | Corpus includes some non-shopping and adult domains (inherited from the paper's GPT-4o shopping filter) | Demo sample skips domains matching a blocklist regex (`ADULT_DOMAIN_RX` in etl_pipeline.py); still check Sample Sites manually in Phase 7 | ✅ |
| 19 | Popularity | 28% of sites are "Not ranked" in Tranco `X8L4N` because ranks drifted since the paper's crawl | Report this caveat with every RQ4 result; optionally also show results excluding "Not ranked" | Open |
| 20 | Labeling | Labeling-guide rules 6 (arbitration) and 7 (who pays) and the severity table are proposals | Confirm in the practice round; log rulings in labeling guide §8 | Open |
| 21 | RQ4 | Prevalence "≥1 unfavorable term" grows with T&C length: popular sites have ~3× more sentences (Top 1K avg 548 vs Not ranked 162), so they look *worse* under a noisy model (Rules: 95% vs 84%) | Report per-site rate (`pct_terms_unfav`) next to prevalence; in Phase 6 also compare at a fixed precision; mention length confound in limitations | Open |
| 17 | Negation | "We do **not** charge restocking fees" → likely false positive for TF-IDF models | Include negation examples in labeled set; add a negation note to labeling guide; analyse in error analysis | Open |
