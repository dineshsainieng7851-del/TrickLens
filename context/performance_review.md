# Performance Review — TrickLens

> Two parts: (A) **system performance** budgets, bottlenecks and optimisation checklist;
> (B) **milestone reviews** — a checkpoint at each college evaluation to judge whether the
> project is on track. Measured numbers go in [benchmark.md](benchmark.md).

---

## Part A — System performance

### A1. Budgets / targets

| Item | Target | Source |
|---|---|---|
| `/api/scan` ≈200 sentences | < 3 s end-to-end (aim < 300 ms server time warm) | NFR3 |
| `/api/stats`, `/api/sites` | < 1 s warm; < 5 s cold Neon | our target |
| model.json | < 5 MB raw, < 1.5 MB gzipped | our target (bundle + cold start) |
| Vercel function bundle | well under Hobby limits | Vercel |
| Neon DB | < 0.5 GB (verify current free cap) | NFR4 |
| Page LCP on mobile 4G | < 2.5 s | NFR6 |
| DistilBERT large-scale inference 100k sentences | < 30 min on Colab T4 (fp16, batch 64) | our target |
| ETL full local load | runs in one sitting; batches of 5,000 | §15 |

### A2. Expected bottlenecks and fixes

| Area | Risk | Fix |
|---|---|---|
| model.json size | 30k vocab of bigrams as JSON object ≈ 1–2 MB; plus 5×30k category weights | Prune features with \|coef\| < ε; round floats to 6 sig. digits; store as arrays (vocab list + Float32 arrays) not objects |
| Cold start | Parsing model per request | Import/parse once at module scope |
| Per-request scoring | Dense 30k vectors × 200 sentences | Use sparse maps: only iterate tokens present; dot product over non-zeros |
| Sentence splitting | Catastrophic regex backtracking on huge input | Cap input (50k chars), simple linear regexes, cap 1,000 sentences |
| Neon cold start | First query after idle slow | Hit `/api/health` before demo; client skeletons; static fallback JSON |
| OLAP on fact table | Full scans for every chart | Read **materialized views** only from the app; composite index `(model_id, pred_label)` locally |
| ETL insert speed | Row-by-row inserts | `execute_values` / `COPY`, batches of 5,000, load dims first and cache key maps |
| DistilBERT training | Colab disconnects | Checkpoint to Drive each epoch; max_len 128; fp16 |
| Topic modeling | BERTopic + embeddings memory on 100k | Run on predicted-unfavorable subset only; MiniLM; fall back to TF-IDF + NMF |
| Dashboard charts | Re-fetch on every navigation | Next.js caching / `revalidate` (MVs change only after ETL) |

### A3. Pre-deploy performance checklist

- [ ] TS ↔ Python parity test passes (|Δp| < 1e-6 on fixture)
- [ ] model.json size recorded in benchmark.md
- [ ] `/api/scan` timed with a real 200-sentence T&C (warm + cold)
- [ ] All app queries hit MVs (`EXPLAIN` shows no fact scans)
- [ ] Lighthouse mobile run on Landing + Results
- [ ] Neon size checked
- [ ] Input-size guard + rate of errors checked in Vercel logs

### A4. Model-quality review checklist (each results update)

- [ ] Threshold chosen on validation, not test
- [ ] Test split untouched since freeze
- [ ] F1 reported with CI; random-only subset metrics reported (pool-bias caveat)
- [ ] Confusion matrix + PR curve saved to `report/figures/`
- [ ] 20-error analysis updated (negation, long sentences, legal wording, ambiguity)
- [ ] FPR reported (false alarms annoy users)

---

## Part B — Milestone reviews

Use this template at each checkpoint. Copy the block, fill it, keep history.

```
### Review: <milestone> — <date>
Status: 🟢 on track / 🟡 at risk / 🔴 behind
Done since last review:
Not done / slipped:
Key numbers (F1, κ, rows loaded, latency):
Risks (new / changed):
Decisions needed:
Next 7 days:
```

### Checkpoints and pass criteria

| Checkpoint | Date | Must show (pass criteria) |
|---|---|---|
| Phase 0 exit | 31 Dec 2026 | Repo + accounts; everyone runs starter notebook and connects to Neon; paper summary; CORE rank screenshot |
| Phase 1 exit | 7 Jan 2027 | `clean_sample.parquet`, EDA plots, `label_pool.csv` (~1,200 rows with domain + band), labeling guide with the 22 types |
| Phase 2 exit | 14 Jan 2027 | `tricklabel_v1.csv` frozen, κ reported |
| Phase 3 exit | 18 Jan 2027 | Schema on local + Neon, row counts match, Q1–Q5 sensible |
| **Mid-term (50%)** | 21–28 Jan 2027 | 15-paper lit review, methodology, schema, ETL, baseline table complete |
| Phase 5 exit | 10 Feb 2027 | DistilBERT + category results table v2, error analysis |
| Phase 6 exit | 20 Feb 2027 | Predictions in warehouse, Q1–Q10, topics, LR/LIME explanations, RQ1–RQ5 answered |
| **Interim (80%)** | 24–26 Feb 2027 | All experiments + app v1 working locally |
| Phase 7 exit | 5 Mar 2027 | Live Vercel URL works on phone + laptop; demo video |
| **Final submission** | 15 Mar 2027 | Notebook + SQL + code + README (+ optional PDF) |
| **Final evaluation** | 15–22 Mar 2027 | Demo + viva |

### Review log

_(append reviews below, newest first)_
