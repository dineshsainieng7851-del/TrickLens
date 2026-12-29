from src import constants as C


def test_categories_exact_strings():
    assert C.CATEGORIES == (
        "Purchase & Billing",
        "Post-Purchase",
        "Termination & Account Recovery",
        "Legal",
        "Not Unfavorable",
    )
    assert C.NOT_UNFAVORABLE not in C.UNFAVORABLE_CATEGORIES


def test_bands_are_contiguous_and_cover_top_100k():
    ranked = [b for b in C.POPULARITY_BANDS if b.rank_min is not None]
    assert ranked[0].rank_min == 1
    assert ranked[-1].rank_max == 100_000
    for prev, nxt in zip(ranked[:-1], ranked[1:], strict=True):
        assert nxt.rank_min == prev.rank_max + 1


def test_band_names_unique_and_not_ranked_last():
    assert len(set(C.BAND_NAMES)) == len(C.BAND_NAMES)
    assert C.BAND_NAMES[-1] == C.NOT_RANKED


def test_models():
    assert len(set(C.MODEL_NAMES)) == len(C.MODEL_NAMES)
    assert C.GROUND_TRUTH in C.MODEL_NAMES
    assert C.BEST_MODEL in C.MODEL_NAMES


def test_split_ratios_sum_to_one():
    assert abs(sum(C.SPLIT_RATIOS.values()) - 1.0) < 1e-9
