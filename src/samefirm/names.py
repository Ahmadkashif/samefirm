"""Make names from different scripts and spelling habits comparable.

A name goes through three steps: write it in Latin letters, set the legal form
aside (LLC, OOO and "obshchestvo s ogranichennoy otvetstvennostyu" are one
form), then fold spelling variants so that Yukhnov, Iuhnov and Juchnov agree.
"""

import re
from functools import lru_cache

from anyascii import anyascii

# Legal forms after romanising and folding. LIMITED covers private companies
# whose owners have limited liability; STOCK covers companies with shares.
_FORMS = {
    "LIMITED": """limited liability company|limited liability partnership|company limited|co limited|co ltd|limited company
        private limited|pvt ltd|pte ltd|pte limited|private limited company|sdn bhd|limited|ltd|llc|llp|ltda|limitada|gmbh
        gesellschaft mit beschrankter haftung|sarl|srl|s de rl de cv|s de rl|sociedad de responsabilidad limitada
        sociedad de responsabilidad limitada de capital variable|sociedade limitada|bv|besloten vennootschap|sp z oo|doo|ood|eood|uab|sia
        limited sirketi|limited sti|ltd sti|ltd sirketi|fze|fzco|fzc|fz llc|dmcc|ooo|tov|too|osoo|chuo|odo|wll|spc|kft
        obshchestvo s ogranichennoy otvetstvennostyu|obshchestvo s dopolnitelnoy otvetstvennostyu
        obschestvo s ogranichennoy otvetstvennostyu|tovarishchestvo s ogranichennoy otvetstvennostyu
        tovarystvo z obmezhenoyu vidpovidalnistyu|youxian gongsi|youxian zeren gongsi|yau haan gung si""",
    "STOCK": """public joint stock company|open joint stock company|closed joint stock company|joint stock company|jsc|pjsc|ojsc|cjsc|jscb
        private joint stock company|joint stock|aktsionernoe obshchestvo|publichnoe aktsionernoe obshchestvo|otkrytoe aktsionernoe obshchestvo
        zakrytoe aktsionernoe obshchestvo|nepublichnoe aktsionernoe obshchestvo|ao|oao|zao|pao|nao|publichne aktsionerne tovarystvo
        aktsionerne tovarystvo|public limited company|plc|sa de cv|sapi de cv|sab de cv|sociedad anonima de capital variable
        sociedad anonima|sociedad anonima promotora de inversion de capital variable|sa|sas|sal|spa|ag|aktiengesellschaft|se|nv|ab|oyj|oy|asa
        anonim sirketi|anonim sti|as|inc|incorporated|corporation|corp|psc|qsc|kpsc|sahami am|sherkat sahami am|sherkat sahami khass|gufen youxian gongsi|ad|ead""",
    "": "company|co|kompaniya|sirketi|sti|gongsi|firma|the|kg|de cv|cv|ta",
}
_COMBINING = str.maketrans({"ё": "е", "Ё": "Е", "э": "е", "Э": "Е", "ъ": "", "ь": "", "Ъ": "", "Ь": "",
                            "ı": "i", "İ": "I", "ø": "o", "ß": "ss", "&": " "})
_VARIANTS = [("shch", "sh"), ("sch", "sh"), ("tch", "ch"), ("kh", "h"), ("ts", "c"), ("tz", "c"),
             ("ks", "x"), ("ph", "f"), ("ck", "k"), ("q", "k"), ("w", "v"),
             ("iyu", "u"), ("iya", "a"), ("yu", "u"), ("iu", "u"), ("ju", "u"), ("ya", "a"), ("ia", "a"), ("ja", "a"),
             ("ye", "e"), ("ie", "e"), ("je", "e"), ("yo", "o"), ("io", "o"), ("ey", "ei"), ("iy", "i"), ("yy", "i"), ("ii", "i"), ("yi", "i"), ("y", "i"),
             ("dzh", "j"), ("zh", "j")]  # last, so that this j is not read as a y sound
# Chinese and Japanese names have no spaces, so mark the legal form off first.
_CJK_FORMS = [("股份有限公司", " gufen youxian gongsi "), ("有限责任公司", " youxian gongsi "), ("有限責任公司", " youxian gongsi "),
              ("有限公司", " youxian gongsi "), ("株式会社", " inc "), ("市", " ")]


@lru_cache(200_000)
def fold(word: str) -> str:
    """One key for the common spellings of a word."""
    for a, b in _VARIANTS:
        if a in word:
            word = word.replace(a, b)
    word = re.sub(r"c(?!h)", "k", word) if "c" in word and not word.startswith("c") else word
    return re.sub(r"(.)\1+", r"\1", word)


def latin(text: str) -> str:
    """Lower-case Latin letters and digits, with single spaces."""
    if not text.isascii():
        for a, b in _CJK_FORMS:
            text = text.replace(a, b)
        text = anyascii(text.translate(_COMBINING))
    text = text.lower().replace("'", "").replace("`", "")
    # S.A. de C.V. -> sa de cv, but "St. Petersburg" keeps its gap.
    text = re.sub(r"\b([a-z])\.\s?(?=[a-z]\b)", r"\1", text)
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def _build():
    table = {}
    for form, phrases in _FORMS.items():
        for phrase in re.split(r"[|\n]", phrases):
            if phrase.strip():
                table[tuple(fold(w) for w in phrase.split())] = form
    return table, max(map(len, table))


_TABLE, _LONGEST = _build()


@lru_cache(100_000)
def split_name(text: str) -> tuple[tuple[str, ...], frozenset[str]]:
    """The words that identify the firm, and its legal forms."""
    words = [fold(w) for w in latin(text).split()]
    core, forms, i = [], set(), 0
    while i < len(words):
        for size in range(min(_LONGEST, len(words) - i), 0, -1):
            form = _TABLE.get(tuple(words[i:i + size]))
            if form is not None:
                if form:
                    forms.add(form)
                i += size
                break
        else:
            core.append(words[i])
            i += 1
    if not core:  # a name made only of form words is still a name
        core = words
    return tuple(core), frozenset(forms)
