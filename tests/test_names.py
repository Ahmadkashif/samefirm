import pytest

from samefirm.names import fold, latin, split_name


@pytest.mark.parametrize("a, b", [
    ('Публичное акционерное общество "Сбербанк России"', "PUBLICHNOE AKTSIONERNOE OBSHCHESTVO SBERBANK ROSSII"),
    ('ООО "Юхнов"', "OBSHCHESTVO S OGRANICHENNOI OTVETSTVENNOSTIU IUKHNOV"),
    ("Общество с ограниченной ответственностью «Щёлково»", "SHCHELKOVO LLC"),
    ("Yıldız Dış Ticaret Limited Şirketi", "YILDIZ DIS TICARET LTD. STI."),
    ("GRUPO SOL, S.A. DE C.V.", "Grupo Sol Sociedad Anónima de Capital Variable"),
    ("深圳华威有限公司", "SHENZHEN HUAWEI YOUXIAN GONGSI"),
])
def test_same_name_in_two_forms_agrees(a, b):
    (core_a, form_a), (core_b, form_b) = split_name(a), split_name(b)
    assert "".join(core_a) == "".join(core_b)
    assert form_a == form_b


@pytest.mark.parametrize("a, b", [("Volga", "Vologda"), ("Zarya", "Zorya"), ("Khimprom", "Himikprom"), ("Sever", "Severny")])
def test_different_words_stay_different(a, b):
    assert fold(latin(a)) != fold(latin(b))


def test_legal_forms_are_not_read_as_the_name():
    assert split_name("JOINT STOCK COMPANY ZENIT") == (("zenit",), frozenset({"STOCK"}))
    assert split_name("Zenit OOO")[1] == frozenset({"LIMITED"})


def test_a_name_of_only_form_words_is_kept():
    assert split_name("The Limited Company")[0]


def test_empty_and_odd_names_do_not_crash():
    for text in ("", "---", "!!!", "\u200b", "1С"):
        split_name(text)
