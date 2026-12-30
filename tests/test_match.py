import json

import pytest

from samefirm.match import Firm, Index, Model, Weights, clean_ids, compare_words, evidence, id_verdict, judge, word_likeness
from samefirm.names import split_name

W = Weights({"trading": 60000, "golden": 9000, "star": 12000, "bank": 30000}, 3_500_000)
RU = {"line": "ul. Primernaya 14", "city": "Moscow", "postcode": "101000", "country": "RU"}


def firm(name, id="x", place=RU, ids=(), others=()):
    return Firm(id, [name, *others], [place] if place else [], [list(i) for i in ids])


def core(name):
    return split_name(name)[0]


def test_common_words_count_for_less_than_rare_ones():
    common, _ = compare_words(core("Golden Star Trading"), core("Golden Star Bank"), W)
    rare, _ = compare_words(core("Kvartsit Trading"), core("Kvartsit Bank"), W)
    assert rare > common


def test_split_or_joined_names_are_the_same():
    assert compare_words(core("Alfa Bank"), core("Alfabank"), W)[0] == 1


def test_numbers_must_match_exactly():
    assert word_likeness("zavod12345", "zavod12345") == 1
    assert word_likeness("123456", "123457") == 0
    assert word_likeness("kvarcit", "kvarzit") > 0.7 and word_likeness("volga", "olga") > 0 and word_likeness("star", "stan") == 0


def test_exonyms_and_scripts_give_the_same_city_and_street():
    there = {"line": "улица Примерная, дом 14", "city": "Москва", "postcode": "101000", "country": "RU"}
    x, said = evidence(firm("OOO Vega"), firm("ООО Вега", place=there), W)
    assert x["city_same"] and x["postcode_same"] and x["country_same"] and x["form_same"]
    assert x["street"] == 1 and x["name"] == 1
    assert set(said) == {"name", "form", "country", "city", "postcode", "street"}


def test_city_is_not_compared_across_countries():
    abroad = {"line": "1 Main St", "city": "Moscow", "postcode": "83843", "country": "US"}
    x, _ = evidence(firm("Vega"), firm("Vega", place=abroad), W)
    assert x["country_conflict"] and not x["city_same"] and not x["postcode_same"]


def test_numbers_decide_when_both_records_have_one():
    model = Model(dict.fromkeys(["name"], 10.0) | {k: 0.0 for k in ("exact", "rarity", "form_same", "form_conflict", "country_same",
                  "country_conflict", "city_same", "city_conflict", "postcode_same", "street")}, -2, 0.9, 0.5)
    a = firm("OOO Vega", "a", ids=[("Registration Number", "1027700132195", "RU")])
    twin = firm("OOO Vega", "b", ids=[("RA000499", "1027700999999", "RU")])
    renamed = firm("OOO Orion", "c", ids=[("RA000499", "1027700132195", "RU")])
    assert judge(a, twin, W, model)["answer"] == "different number"
    assert judge(a, renamed, W, model)["answer"] == "same number"
    # The study hides numbers. The score must not change with them.
    hidden = judge(a, twin, W, model, use_ids=False)
    assert hidden["answer"] == "likely same" and "number" not in hidden["evidence"]


def test_number_of_another_kind_or_country_settles_nothing():
    a = firm("Vega", ids=[("Tax ID No.", "7707083893", "RU"), ("SWIFT/BIC", "SABRRUMM123456", "RU"), ("Website", "vega12345.ru", "RU")])
    assert id_verdict(a, firm("Vega", ids=[("RA000499", "1027700132195", "RU")]))[0] == "unknown"
    assert id_verdict(a, firm("Vega", ids=[("RA1", "7707083893", "KZ")]))[0] == "unknown"
    assert clean_ids(a) == {("RU", "7707083893")}


def test_index_finds_other_scripts_and_skips_common_words():
    firms = [firm("SEVERNYI VETER LLC", "1"), firm("GOLDEN STAR TRADING LLC", "2")]
    index = Index(firms, W)
    assert index.near(firm('ООО "Северный Ветер"')) == {0}
    assert index.near(firm("Trading House Kvartsit")) == set()


def test_records_with_nothing_in_them():
    x, said = evidence(Firm("1", ["???"]), Firm("2", ["Vega"]), W)
    assert not any(x.values()) and said
    assert json.dumps(x)


def test_no_evidence_is_never_a_link():
    from samefirm.cli import load_model
    model, weight = load_model()
    got = judge(firm("Golden Star Trading", place=None), firm("Golden Sun Trading", place=None), weight, model)
    assert got["answer"] in ("unlikely", "check")
