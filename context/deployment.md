# Deployment — TrickLens (Vercel + Neon, ₹0)

> Free-tier limits change. Re-check Vercel and Neon pricing pages before deploying and record
> the date checked in `README.md`. Values below are from project.md and must be verified.

## 1. Environments

| Env | DB | Web | Data volume | Purpose |
|---|---|---|---|---|
| **local-dev** | Local PostgreSQL 16 (`tricklens`) | `npm run dev` | Full working sample (~500–1,000 sites, 100k–250k terms, all models) | Development, full OLAP, report numbers |
| **prod-demo** | Neon free project `tricklens` | Vercel Hobby | Demo sample (~300 sites, ~50k terms, best model only + labeled set × all models) | Live demo |
| **backup** | local | local | — | Offline demo + 2-min video if network fails |

## 2. Environment variables

| Name | Where | Value |
|---|---|---|
| `DATABASE_URL` | local `.env` (gitignored), Colab secret, Vercel env | Postgres URL. For Neon use the **pooled** connection string (`-pooler` host), `sslmode=require` |
| `DATABASE_URL_ADMIN` | local only | Neon owner role, used by ETL to write |
| `SCAN_MAX_CHARS` | Vercel (optional) | default `50000` |

Web app uses a **read-only role** in `DATABASE_URL`; ETL uses the admin URL. Never commit either.
Provide `.env.example` with placeholder values.

## 3. Neon setup (once)

1. Create free account → project `tricklens` → database `tricklens` (pick region closest to Vercel region, e.g. Singapore / Mumbai if available).
2. Run `sql/01_schema.sql` in the Neon SQL editor (or `psql "$DATABASE_URL_ADMIN" -f sql/01_schema.sql`).
3. Create read-only role:
   ```sql
   CREATE ROLE tricklens_ro WITH LOGIN PASSWORD '<set-in-neon-console>';
   GRANT CONNECT ON DATABASE tricklens TO tricklens_ro;
   GRANT USAGE ON SCHEMA public TO tricklens_ro;
   GRANT SELECT ON ALL TABLES IN SCHEMA public TO tricklens_ro;
   ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO tricklens_ro;
   ```
   (Materialized views need explicit `GRANT SELECT ON mv_… TO tricklens_ro` after creation.)
4. Run ETL: `python -m etl.etl_pipeline --load --demo --env DATABASE_URL_ADMIN` (direct, non-pooler
   string; the ETL also creates and refreshes the materialized views from `sql/04_materialized_views.sql`).
5. After any manual change: `python -m etl.etl_pipeline --refresh --env DATABASE_URL_ADMIN`.
6. Size check: `SELECT pg_size_pretty(pg_database_size('tricklens'));` — keep well under the free storage cap (~0.5 GB per project at time of writing).

## 4. Vercel setup

1. Push repo to GitHub (`web/` contains the Next.js app).
2. Vercel → Import project → **Root Directory = `web`**, framework Next.js.
3. Add env var `DATABASE_URL` (read-only Neon string) for Production + Preview.
4. Ship `model.json` in `web/lib/models/` (imported at module scope) or `web/public/models/`.
5. Deploy → smoke test (below). Every push to `main` redeploys; PRs get preview URLs.
6. API routes that use `@neondatabase/serverless` can run on Node or Edge runtime; `/api/scan` should
   be Node runtime if model.json is large (Edge has tighter bundle limits).

## 5. Smoke tests (run after every deploy)

```powershell
curl https://<app>.vercel.app/api/health
```
```powershell
curl -X POST https://<app>.vercel.app/api/scan -H "Content-Type: application/json" -d '{\"text\":\"All sales are final. Refunds are issued as store credit only. Orders usually ship within 2 business days.\"}'
```
```powershell
curl "https://<app>.vercel.app/api/stats"
```
Expected: health `{ok:true, db:"connected"}`; scan flags first two sentences, not the third; stats non-empty.
Also open the site on a phone (NFR6).

## 6. Demo-day runbook

1. 15 min before: open `/api/health` (wakes Neon from scale-to-zero), load Dashboard once.
2. Have local backup running (`npm run dev` + local Postgres) in another window.
3. Demo video file ready offline.
4. Follow demo script in project.md §29.3.

## 7. Rollback

- Vercel: Deployments → previous deployment → "Promote to Production".
- Neon: use a branch for risky reloads (`main` stays untouched); or re-run ETL (idempotent via ON CONFLICT).

## 8. Data loaded to Neon (demo sample spec)

- 60 random websites per popularity band (≤ 2,000 sentences each, adult domains skipped) → 257 sites,
  ≈ 49.7k sentences (D-16). These have `full_coverage = TRUE`; only they count in prevalence.
- All their terms, best-model predictions only (Rules until Phase 6, then DistilBERT).
- Full TrickLabel set with **all** model predictions (for model-comparison chart / Q7–Q8).
- Materialized views + optionally a small `mv_site_summary` for the Sample Sites page.
