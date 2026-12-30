import random

import pytest

from samefirm.match import FEATURES, Firm, Model
from samefirm.study import cutoff, fit, half, settle, solve, tally


def row(score, truth, found=True, sdn="1"):
    return {"score": score, "truth": truth, "found": found, "sdn": sdn}


def test_missed_pairs_count_against_recall():
    rows = [row(0.9, "same"), row(0.9, "same", found=False), row(0.9, "different"), row(0.9, "unknown"), row(0.1, "same")]
    got = tally(rows, lambda r: r["score"] > 0.5)
    assert (got["right"], got["wrong"], got["unsettled"], got["all_true"]) == (1, 1, 1, 3)
    assert got["precision"] == 0.5 and got["recall"] == pytest.approx(1 / 3, abs=1e-4)


def test_cutoff_never_splits_a_tie():
    rows = [row(0.9, "same"), row(0.8, "same"), row(0.8, "different"), row(0.8, "different")]
    assert cutoff(rows, lambda r: r["score"], 0.95) == 0.9


def test_a_company_with_a_known_lei_rules_out_other_leis():
    rows = settle([row(1, "same"), row(1, "unknown"), row(1, "unknown", sdn="2")])
    assert [r["truth"] for r in rows] == ["same", "different", "unknown"]


def test_halves_are_fixed_and_by_company():
    assert half("306") == half("306")
    assert 400 < sum(half(str(i)) == "test" for i in range(1000)) < 600


def test_solve_and_fit_recover_a_known_rule():
    assert solve([[2.0, 1.0], [1.0, 3.0]], [3.0, 5.0]) == pytest.approx([0.8, 1.4])
    rng = random.Random(1)
    rows = []
    for _ in range(600):
        x = [rng.random() for _ in FEATURES]
        rows.append({"x": x, "truth": "same" if x[0] + rng.gauss(0, 0.1) > 0.5 else "different"})
    weights, base = fit(rows)
    model = Model(weights, base, 0.5, 0.5)
    assert weights["name"] > 5 and all(abs(v) < 1.5 for k, v in weights.items() if k != "name")
    right = sum((model.score(dict(zip(FEATURES, r["x"]))) > 0.5) == (r["truth"] == "same") for r in rows)
    assert right / 600 > 0.9


def test_hong_kong_filed_under_china_is_moved():
    assert Firm("1", ["Vega"], [{"line": "", "city": "Hong Kong", "postcode": "", "country": "CN"}]).countries == {"HK"}
