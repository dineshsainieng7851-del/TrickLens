# Base Paper Summary (1 page, in our own words)

> **Status: facts verified, prose TODO.** Numbers below were checked against arXiv 2502.01798 (29 Dec 2026).
> The `TODO` parts must be written in our own words after reading the paper.

## Citation

E. Tsai, N. Mangaokar, B. Zheng, H. Zheng, A. Prakash. *Harmful Terms and Where to Find Them: Measuring and
Modeling Unfavorable Financial Terms and Conditions in Shopping Websites at Scale.* Proceedings of the ACM Web
Conference 2025 (WWW '25), Sydney. DOI: 10.1145/3696410.3714573. Venue rank: CORE **A\*** (screenshot:
`report/figures/core_rank_www.png`).

## 1. Problem (2–3 sentences)

TODO: What harm do unfavorable financial terms cause, and why is detecting them at scale hard?

## 2. Data — TermMiner and ShopTC-100K

- Tranco top 100,000 → 61,466 classified as shopping by GPT-4o (URL + screenshot) → 38,674 English (langdetect)
  → 8,251 with T&C pages found (Table 1).
- 1,825,231 terms from 8,251 websites (Table 1, §3.2).
- How T&C pages were found and split into terms: TODO
- What is public (ShopTC-100K on Hugging Face, MIT) vs. not public (their annotated set): TODO

## 3. Taxonomy

- 4 categories: Purchase and Billing, Post-Purchase, Termination and Account Recovery, Legal (Table 2).
- Text says 22 types; Table 2 prints 23 named rows (23rd = "Other Legal Unfavorable Financial Term").
- How the taxonomy was built (topic modeling + manual review?): TODO
- Exact names copied into `docs/labeling_guide.md` and `src/taxonomy.py` (done).

## 4. Detection model — TermLens

- Models compared: TODO (list)
- Best: fine-tuned GPT-4o with taxonomy prompt — F1 94.6%, FPR 2.3%, TPR 92.1%, AUC 91.8% (Table 4).
- Annotated data: 489 terms (3 annotators, disagreements resolved; no agreement score reported), 244 fine-tune / 245 validation (Table 3).
- Effect of including the taxonomy in the prompt: TODO
- Delivered as a browser plugin: TODO (how it works)

## 5. Key findings

- 42.06% (3,471 / 8,251) of English shopping sites have ≥1 non-legal unfavorable term (§5.2).
- More common on less popular sites; post-purchase terms dominate at all ranks, concentrated in lower-ranked sites (§5.2, Fig. 4c).
- Coverage by existing scam-detection tools: TODO

## 6. Strengths (our view)

TODO (3 bullets)

## 7. Limitations (our view → what TrickLens addresses)

TODO (paid closed model → N1; no public labels → N2; no analytical layer → N3; little per-decision
explanation → N4; English/global only → N6; sentence-level context → future work)

## 8. One-line takeaway

TODO
