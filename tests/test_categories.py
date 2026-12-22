"""Tests for search_categories: bundled Overture taxonomy lookup (issue #116)."""

from placeroot import categories, server


def test_coffee_query_finds_coffee_shop_with_full_path():
    results = categories.search_categories("coffee")
    assert results
    slugs = {r["slug"] for r in results}
    assert "coffee_shop" in slugs
    for row in results:
        assert isinstance(row["path"], list)
        assert row["path"]
    coffee_shop = next(r for r in results if r["slug"] == "coffee_shop")
    assert coffee_shop["path"] == ["eat_and_drink", "cafe", "coffee_shop"]


def test_exact_slug_match_ranks_first():
    results = categories.search_categories("coffee_shop")
    assert results
    assert results[0]["slug"] == "coffee_shop"


def test_sibling_categories_are_disambiguated():
    results = categories.search_categories("grocery", limit=20)
    slugs = {r["slug"] for r in results}
    assert "grocery_store" in slugs
    assert "specialty_grocery_store" in slugs


def test_limit_is_respected():
    results = categories.search_categories("restaurant", limit=3)
    assert len(results) <= 3


def test_empty_query_returns_empty_results_via_server_tool():
    assert server.search_categories(query="") == {"results": []}
    assert server.search_categories(query="   ") == {"results": []}


def test_limit_out_of_range_is_clamped_not_an_error():
    # Convention (#283): out-of-range limit clamps into [0, 50], matching
    # every other tool's limit handling, rather than returning an error.
    assert server.search_categories(query="coffee", limit=0) == {"results": []}
    results = server.search_categories(query="coffee", limit=999)
    assert "error" not in results
    assert len(results["results"]) <= 50


def test_returned_slug_is_directly_usable_from_bundled_csv():
    results = categories.search_categories("coffee")
    all_slugs = {row["slug"] for row in categories._load_categories()}
    assert results[0]["slug"] in all_slugs


def test_accented_query_matches_its_unaccented_slug():
    # The taxonomy and synonym lexicon are ASCII, so "café" shares no
    # substring with "cafe": before folding it fell through to the
    # embeddings tail and came back as zoo / canyon at confidence 0.05.
    plain = categories.search_categories("cafe", limit=3)
    for query in ("café", "Café", "CAFÉ"):
        assert categories.search_categories(query, limit=3) == plain


def test_accented_query_reaches_a_slug_word_through_the_token_fallback():
    # "pâtisserie" is no slug's prefix or substring once folded either; it
    # has to reach patisserie_cake_shop through its slug word.
    results = categories.search_categories("pâtisserie", limit=3)
    assert results
    assert results[0]["slug"] == "patisserie_cake_shop"
    assert (
        results[0]["confidence"]
        == categories.search_categories("patisserie", limit=3)[0]["confidence"]
    )


def test_combining_marks_only_query_returns_empty():
    # Folding must not turn a query of nothing but marks into "" and then
    # into a match-everything search.
    assert categories.search_categories("\u0301\u0301") == []
