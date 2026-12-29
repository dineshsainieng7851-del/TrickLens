# Benchmarks — TrickLens

> Single place for every number we report. Fill as experiments run; never overwrite old rows —
> add a dated row instead. All numbers on the **frozen TrickLabel test split** unless stated.

## 0. Protocol (applies to every row)

- Data: `data/labeled/tricklabel_v1.csv`, `split` column; test used **once** per final model.
- Seed 42 (DistilBERT: mean ± std over seeds 42/43/44 if time allows).
- Primary metric: **positive-class F1**. Also P, R, FPR, PR-AUC, ROC-AUC; Macro-F1 for categories.
- Threshold for probabilistic models chosen on **validation**, then frozen.
- Report 95% bootstrap CI (1,000 resamples) for F1 — test set is small (~180 rows).
- Latency: ms/sentence, measured on the same machine; state hardware (Colab T4 / CPU / Vercel).
- Comparability caveat: the paper's numbers come from its own labels and test set — **not directly comparable**.

## 1. Reference (base paper, as stated in project.md)

| Model | F1 | FPR | Notes |
|---|---|---|---|
| Fine-tuned GPT-4o (Tsai et al., WWW 2025) | 94.6% | 2.3% | Verify exact figures and table number in the paper before citing |

## 2. Binary detection — results table (RQ1)

| Date | Model | Precision | Recall | F1 (95% CI) | FPR | PR-AUC | ROC-AUC | Size | ms/sentence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| | Keyword rules | | | | | n/a | n/a | — | | see bias caveat §6 |
| | Multinomial NB | | | | | | | | | |
| | Logistic Regression | | | | | | | | | deployed |
| | Linear SVM | | | | | (decision fn) | | | | |
| | DistilBERT | | | | | | | ~66M params | | |
| | (opt) LegalBERT / BERT-base | | | | | | | | | |
| | (opt) Free LLM zero-shot, no taxonomy | | | | | | | | | small subset |
| | (opt) Free LLM zero-shot, with taxonomy | | | | | | | | | small subset |

## 3. Category classification (RQ2)

| Date | Model | Macro-F1 | P&B F1 | Post-Purchase F1 | Term.&Acct F1 | Legal F1 | Not-Unfav F1 |
|---|---|---|---|---|---|---|---|
| | LR (TF-IDF) | | | | | | |
| | DistilBERT | | | | | | |

## 4. Labeling agreement (RQ3)

| Set | n | Agreement % (label) | κ (label) | Agreement % (category) | κ (category) |
|---|---|---|---|---|---|
| Overlap A vs B | 200 | | | | |

Interpretation guide (Landis & Koch): <0.20 slight, 0.21–0.40 fair, 0.41–0.60 moderate,
0.61–0.80 substantial, >0.80 almost perfect. Target ≥ 0.6.

## 5. Cross-validation (train split, 5-fold stratified)

| Model | Best params | CV F1 mean ± std |
|---|---|---|
| NB | alpha= | |
| LR | C= | |
| SVM | C= | |

## 6. Known measurement biases — state these in the report

1. **Pool bias:** ~50% of the pool was selected *by the keyword list*, so the keyword-rule
   baseline's recall is inflated on our test set (positives without keywords are under-represented).
   Mitigation: also report metrics on the **random-only** half of the test set.
2. **Prevalence from predictions:** OLAP prevalence (RQ4) includes model errors — always show next to P/R.
3. Small test set → wide CIs; avoid claiming differences that overlap.

## 7. RQ4 — prevalence by popularity band (from warehouse Q2)

| Band | Websites | With ≥1 unfavorable | % | Model |
|---|---|---|---|---|
| Top 1K | | | | DistilBERT |
| 1K-10K | | | | |
| 10K-50K | | | | |
| 50K-100K | | | | |
| Not ranked | | | | |

Paper's finding to compare: ~42% of shopping sites have ≥1 unfavorable term; more common on less popular sites.

## 8. RQ6 (optional) — India test set

| Model | n | P | R | F1 | FPR | Δ F1 vs TrickLabel test |
|---|---|---|---|---|---|---|

## 9. System performance benchmarks

See targets in [performance_review.md](performance_review.md) §1. Record measurements here:

| Date | What | Env | p50 | p95 | Target | Pass? |
|---|---|---|---|---|---|---|
| | `/api/scan` 200 sentences (warm) | Vercel | | | < 3 s | |
| | `/api/scan` 200 sentences (cold) | Vercel | | | < 3 s | |
| | `/api/stats` (Neon warm) | Vercel | | | < 1 s | |
| | `/api/stats` (Neon cold) | Vercel | | | < 5 s | |
| | model.json size | — | | | < 5 MB | |
| | DistilBERT batch_predict 100k | Colab T4 | total min: | | < 30 min | |
| | ETL full load (local) | laptop | total min: | | — | |
| | Neon DB size | Neon | | | < 0.5 GB | |
