# context/ — project knowledge base

Working docs for developing TrickLens. `../project.md` is the original full plan (source of truth for scope);
these files break it into focused, maintained references.

| File | Read when |
|---|---|
| [architecture.md](architecture.md) | Need the big picture: components, layers, data flow, stack |
| [system_design.md](system_design.md) | Implementing a module: data prep rules, schema, ETL, models, scan algorithm |
| [api_contracts.md](api_contracts.md) | Touching any interface: file schemas, exact strings, model.json, HTTP APIs |
| [deployment.md](deployment.md) | Setting up Neon/Vercel, env vars, smoke tests, demo-day runbook |
| [benchmark.md](benchmark.md) | Recording or citing any number (model metrics, κ, OLAP results, latency) |
| [performance_review.md](performance_review.md) | Performance budgets/optimisation; milestone review checkpoints |
| [phasewise_roadmap.md](phasewise_roadmap.md) | Deciding what to do next; per-phase checklists and exit criteria |
| [open_issues.md](open_issues.md) | Before writing schema, evaluation or scan code — known plan gaps |
| [decisions.md](decisions.md) | Why something is the way it is; add new decisions here |
| [conventions.md](conventions.md) | Code style, seeds, naming, git, testing rules |
| [progress.md](progress.md) | Current status and session log |

Update rule: change the doc in the same commit as the code it describes.
