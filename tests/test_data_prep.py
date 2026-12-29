import pandas as pd
import pytest

from src import data_prep as dp
from src.constants import BAND_NAMES, CATEGORIES
from src.keywords import has_keyword, match_keywords
from src.taxonomy import CATEGORY_SEVERITY, TERM_TYPES, TYPE_BY_CODE

# ---------------- domains ----------------


@pytest.mark.parametrize(
    "url, expected",
    [
        ("https://WWW.Shop.com:443/terms?x=1", "shop.com"),
        ("shop.co.uk", "shop.co.uk"),
        ("http://user@store.example.org/", "store.example.org"),
        ("  www.brand.in  ", "brand.in"),
        ("", ""),
    ],
)
def test_normalise_domain(url, expected):
    assert dp.normalise_domain(url) == expected


def test_tld_of():
    assert dp.tld_of("shop.co.uk") == "uk"
    assert dp.tld_of("localhost") == ""


# ---------------- cleaning ----------------


def test_clean_text_html_whitespace_and_invisible_chars():
    s = "  <b>All&nbsp;sales</b>\u200b are   final.\n"
    assert dp.clean_text(s) == "All sales are final."


def test_clean_text_fixes_mojibake():
    assert dp.clean_text("Itâ€™s non-refundable") == "It's non-refundable"
    assert dp.clean_text("“Final” sale") == '"Final" sale'  # quotes straightened everywhere


def test_clean_text_handles_empty_and_non_str():
    assert dp.clean_text("") == ""
    assert dp.clean_text(None) == ""  # type: ignore[arg-type]


# ---------------- sentence splitting ----------------


def test_split_sentences_basic_and_abbreviations():
    text = "All sales are final. Refunds, e.g. store credit, apply. Fees are 2.5% of the total!"
    assert dp.split_sentences(text) == [
        "All sales are final.",
        "Refunds, e.g. store credit, apply.",
        "Fees are 2.5% of the total!",
    ]


def test_split_sentences_keeps_closing_quote_and_numbered_clauses():
    text = 'We call it the "Service." 3.4 No payment will be made. Acme Inc. may change prices.'
    assert dp.split_sentences(text) == [
        'We call it the "Service."',
        "3.4 No payment will be made.",
        "Acme Inc. may change prices.",
    ]


def test_split_sentences_lowercase_continuation_not_split():
    assert dp.split_sentences("See sec. 4 for details. ok then") == [
        "See sec. 4 for details. ok then"
    ]


# ---------------- english filter ----------------


def test_is_english():
    assert dp.is_english("You agree that all sales are final and no refunds will be given.")
    assert not dp.is_english("Reservamo-nos o direito de modificar o Serviço a qualquer momento.")
    assert not dp.is_english("Мы оставляем за собой право изменить условия.")
    assert not dp.is_english("12345 67890")


# ---------------- split_and_filter ----------------


def _raw(rows):
    df = pd.DataFrame(rows, columns=["domain", "paragraph"])
    df["para_idx"] = range(len(df))
    return df


def test_split_and_filter_length_language_and_site_dedupe():
    raw = _raw(
        [
            ("a.com", "All sales are final and no refunds are given. Short one."),
            ("a.com", "All sales are final and no refunds are given."),  # dup on same site
            ("b.com", "All sales are final and no refunds are given."),  # same text, other site
            ("b.com", "O usuário concorda que não seremos responsáveis por nada aqui."),
        ]
    )
    out, stats = dp.split_and_filter(raw, min_words=5, max_words=120)
    assert sorted(out["domain"]) == ["a.com", "b.com"]  # kept once per site
    assert (out["word_count"] >= 5).all()
    assert stats["paragraphs_in"] == 4
    assert stats["unique_texts_global"] == 1


# ---------------- popularity ----------------


@pytest.mark.parametrize(
    "rank, band",
    [
        (1, "Top 1K"),
        (1000, "Top 1K"),
        (1001, "1K-10K"),
        (10_000, "1K-10K"),
        (10_001, "10K-50K"),
        (50_000, "10K-50K"),
        (50_001, "50K-100K"),
        (100_000, "50K-100K"),
        (100_001, "Not ranked"),
        (None, "Not ranked"),
        (float("nan"), "Not ranked"),
        (pd.NA, "Not ranked"),
    ],
)
def test_assign_popularity_band(rank, band):
    assert dp.assign_popularity_band(rank) == band
    assert band in BAND_NAMES


def test_match_tranco_rank_tries_parent_domains():
    ranks = {"brand.co.uk": 500, "shop.com": 20_000}
    assert dp.match_tranco_rank("shop.brand.co.uk", ranks) == 500
    assert dp.match_tranco_rank("shop.com", ranks) == 20_000
    assert dp.match_tranco_rank("unknown.com", ranks) is None


def test_add_tranco():
    df = pd.DataFrame({"domain": ["shop.com", "x.org"], "text": ["a", "b"]})
    tr = pd.DataFrame({"rank": [42], "domain": ["shop.com"]})
    out = dp.add_tranco(df, tr).set_index("domain")
    assert out.loc["shop.com", "popularity_band"] == "Top 1K"
    assert pd.isna(out.loc["x.org", "tranco_rank"])
    assert out.loc["x.org", "popularity_band"] == "Not ranked"


# ---------------- keywords ----------------


@pytest.mark.parametrize(
    "text, label",
    [
        ("This item is non refundable.", "non-refundable"),
        ("Your plan will auto-renew each month.", "auto-renew"),
        ("Subscriptions automatically renew unless cancelled.", "auto-renew"),
        ("A 15% restocking fee applies.", "restocking"),
        ("You waive any right to a class action.", "class action"),
        ("Disputes go to binding arbitration.", "arbitration"),
        ("Refunds are issued as store credit only.", "store credit"),
    ],
)
def test_keywords_match(text, label):
    assert label in match_keywords(text)


def test_keywords_word_boundaries():
    assert not has_keyword("Our coffee is great.")  # "fee" inside "coffee"
    assert not has_keyword("Orders usually ship within 2 business days.")


def test_keyword_filter_columns():
    df = pd.DataFrame({"text": ["All sales are final.", "We ship fast."]})
    out = dp.keyword_filter(df)
    assert out["kw_candidate"].tolist() == [True, False]
    assert out["kw_matches"].iloc[1] == ""


# ---------------- ids + pool ----------------


def _corpus(n_sites=40, per_site=30):
    rows = []
    for s in range(n_sites):
        for i in range(per_site):
            kw = i % 3 == 0
            text = f"Site {s} sentence {i} " + ("all sales are final." if kw else "ships quickly.")
            rows.append(
                {
                    "domain": f"site{s}.com",
                    "text": text,
                    "para_idx": i,
                    "sent_idx": 0,
                    "word_count": len(text.split()),
                    "text_hash": dp.text_hash(text),
                    "tranco_rank": None,
                    "popularity_band": "Not ranked",
                    "kw_candidate": kw,
                    "kw_matches": "final sale" if kw else "",
                }
            )
    return dp.assign_term_ids(pd.DataFrame(rows))


def test_assign_term_ids_stable_and_unique():
    a = _corpus()
    b = dp.assign_term_ids(a.drop(columns="term_id").sample(frac=1.0, random_state=1))
    assert a["term_id"].is_unique
    assert a["term_id"].iloc[0] == "T_0000001"
    assert a[["term_id", "text"]].equals(b[["term_id", "text"]])


def test_build_label_pool_composition():
    corpus = _corpus()
    pool = dp.build_label_pool(corpus, n_kw=60, n_rand=60, n_overlap=20, max_per_site=3)
    assert len(pool) == 120
    assert (pool["pool_source"] == "keyword").sum() == 60
    assert pool.loc[pool["pool_source"] == "keyword", "kw_candidate"].all()
    assert pool["overlap"].sum() == 20
    assert pool.groupby(["pool_source", "domain"]).size().max() <= 3
    assert pool["term_id"].is_unique
    again = dp.build_label_pool(corpus, n_kw=60, n_rand=60, n_overlap=20, max_per_site=3)
    assert pool["term_id"].tolist() == again["term_id"].tolist()  # deterministic


def test_build_label_pool_raises_when_cap_too_strict():
    with pytest.raises(ValueError):
        dp.build_label_pool(_corpus(n_sites=2), n_kw=50, n_rand=10, max_per_site=1)


# ---------------- taxonomy ----------------


def test_taxonomy_consistent():
    assert len(TERM_TYPES) == 23  # Table 2 prints 23 named rows (paper text says 22)
    assert len({t.code for t in TERM_TYPES}) == len(TERM_TYPES)
    assert len({t.name for t in TERM_TYPES}) == len(TERM_TYPES)
    assert {t.category for t in TERM_TYPES} | {"Not Unfavorable"} == set(CATEGORIES)
    assert all(1 <= t.severity <= 3 for t in TERM_TYPES)
    assert CATEGORY_SEVERITY["Not Unfavorable"] == 0
    assert TYPE_BY_CODE["PP10"].name == "Restocking Fee"
