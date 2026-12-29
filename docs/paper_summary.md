# Base Paper Summary (1 page, in our own words)

> **Status: template.** Fill every `TODO` after reading the full paper. Items marked *(verify)* come from our
> project plan and must be checked against the paper before they go in the report.

## Citation

E. Tsai, N. Mangaokar, B. Zheng, H. Zheng, A. Prakash. *Harmful Terms and Where to Find Them: Measuring and
Modeling Unfavorable Financial Terms and Conditions in Shopping Websites at Scale.* Proceedings of the ACM Web
Conference 2025 (WWW '25), Sydney. DOI: 10.1145/3696410.3714573. Venue rank: CORE **A\*** (screenshot:
`report/figures/core_rank_www.png`).

## 1. Problem (2–3 sentences)

TODO: What harm do unfavorable financial terms cause, and why is detecting them at scale hard?

## 2. Data — TermMiner and ShopTC-100K

- Sites crawled from the Tranco top-100K list, filtered to shopping websites *(verify)*.
- ~1.8M terms from ~8,000 shopping websites *(verify exact counts)*.
- How T&C pages were found and split into terms: TODO
- What is public (ShopTC-100K on Hugging Face, MIT) vs. not public (their annotated set): TODO

## 3. Taxonomy

- 4 categories, 22 types *(verify)*: Purchase & Billing, Post-Purchase, Termination & Account Recovery, Legal.
- How the taxonomy was built (topic modeling + manual review?): TODO
- Copy the exact 22 type names + definitions into `docs/labeling_guide.md` (Phase 1).

## 4. Detection model — TermLens

- Models compared: TODO (list)
- Best: fine-tuned GPT-4o *(verify)* — F1 TODO, FPR TODO *(our plan says 94.6% F1, 2.3% FPR — verify table number)*.
- Effect of including the taxonomy in the prompt: TODO
- Delivered as a browser plugin: TODO (how it works)

## 5. Key findings

- Share of shopping sites with ≥1 unfavorable term: TODO *(plan says ~42% — verify)*.
- Relationship with site popularity: TODO *(plan says more common on less popular sites — verify)*.
- Coverage by existing scam-detection tools: TODO

## 6. Strengths (our view)

TODO (3 bullets)

## 7. Limitations (our view → what TrickLens addresses)

TODO (paid closed model → N1; no public labels → N2; no analytical layer → N3; little per-decision
explanation → N4; English/global only → N6; sentence-level context → future work)

## 8. One-line takeaway

TODO
