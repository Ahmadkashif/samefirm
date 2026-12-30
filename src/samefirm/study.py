"""Measure the matcher on real records, with registration numbers as the answer key.

The matcher scores pairs without seeing any registration number. The numbers
then say which pairs are right (same number) or wrong (two different numbers of
a kind that a company has only one of). Pairs the numbers cannot settle are
counted apart.
"""

import hashlib
import json
import math
import multiprocessing as mp
import random
import re
from collections import Counter
from pathlib import Path

from .match import FEATURES, Firm, Index, Model, Weights, clean_ids, evidence, id_verdict
from .names import latin, split_name

KEEP = 60          # words in fewer records than this are left out of the table
_shared = {}


def load(path: Path) -> list[Firm]:
    with open(path) as f:
        return [Firm(**json.loads(line)) for line in f]


def _count(path):
    words, n = Counter(), 0
    with open(path) as f:
        for line in f:
            names = json.loads(line)["names"]
            words.update({w for name in names for w in split_name(name)[0]})
            n += 1
    return Counter({w: c for w, c in words.items() if c > 1}), n


def count_words(parts, workers):
    total, n = Counter(), 0
    with mp.get_context("fork").Pool(workers) as pool:
        for words, k in pool.imap_unordered(_count, parts):
            total.update(words)
            n += k
    return {w: c for w, c in sorted(total.items(), key=lambda p: -p[1]) if c >= KEEP}, n


def script(name: str) -> str:
    if re.search(r"[\u0400-\u04ff]", name):
        return "Cyrillic"
    if re.search(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]", name):
        return "Chinese, Japanese or Korean"
    if re.search(r"[\u0590-\u06ff]", name):
        return "Arabic or Hebrew"
    return "Latin" if re.search(r"[A-Za-z]", name) else "Other"


def plain(name: str) -> str:
    return re.sub(r"[^\w]+", " ", name.lower()).strip()


def edit_likeness(a: str, b: str) -> float:
    longest = max(len(a), len(b))
    if not longest or min(len(a), len(b)) < 0.5 * longest:
        return 0.0
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        last, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            last, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, last + (x != y))
    return 1 - row[-1] / longest


def _find(path):
    """Candidate pairs from one part of the list, and the records in them."""
    index, by_id = _shared["index"], _shared["by_id"]
    pairs, records = [], []
    with open(path) as f:
        for line in f:
            other = Firm(**json.loads(line))
            near = index.near(other)
            sure = {i for key in clean_ids(other) | {("LEI", other.id)} for i in by_id.get(key, ())}
            if near | sure:
                records.append(line)
                pairs += [(i, other.id, i in near) for i in near | sure]
    return pairs, records


def find_pairs(data: Path, workers: int = 6) -> None:
    """Pass over the whole company list twice: count words, then find pairs.

    This is the slow part. It does not look at features or answers, so the
    scoring below can be rerun without it.
    """
    parts = sorted((data / "gleif").glob("*.jsonl"))
    counts, n = count_words(parts, workers)
    (data / "words.json").write_text(json.dumps({"records": n, "counts": counts}, ensure_ascii=False))
    print(n, "records,", len(counts), "words kept", flush=True)
    firms = load(data / "sdn.jsonl")
    by_id = {}
    for i, firm in enumerate(firms):
        for key in clean_ids(firm) | {("LEI", v) for _, v, _ in firm.ids if re.fullmatch(r"[0-9A-Z]{18}\d{2}", v)}:
            by_id.setdefault(key, []).append(i)
    _shared.update(index=Index(firms, Weights(counts, n)), by_id=by_id)
    with mp.get_context("fork").Pool(workers) as pool, open(data / "near.jsonl", "w") as near, open(data / "found.jsonl", "w") as found:
        for pairs, records in pool.imap_unordered(_find, parts):
            near.writelines(records)
            for i, lei, hit in pairs:
                found.write(json.dumps([firms[i].id, lei, hit]) + "\n")


def _describe(chunk):
    firms, weight = _shared["firms"], _shared["weight"]
    out = []
    for line, mates in chunk:
        other = Firm(**json.loads(line))
        for sdn, hit in mates:
            firm = firms[sdn]
            x, _ = evidence(firm, other, weight)
            verdict, _ = id_verdict(firm, other)
            names = [(plain(p), plain(q)) for p in firm.names for q in other.names]
            shared = bool(firm.countries & other.countries)
            out.append({
                "sdn": sdn, "lei": other.id, "found": hit, "truth": verdict, "x": [round(x[k], 5) for k in FEATURES],
                "script": script(other.names[0]), "exact": shared and any(p == q for p, q in names),
                "edit": shared * max(edit_likeness(p, q) for p, q in names),
                "edit_latin": shared * max(edit_likeness(p, q) for p in firm.plain for q in other.plain)})
    return out


def describe(data: Path, workers: int = 6) -> list[dict]:
    """Features, baselines and the answer key for every candidate pair."""
    mates = {}
    with open(data / "found.jsonl") as f:
        for line in f:
            sdn, lei, hit = json.loads(line)
            mates.setdefault(lei, []).append((sdn, hit))
    words = json.loads((data / "words.json").read_text())
    _shared.update(firms={f.id: f for f in load(data / "sdn.jsonl")}, weight=Weights(words["counts"], words["records"]))
    with open(data / "near.jsonl") as f:
        jobs = [(line, mates[json.loads(line)["id"]]) for line in f]
    chunks = [jobs[i:i + 2000] for i in range(0, len(jobs), 2000)]
    with mp.get_context("fork").Pool(workers) as pool:
        return [r for part in pool.imap(_describe, chunks) for r in part]


# --- fitting and scoring ---------------------------------------------------
TARGET = 0.95      # share of proposed links that must be right on the tuning half
CHECK = 0.50


def half(sdn_id: str) -> str:
    """Each listed company falls wholly in one half, whatever its pairs."""
    return "test" if int(hashlib.md5(sdn_id.encode()).hexdigest(), 16) % 2 else "tune"


def settle(rows: list[dict]) -> list[dict]:
    """Use the rule that one company has one LEI to settle more pairs."""
    known = {r["sdn"] for r in rows if r["truth"] == "same"}
    for r in rows:
        if r["truth"] == "unknown" and r["sdn"] in known:
            r["truth"] = "different"
    return rows


def fit(rows: list[dict], rounds: int = 25, ridge: float = 1.0) -> tuple[dict, float]:
    """Logistic regression by Newton steps. Small enough to read, quick enough to rerun."""
    data = [([1.0, *r["x"]], float(r["truth"] == "same")) for r in rows]
    n = len(FEATURES) + 1
    w = [0.0] * n
    for _ in range(rounds):
        grad = [-ridge * v if i else 0.0 for i, v in enumerate(w)]
        hess = [[(ridge if i == j and i else 1e-6 * (i == j)) for j in range(n)] for i in range(n)]
        for x, y in data:
            z = sum(a * b for a, b in zip(w, x))
            p = 1 / (1 + math.exp(-max(-30.0, min(30.0, z))))
            s = p * (1 - p)
            on = [i for i in range(n) if x[i]]
            for i in on:
                grad[i] += (y - p) * x[i]
                for j in on:
                    hess[i][j] += s * x[i] * x[j]
        step = solve(hess, grad)
        w = [a + b for a, b in zip(w, step)]
        if max(map(abs, step)) < 1e-7:
            break
    return dict(zip(FEATURES, w[1:])), w[0]


def solve(a, b):
    n = len(b)
    m = [row[:] + [v] for row, v in zip(a, b)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        m[c], m[p] = m[p], m[c]
        for r in range(c + 1, n):
            k = m[r][c] / m[c][c]
            for j in range(c, n + 1):
                m[r][j] -= k * m[c][j]
    out = [0.0] * n
    for i in reversed(range(n)):
        out[i] = (m[i][n] - sum(m[i][j] * out[j] for j in range(i + 1, n))) / m[i][i]
    return out


def cutoff(rows, value, target):
    """Lowest score at which the settled pairs above it are right often enough."""
    right = wrong = 0
    best = float("inf")
    ordered = sorted((r for r in rows if r["truth"] != "unknown" and r["found"]), key=value, reverse=True)
    for i, r in enumerate(ordered):
        right += r["truth"] == "same"
        wrong += r["truth"] == "different"
        tie = i + 1 < len(ordered) and value(ordered[i + 1]) == value(r)
        if not tie and right / (right + wrong) >= target:
            best = value(r)
    return best


def wilson(k, n):
    if not n:
        return [0.0, 1.0]
    z, p = 1.96, k / n
    mid, spread = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round((mid - spread) / (1 + z * z / n), 4), round((mid + spread) / (1 + z * z / n), 4)]


def tally(rows, chosen):
    total = sum(r["truth"] == "same" for r in rows)
    got = [r for r in rows if r["found"] and chosen(r)]
    right = sum(r["truth"] == "same" for r in got)
    wrong = sum(r["truth"] == "different" for r in got)
    return {"right": right, "wrong": wrong, "unsettled": len(got) - right - wrong, "all_true": total,
            "precision": round(right / (right + wrong), 4) if right + wrong else None,
            "precision_interval": wilson(right, right + wrong),
            "recall": round(right / total, 4) if total else None, "recall_interval": wilson(right, total)}


def lead_interval(rows, ours, theirs, draws=2000):
    """95% interval for how many more right links we find, resampling listed companies."""
    gain = {}
    for r in rows:
        if r["truth"] == "same":
            gain[r["sdn"]] = gain.get(r["sdn"], 0) + (r["found"] and ours(r)) - (r["found"] and theirs(r))
    values, rng = list(gain.values()), random.Random(45)
    got = sorted(sum(rng.choices(values, k=len(values))) for _ in range(draws))
    return [got[int(0.025 * draws)], got[int(0.975 * draws)]]


def evaluate(data: Path) -> tuple[dict, dict]:
    rows = settle(describe(data))
    tune = [r for r in rows if half(r["sdn"]) == "tune"]
    test = [r for r in rows if half(r["sdn"]) == "test"]
    weights, base = fit([r for r in tune if r["truth"] != "unknown" and r["found"]])
    model = Model(weights, base, 1.0, 1.0)
    for r in rows:
        r["score"] = model.score(dict(zip(FEATURES, r["x"])))
    by = {
        "samefirm": lambda r: r["score"],
        "similar spelling after romanising, same country": lambda r: r["edit_latin"],
        "similar spelling, same country": lambda r: r["edit"],
    }
    cuts = {name: cutoff(tune, value, TARGET) for name, value in by.items()}
    model.likely, model.check = cuts["samefirm"], cutoff(tune, by["samefirm"], CHECK)
    methods = {name: {"cutoff": round(cuts[name], 4), **tally(test, lambda r: value(r) >= cuts[name])} for name, value in by.items()}
    methods["exact name, same country"] = tally(test, lambda r: r["exact"])
    methods["samefirm, likely or check"] = tally(test, lambda r: r["score"] >= model.check)
    lead = {name: lead_interval(test, lambda r: r["score"] >= model.likely, pick) for name, pick in {
        "similar spelling after romanising, same country": lambda r: r["edit_latin"] >= cuts["similar spelling after romanising, same country"],
        "exact name, same country": lambda r: r["exact"]}.items()}
    scripts = {}
    for s in sorted({r["script"] for r in test if r["truth"] == "same"}):
        part = [r for r in test if r["script"] == s]
        scripts[s] = {name: tally(part, lambda r: value(r) >= cuts[name]) for name, value in by.items()}
        scripts[s]["exact name, same country"] = tally(part, lambda r: r["exact"])
    same = [r for r in rows if r["truth"] == "same"]
    result = {
        "pairs": len(rows), "tuning_true_pairs": sum(r["truth"] == "same" for r in tune),
        "test_true_pairs": sum(r["truth"] == "same" for r in test),
        "test_different_pairs": sum(r["truth"] == "different" for r in test),
        "found_as_candidate": round(sum(r["found"] for r in same) / len(same), 4),
        "methods": methods, "extra_right_links_interval": lead, "by_script": scripts,
    }
    saved = {"weights": {k: round(v, 4) for k, v in weights.items()}, "base": round(base, 4),
             "likely": round(model.likely, 4), "check": round(model.check, 4)}
    return result, saved
