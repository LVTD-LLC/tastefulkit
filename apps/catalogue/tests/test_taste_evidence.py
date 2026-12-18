from types import SimpleNamespace

from apps.catalogue.context import Evidence


def example(pk, *names):
    tags = [SimpleNamespace(name=name) for name in names]
    return SimpleNamespace(pk=pk, tags=SimpleNamespace(all=lambda: tags))


def test_distinct_examples_outrank_repeated_votes_on_one_reference():
    evidence = Evidence()
    favorite = example(1, "dense")
    for pk in range(2, 8):
        evidence.comparison(favorite, example(pk))
    evidence.save(favorite)
    evidence.save(example(8, "minimal"))
    evidence.save(example(9, "minimal"))
    broad, narrow = evidence.signals()
    assert broad["tag"] == "minimal"
    assert broad["pattern"] == "multiple_examples"
    assert broad["distinct_designs"] == 2
    assert narrow["pattern"] == "single_example"
    assert narrow["distinct_designs"] == 1
    assert narrow["wins"] == 6 and narrow["saves"] == 1


def test_a_saved_loser_is_mixed_not_an_avoidance():
    evidence = Evidence()
    loser = example(1, "serif", "warm")
    evidence.comparison(example(2, "warm"), loser)
    evidence.save(loser)
    signals = {signal["tag"]: signal for signal in evidence.signals()}
    assert signals["serif"]["pattern"] == "mixed"
    assert signals["serif"]["distinct_designs"] == 1
    assert signals["serif"]["example_ids"] == {"losses": "1", "saves": "1"}
    assert signals["warm"]["pattern"] == "single_example"
    assert signals["warm"]["distinct_designs"] == 1


def test_ranking_caps_signed_features_without_truncating_the_total():
    from apps.catalogue.arena import PersonalRanking

    design = example(7, "z", "b", "a", "c")
    design.kind = "dashboard"
    design.industry = "Retail"
    affinity = {"tag:a": 1, "tag:b": -1, "tag:c": 1, "tag:z": 1, "industry:retail": -2}
    ranking = PersonalRanking({}, set(), affinity, 1)
    result = ranking.explain(design)
    assert result["leading_features"] == [
        {"feature": "industry:retail", "points": -16},
        {"feature": "tag:a", "points": 8},
        {"feature": "tag:b", "points": -8},
    ]
    assert result["similarity_points"] == 0
    assert ranking.score(design) == 1000
