"""Data preparation for TrickLens (project.md §12 Phase 1, §23.1).

Pipeline (see ``prepare_corpus``):
    load_shoptc -> clean_text -> split_and_filter (sentence split, length + English filter,
    per-site dedupe) -> add_tranco (rank + popularity band) -> keyword_filter -> assign_term_ids

Findings from inspecting ShopTC-100K split 1 that shaped this module (see docs/eda_findings.md):
- rows are paragraphs (median 37 words, max ~16k), not sentences -> we sentence-split;
- ~68% of rows are exact duplicates (boilerplate repeated across a site's pages);
- some text is mojibake (UTF-8 read as cp1252) -> repaired with ftfy;
- some paragraphs are not English -> dropped with a light stopword heuristic.
"""

from __future__ import annotations

import hashlib
import html
import re
import unicodedata
from collections.abc import Iterable
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import SEED
from src.constants import (
    MAX_WORDS,
    MIN_WORDS,
    NOT_RANKED,
    POOL_N_KEYWORD,
    POOL_N_RANDOM,
    POPULARITY_BANDS,
    SOURCE_SHOPTC,
)
from src.keywords import match_keywords

# --------------------------------------------------------------------------------------
# Loading
# --------------------------------------------------------------------------------------


def load_shoptc(path: str | Path, n_sites: int | None = None, seed: int = SEED) -> pd.DataFrame:
    """Load one ShopTC-100K split CSV (columns ``url``, ``paragraph``).

    Returns columns: ``domain`` (normalised), ``paragraph``, ``para_idx`` (row number in the
    file, kept for traceability). If ``n_sites`` is given, a random sample of that many
    websites is kept (all their rows).
    """
    df = pd.read_csv(path, usecols=["url", "paragraph"], dtype=str, keep_default_na=False)
    df["para_idx"] = np.arange(len(df), dtype=np.int64)
    df["domain"] = df["url"].map(normalise_domain)
    df = df[df["domain"] != ""]
    if n_sites is not None:
        sites = pd.Series(df["domain"].unique())
        keep = set(sites.sample(min(n_sites, len(sites)), random_state=seed))
        df = df[df["domain"].isin(keep)]
    return df[["domain", "paragraph", "para_idx"]].reset_index(drop=True)


_SCHEME_RX = re.compile(r"^[a-z][a-z0-9+.-]*://")


def normalise_domain(url: str) -> str:
    """``https://WWW.Shop.com:443/terms`` -> ``shop.com`` (lowercase, no scheme/port/path/www)."""
    s = (url or "").strip().lower()
    s = _SCHEME_RX.sub("", s)
    s = s.split("/", 1)[0].split("?", 1)[0].split("#", 1)[0]
    s = s.rsplit("@", 1)[-1].split(":", 1)[0].strip(".")
    if s.startswith("www."):
        s = s[4:]
    return s


def tld_of(domain: str) -> str:
    """Last label of the domain (``shop.co.uk`` -> ``uk``)."""
    return domain.rsplit(".", 1)[-1] if "." in domain else ""


# --------------------------------------------------------------------------------------
# Cleaning
# --------------------------------------------------------------------------------------

_MOJIBAKE_HINT = re.compile("[\u00c2\u00c3\u00e2\u00d0\u00d1\u0080-\u009f]")
_TAG_RX = re.compile(r"</?[a-zA-Z][^<>]{0,200}>")
_INVISIBLE_RX = re.compile("[\u200b-\u200f\u2028\u2029\u202a-\u202e\u2060\ufeff\u00ad]")
_CONTROL_RX = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")
_WS_RX = re.compile(r"\s+")
# Straight quotes everywhere (ftfy also does this on the strings it repairs; we do it for all
# strings so cleaning is consistent).
_QUOTES = str.maketrans({"‘": "'", "’": "'", "‚": "'", "“": '"', "”": '"', "„": '"'})


def clean_text(s: str) -> str:
    """Normalise one text: fix mojibake, unescape HTML, strip tags, NFKC, collapse whitespace."""
    if not isinstance(s, str) or not s:
        return ""
    if _MOJIBAKE_HINT.search(s):
        import ftfy  # imported lazily: only needed for the few broken strings

        s = ftfy.fix_text(s)
    if "&" in s:
        s = html.unescape(s)
    if "<" in s:
        s = _TAG_RX.sub(" ", s)
    s = unicodedata.normalize("NFKC", s).translate(_QUOTES)
    s = _INVISIBLE_RX.sub("", s)
    s = _CONTROL_RX.sub(" ", s)
    return _WS_RX.sub(" ", s).strip()


# --------------------------------------------------------------------------------------
# Sentence splitting + filtering
# --------------------------------------------------------------------------------------

# Abbreviations that end with "." but do not end a sentence.
_ABBREV = (
    "e.g",
    "i.e",
    "etc",
    "vs",
    "inc",
    "ltd",
    "llc",
    "co",
    "corp",
    "no",
    "nos",
    "mr",
    "mrs",
    "ms",
    "dr",
    "st",
    "jr",
    "sr",
    "u.s",
    "u.k",
    "approx",
    "dept",
    "est",
    "fig",
    "art",
    "sec",
    "para",
    "jan",
    "feb",
    "mar",
    "apr",
    "jun",
    "jul",
    "aug",
    "sep",
    "sept",
    "oct",
    "nov",
    "dec",
)
_ABBREV_RX = re.compile(r"\b(" + "|".join(re.escape(a) for a in _ABBREV) + r")\.", re.IGNORECASE)
_PLACEHOLDER = "\u0000"
# Boundary: . ! ? (optionally followed by closing quote/bracket) + space + an uppercase letter,
# digit-led clause ("2.1 ..."), opening quote or bracket.
_SENT_SPLIT_RX = re.compile(r"(?:(?<=[.!?])|(?<=[.!?][\"'”’)\]]))\s+(?=[A-Z0-9\"“‘(\[])")


def split_sentences(text: str) -> list[str]:
    """Split a paragraph into sentences with a simple, deterministic regex.

    Kept deliberately simple so the web app (TypeScript) can mirror it exactly.
    Decimal numbers ("2.5%") and listed abbreviations ("e.g.", "Inc.") are not split.
    """
    if not text:
        return []
    protected = _ABBREV_RX.sub(lambda m: m.group(1) + _PLACEHOLDER, text)
    parts = _SENT_SPLIT_RX.split(protected)
    return [p.replace(_PLACEHOLDER, ".").strip() for p in parts if p.strip()]


_EN_STOPWORDS = frozenset(
    "the a an and or of to in for on by with at from as is are be been was were this that these "
    "those you your we our us it its not no any all may will shall can if any such which who "
    "have has had do does than then there their they them".split()
)
_WORD_RX = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")


def is_english(text: str, min_stopword_ratio: float = 0.12, min_ascii_ratio: float = 0.9) -> bool:
    """Cheap English check: mostly ASCII letters and enough common English function words."""
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return False
    ascii_ratio = sum(c.isascii() for c in letters) / len(letters)
    if ascii_ratio < min_ascii_ratio:
        return False
    words = [w.lower() for w in _WORD_RX.findall(text)]
    if not words:
        return False
    return sum(w in _EN_STOPWORDS for w in words) / len(words) >= min_stopword_ratio


def word_count(text: str) -> int:
    """Whitespace word count (the unit used for MIN_WORDS / MAX_WORDS)."""
    return len(text.split())


def text_hash(text: str) -> str:
    """Stable 16-hex-char hash of the lowercase text (for dedupe / leakage checks)."""
    return hashlib.blake2b(text.lower().encode("utf-8"), digest_size=8).hexdigest()


def split_and_filter(
    df: pd.DataFrame, min_words: int = MIN_WORDS, max_words: int = MAX_WORDS
) -> tuple[pd.DataFrame, dict]:
    """Paragraphs -> clean English sentences, deduplicated within each website.

    Input: ``domain``, ``paragraph``, ``para_idx``. Output: ``domain``, ``text``, ``para_idx``,
    ``sent_idx``, ``word_count``, ``text_hash``. Also returns a dict of row counts per step
    (for the EDA report and the ETL audit).

    Dedupe is per site, not global: the same template sentence on two websites is two
    observations for prevalence ("% of sites with >= 1 unfavorable term"). Global dedupe is
    applied when building the labeling pool instead (see context/decisions.md D-10).
    """
    stats: dict[str, int] = {"paragraphs_in": len(df), "sites_in": df["domain"].nunique()}

    d = df.drop_duplicates(["domain", "paragraph"])
    stats["paragraphs_after_site_dedupe"] = len(d)

    d = d.assign(paragraph=d["paragraph"].map(clean_text))
    d = d[d["paragraph"] != ""]

    d = d.assign(text=d["paragraph"].map(split_sentences)).explode("text", ignore_index=True)
    d = d.dropna(subset=["text"])
    d["sent_idx"] = d.groupby("para_idx").cumcount()
    stats["sentences_split"] = len(d)

    d["word_count"] = d["text"].map(word_count).astype("int32")
    d = d[(d["word_count"] >= min_words) & (d["word_count"] <= max_words)]
    stats["sentences_after_length_filter"] = len(d)

    d = d[d["text"].map(is_english)]
    stats["sentences_after_english_filter"] = len(d)

    d["text_hash"] = d["text"].map(text_hash)
    d = d.drop_duplicates(["domain", "text_hash"])
    stats["sentences_after_site_dedupe"] = len(d)
    stats["sites_out"] = d["domain"].nunique()
    stats["unique_texts_global"] = d["text_hash"].nunique()

    cols = ["domain", "text", "para_idx", "sent_idx", "word_count", "text_hash"]
    return d[cols].reset_index(drop=True), stats


# --------------------------------------------------------------------------------------
# Popularity (Tranco)
# --------------------------------------------------------------------------------------


def load_tranco(path: str | Path) -> pd.DataFrame:
    """Load a Tranco CSV (``rank,domain`` with no header) -> columns ``rank``, ``domain``."""
    t = pd.read_csv(path, header=None, names=["rank", "domain"], dtype={"rank": "int64"})
    t["domain"] = t["domain"].str.strip().str.lower()
    return t.drop_duplicates("domain")


def assign_popularity_band(rank: float | int | None) -> str:
    """Map a Tranco rank to its band name; missing or > 100K -> "Not ranked"."""
    if rank is None or (isinstance(rank, float) and np.isnan(rank)) or pd.isna(rank):
        return NOT_RANKED
    r = int(rank)
    for band in POPULARITY_BANDS:
        if band.rank_min is not None and band.rank_min <= r <= band.rank_max:
            return band.name
    return NOT_RANKED


def match_tranco_rank(domain: str, rank_by_domain: dict[str, int]) -> int | None:
    """Rank of ``domain``, trying parent domains too (``shop.brand.co.uk`` -> ``brand.co.uk``)."""
    labels = domain.split(".")
    for i in range(len(labels) - 1):
        candidate = ".".join(labels[i:])
        if candidate in rank_by_domain:
            return rank_by_domain[candidate]
    return None


def add_tranco(df: pd.DataFrame, tranco: pd.DataFrame) -> pd.DataFrame:
    """Add ``tld``, ``tranco_rank`` (nullable Int64) and ``popularity_band`` per website."""
    rank_by_domain = dict(zip(tranco["domain"], tranco["rank"], strict=True))
    sites = pd.DataFrame({"domain": df["domain"].unique()})
    sites["tld"] = sites["domain"].map(tld_of)
    sites["tranco_rank"] = pd.array(
        [match_tranco_rank(d, rank_by_domain) for d in sites["domain"]], dtype="Int64"
    )
    sites["popularity_band"] = sites["tranco_rank"].map(assign_popularity_band)
    return df.merge(sites, on="domain", how="left")


# --------------------------------------------------------------------------------------
# Keyword pre-filter
# --------------------------------------------------------------------------------------


def keyword_filter(df: pd.DataFrame, text_col: str = "text") -> pd.DataFrame:
    """Add ``kw_candidate`` (bool) and ``kw_matches`` ("|"-joined matched keyword labels)."""
    matches = df[text_col].map(match_keywords)
    return df.assign(
        kw_candidate=matches.map(bool),
        kw_matches=matches.map(lambda m: "|".join(m)),
    )


# --------------------------------------------------------------------------------------
# IDs, full pipeline, labeling pool
# --------------------------------------------------------------------------------------


def assign_term_ids(df: pd.DataFrame, prefix: str = "T_", width: int = 7) -> pd.DataFrame:
    """Stable ``term_id`` = order by (domain, para_idx, sent_idx); same input -> same ids."""
    d = df.sort_values(["domain", "para_idx", "sent_idx"], kind="mergesort").reset_index(drop=True)
    d.insert(0, "term_id", [f"{prefix}{i:0{width}d}" for i in range(1, len(d) + 1)])
    return d


def prepare_corpus(
    shoptc_path: str | Path,
    tranco_path: str | Path,
    n_sites: int | None = None,
    seed: int = SEED,
) -> tuple[pd.DataFrame, dict]:
    """Run the whole Phase 1 pipeline. Returns (clean sample, step statistics)."""
    raw = load_shoptc(shoptc_path, n_sites=n_sites, seed=seed)
    sents, stats = split_and_filter(raw)
    sents = add_tranco(sents, load_tranco(tranco_path))
    sents = keyword_filter(sents)
    sents["source"] = SOURCE_SHOPTC
    out = assign_term_ids(sents)
    stats["kw_candidates"] = int(out["kw_candidate"].sum())
    cols = [
        "term_id",
        "text",
        "domain",
        "tld",
        "tranco_rank",
        "popularity_band",
        "source",
        "kw_candidate",
        "kw_matches",
        "word_count",
        "text_hash",
        "para_idx",
        "sent_idx",
    ]
    return out[cols], stats


def _capped_sample(
    df: pd.DataFrame, n: int, max_per_site: int, rng: np.random.Generator
) -> pd.DataFrame:
    """Random sample of ``n`` rows with at most ``max_per_site`` rows from any one website."""
    shuffled = df.sample(frac=1.0, random_state=int(rng.integers(2**31)))
    capped = shuffled[shuffled.groupby("domain").cumcount() < max_per_site]
    if len(capped) < n:
        raise ValueError(f"only {len(capped)} rows available under the per-site cap, need {n}")
    return capped.head(n)


def build_label_pool(
    df: pd.DataFrame,
    n_kw: int = POOL_N_KEYWORD,
    n_rand: int = POOL_N_RANDOM,
    n_overlap: int = 200,
    max_per_site: int = 5,
    seed: int = SEED,
) -> pd.DataFrame:
    """Build the labeling pool: ``n_kw`` keyword candidates + ``n_rand`` random sentences.

    - Texts are deduplicated globally first, so no sentence is labeled twice and the same
      text cannot land in both train and test later.
    - The random half is drawn from ALL remaining sentences (candidates included), so it is
      an unbiased sample of the corpus: used to measure keyword-filter misses and to report
      metrics free of pool bias (context/open_issues.md #5).
    - At most ``max_per_site`` sentences per website in each half, so big sites don't dominate.
    - ``overlap`` marks ``n_overlap`` rows (half from each source) for double annotation (kappa).
    Rows are shuffled so annotators cannot tell which half a row came from.
    """
    rng = np.random.default_rng(seed)
    uniq = df.drop_duplicates("text_hash")
    kw = _capped_sample(uniq[uniq["kw_candidate"]], n_kw, max_per_site, rng)
    rest = uniq[~uniq["term_id"].isin(kw["term_id"])]
    rnd = _capped_sample(rest, n_rand, max_per_site, rng)

    pool = pd.concat(
        [kw.assign(pool_source="keyword"), rnd.assign(pool_source="random")], ignore_index=True
    )
    pool["overlap"] = False
    for source in ("keyword", "random"):
        idx = pool.index[pool["pool_source"] == source]
        k = n_overlap // 2 if source == "keyword" else n_overlap - n_overlap // 2
        pool.loc[rng.choice(idx, size=k, replace=False), "overlap"] = True

    pool = pool.sample(frac=1.0, random_state=seed).reset_index(drop=True)
    cols = [
        "term_id",
        "text",
        "domain",
        "tranco_rank",
        "popularity_band",
        "kw_candidate",
        "kw_matches",
        "word_count",
        "pool_source",
        "overlap",
    ]
    return pool[cols]


def describe_corpus(df: pd.DataFrame) -> dict:
    """Small summary used by the EDA notebook and docs."""
    by_band = df.drop_duplicates("domain")["popularity_band"].value_counts()
    return {
        "sentences": len(df),
        "websites": df["domain"].nunique(),
        "kw_candidate_rate": round(float(df["kw_candidate"].mean()), 4),
        "median_words": float(df["word_count"].median()),
        "sites_per_band": {k: int(v) for k, v in by_band.items()},
    }


def iter_keyword_hits(df: pd.DataFrame) -> Iterable[tuple[str, int]]:
    """(keyword label, number of sentences matched) sorted by frequency."""
    counts = df["kw_matches"].str.split("|").explode()
    counts = counts[counts != ""].value_counts()
    return list(counts.items())
