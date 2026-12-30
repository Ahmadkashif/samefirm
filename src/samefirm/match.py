"""Find candidate pairs and weigh the evidence for each one."""

import math
import re
from dataclasses import dataclass, field
from functools import lru_cache

from .names import fold, latin, split_name

FEATURES = ["name", "exact", "rarity", "form_same", "form_conflict", "country_same", "country_conflict",
            "city_same", "city_conflict", "postcode_same", "street"]
FULL_WEIGHT = 15   # shared words this telling, together, count as fully rare
CITY = {"moskva": "moscow", "sankt peterburg": "st petersburg", "saint petersburg": "st petersburg", "peterburg": "st petersburg",
        "minsk": "minsk", "xianggang": "hong kong", "hongkong": "hong kong", "ciudad de mexico": "mexico city",
        "mexico": "mexico city", "mexico df": "mexico city", "kyiv": "kiev", "lefkosia": "nicosia", "lemesos": "limassol",
        "beijing shi": "beijing", "dubayy": "dubai", "tihran": "tehran"}


@dataclass
class Firm:
    """One registry record, with its comparison keys worked out once."""
    id: str
    names: list[str]
    addresses: list[dict] = field(default_factory=list)
    ids: list[list[str]] = field(default_factory=list)

    def __post_init__(self):
        for a in self.addresses:  # some lists file Hong Kong under China
            if a.get("country") == "CN" and city(a.get("city", "")) in _HONG_KONG:
                a["country"] = "HK"
        self.keys = [(split_name(n), n) for n in self.names]
        # The name as written, legal form included, for spotting a true copy.
        self.plain = {latin(n) for n in self.names}
        self.countries = {a["country"] for a in self.addresses if a.get("country")}
        self.cities = {(a.get("country", ""), city(a["city"])) for a in self.addresses if a.get("city")}
        self.postcodes = {(a.get("country", ""), re.sub(r"\W", "", a["postcode"]).upper())
                          for a in self.addresses if len(a.get("postcode", "")) >= 4}


def city(text: str) -> str:
    text = re.sub(r"^(g|gor|gorod) ", "", latin(text))
    text = re.sub(r" (g|city|shi)$", "", text)
    return fold(CITY.get(text, text))


_HONG_KONG = {city("Hong Kong"), city("香港")}


class Weights:
    """How telling each word is: rare words count for more.

    Only common words are kept in the table. A word that is missing is taken to
    appear in `unseen` records.
    """

    def __init__(self, counts: dict[str, int], total: int, unseen: int = 10):
        self.counts, self.total, self.unseen = counts, max(total, 1), unseen
        self.cache = {}

    def __call__(self, word: str) -> float:
        got = self.cache.get(word)
        if got is None:
            got = self.cache[word] = math.log((self.total + 1) / (self.counts.get(word, self.unseen) + 1)) + 0.1
        return got


@lru_cache(500_000)
def word_likeness(a: str, b: str) -> float:
    """1 for the same word, less for a small slip in a long word, else 0."""
    if a == b:
        return 1.0
    longest = max(len(a), len(b))
    if longest < 5 or abs(len(a) - len(b)) > 2 or a.isdigit() or b.isdigit():
        return 0.0
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        last, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            last, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, last + (x != y))
    ratio = 1 - row[-1] / longest
    return ratio if ratio >= 0.8 else 0.0


def compare_words(a: tuple, b: tuple, weight: Weights) -> tuple[float, float]:
    """Likeness of two names (0 to 1) and the weight of the words they share."""
    if "".join(a) == "".join(b):
        return 1.0, max(sum(map(weight, a)), sum(map(weight, b)))
    left, shared = list(b), 0.0
    for word in sorted(a, key=weight, reverse=True):
        best, hit = 0.0, None
        for other in left:
            like = word_likeness(word, other)
            if like > best:
                best, hit = like, other
        if hit is not None:
            left.remove(hit)
            shared += best * min(weight(word), weight(hit))
    return 2 * shared / (sum(map(weight, a)) + sum(map(weight, b))), shared


def best_names(a: Firm, b: Firm, weight: Weights):
    """The closest pair of names: likeness, shared weight, and the two names."""
    best = (0.0, 0.0, None, None)
    for ka, na in a.keys:
        for kb, nb in b.keys:
            like, shared = compare_words(ka[0], kb[0], weight)
            if (like, shared) > best[:2]:
                best = (like, shared, (ka, na), (kb, nb))
    return best


def evidence(a: Firm, b: Firm, weight: Weights) -> tuple[dict[str, float], dict[str, str]]:
    """Numbers for the score, and the same facts in words for the reader."""
    like, shared, pa, pb = best_names(a, b, weight)
    x = dict.fromkeys(FEATURES, 0.0)
    said = {}
    if pa is None:
        return x, {"name": "no words in common"}
    x["name"], x["rarity"] = like, like * min(shared, FULL_WEIGHT) / FULL_WEIGHT
    x["exact"] = float(any(p == q for p in a.plain for q in b.plain))
    said["name"] = f"{pa[1]} / {pb[1]} ({like:.0%} alike once written the same way)"
    fa, fb = pa[0][1], pb[0][1]
    if fa and fb:
        same = bool(fa & fb)
        x["form_same" if same else "form_conflict"] = 1.0
        said["form"] = "same kind of legal form" if same else "different kinds of legal form"
    if a.countries and b.countries:
        same = a.countries & b.countries
        x["country_same" if same else "country_conflict"] = 1.0
        said["country"] = f"both list {', '.join(sorted(same))}" if same else f"{', '.join(sorted(a.countries))} against {', '.join(sorted(b.countries))}"
        # City and postcode only mean something inside a shared country.
        ca, cb = {c for c in a.cities if c[0] in same}, {c for c in b.cities if c[0] in same}
        if ca and cb:
            hit = {c[1] for c in ca & cb}
            x["city_same" if hit else "city_conflict"] = 1.0
            said["city"] = "same city" if hit else "different cities"
        codes = {c for c in a.postcodes & b.postcodes if c[0] in same}
        if codes:
            x["postcode_same"] = 1.0
            said["postcode"] = f"both list {', '.join(sorted(c[1] for c in codes))}"
        best = max((street(p, q) for p in a.addresses for q in b.addresses if p.get("country") == q.get("country")), default=0.0)
        if best > 0:
            x["street"] = best
            said["street"] = f"{best:.0%} of the shorter street line is the same"
    return x, said


@lru_cache(200_000)
def _street_words(line: str) -> frozenset:
    skip = {"ul", "ulica", "street", "str", "st", "d", "dom", "no", "road", "rd", "of", "ofis", "office", "kom", "pom", "floor", "avenue", "ave", "g"}
    return frozenset(w for w in map(fold, latin(line).split()) if w not in skip)


def street(p: dict, q: dict) -> float:
    a, b = _street_words(p.get("line", "")), _street_words(q.get("line", ""))
    if min(len(a), len(b)) < 2:
        return 0.0
    return len(a & b) / min(len(a), len(b))


# --- identifiers -----------------------------------------------------------
# Shapes of national numbers where one company has one number of that shape, so
# two different numbers mean two different companies.
UNIQUE = {"RU": r"\d{13}", "CN": r"[0-9A-Z]{18}", "BY": r"\d{9}", "UA": r"\d{8}", "GB": r"[0-9A-Z]{8}", "IN": r"[A-Z]\d{5}[A-Z]{2}\d{4}[A-Z]{3}\d{6}"}
# Here company numbers come from local courts, states or free zones, and the same
# number can belong to unrelated companies. They settle nothing.
LOCAL = {"DE", "US", "CA", "AE", "MX"}
_NOT_IDS = ("sanctions", "Organization", "Target", "Executive Order", "Website", "Email", "Phone", "Currency", "Transactions",
            "Listing", "Effective", "Gazette", "SWIFT", "BIK", "Vessel", "Aircraft", "D-U-N-S")


def clean_ids(firm: Firm) -> set[tuple[str, str]]:
    """(country, number) for numbers long enough to identify a company."""
    out = set()
    home = next(iter(firm.countries)) if len(firm.countries) == 1 else ""
    for kind, number, country in firm.ids:
        if any(w in kind for w in _NOT_IDS):
            continue
        value = re.sub(r"[^0-9A-Z]", "", number.upper()).lstrip("0")
        country = country or home
        if country in LOCAL:
            continue
        if country and len(value) >= 6 and sum(c.isdigit() for c in value) >= 5:
            out.add((country, value))
    return out


def id_verdict(a: Firm, b: Firm) -> tuple[str, str]:
    """'same', 'different' or 'unknown' from registration numbers alone."""
    if any(b.id == n for _, n, _ in a.ids) or any(a.id == n for _, n, _ in b.ids):
        return "same", "one record names the other's LEI"
    x, y = clean_ids(a), clean_ids(b)
    if x & y:
        country, number = sorted(x & y)[0]
        return "same", f"both carry {country} number {number}"
    for country, shape in UNIQUE.items():
        p, q = ({v for c, v in side if c == country and re.fullmatch(shape, v)} for side in (x, y))
        if p and q:
            return "different", f"{country} number {min(p)} against {min(q)}"
    return "unknown", ""


# --- candidates ------------------------------------------------------------
class Index:
    """Looks up firms by their most telling words, and by the whole name run together."""

    def __init__(self, firms: list[Firm], weight: Weights, words_per_name: int = 3):
        self.firms, self.weight = firms, weight
        self.words, self.whole = {}, {}
        for i, firm in enumerate(firms):
            for (core, _), _ in firm.keys:
                self.whole.setdefault("".join(core), set()).add(i)
                for w in sorted(set(core), key=weight, reverse=True)[:words_per_name]:
                    self.words.setdefault(w, set()).add((i, core))

    def near(self, other: Firm, least: float = 0.55) -> set[int]:
        """Positions of firms that share enough of a name to be worth a look."""
        weight, out = self.weight, set()
        for (core, _), _ in other.keys:
            out |= self.whole.get("".join(core), set())
            mine = set(core)
            total = sum(map(weight, core))
            seen = set()
            for w in mine:
                for i, theirs in self.words.get(w, ()):
                    if i in out or (i, theirs) in seen:
                        continue
                    seen.add((i, theirs))
                    both = sum(weight(t) for t in mine.intersection(theirs))
                    if 2 * both >= least * (total + sum(map(weight, theirs))):
                        out.add(i)
        return out


@dataclass
class Model:
    weights: dict[str, float]
    base: float
    likely: float   # at or above: likely the same firm
    check: float    # at or above: worth a look

    def points(self, x: dict[str, float]) -> dict[str, float]:
        return {k: self.weights[k] * v for k, v in x.items() if v}

    def score(self, x: dict[str, float]) -> float:
        z = self.base + sum(self.points(x).values())
        return 1 / (1 + math.exp(-max(-30.0, min(30.0, z))))


def judge(a: Firm, b: Firm, weight: Weights, model: Model, use_ids: bool = True) -> dict:
    """The answer for one pair, with its evidence. A person has the last word."""
    x, said = evidence(a, b, weight)
    score = model.score(x)
    verdict, why = id_verdict(a, b) if use_ids else ("unknown", "")
    if verdict == "same":
        answer = "same number"
    elif verdict == "different":
        answer = "different number"
    else:
        answer = "likely same" if score >= model.likely else "check" if score >= model.check else "unlikely"
    if why:
        said = {"number": why, **said}
    return {"a": a.id, "b": b.id, "answer": answer, "score": round(score, 4), "evidence": said,
            "points": {k: round(v, 2) for k, v in model.points(x).items()}}
