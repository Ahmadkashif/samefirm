"""Command line entry point."""

import argparse
import csv
import json
import sys
from pathlib import Path

from .match import Firm, Index, Model, Weights, clean_ids, judge

HERE = Path(__file__).parent


def load_model() -> tuple[Model, Weights]:
    m = json.loads((HERE / "model.json").read_text())
    w = json.loads((HERE / "words.json").read_text())
    return Model(m["weights"], m["base"], m["likely"], m["check"]), Weights(w["counts"], w["records"])


def read_firms(path: Path) -> list[Firm]:
    """Records from a CSV. Only id and name are needed; `|` separates other names."""
    out, seen = [], set()
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = {"id", "name"} - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path}: missing column {', '.join(sorted(missing))}")
        for n, row in enumerate(reader, 2):
            r = {k: (v or "").strip() for k, v in row.items() if isinstance(k, str)}
            if not r["id"] or not r["name"]:
                raise ValueError(f"{path}, line {n}: id and name are needed")
            if r["id"] in seen:
                raise ValueError(f"{path}, line {n}: id {r['id']} is used twice")
            seen.add(r["id"])
            country = r.get("country", "").upper()
            place = {"line": r.get("address", ""), "city": r.get("city", ""), "postcode": r.get("postcode", ""), "country": country}
            names = [r["name"], *(x.strip() for x in r.get("other_names", "").split("|") if x.strip())]
            ids = [["number", r["number"], country]] if r.get("number") else []
            out.append(Firm(r["id"], names, [place] if any(place.values()) else [], ids))
    return out


def link(left: list[Firm], right: list[Firm], model: Model, weight: Weights, everything: bool = False) -> list[dict]:
    """Every pair worth showing, best first."""
    index = Index(left, weight)
    by_id = {}
    for i, firm in enumerate(left):
        for key in clean_ids(firm):
            by_id.setdefault(key, set()).add(i)
    out = []
    for other in right:
        near = index.near(other)
        for key in clean_ids(other):
            near |= by_id.get(key, set())
        for i in near:
            got = judge(left[i], other, weight, model)
            if everything or got["answer"] != "unlikely":
                out.append(got)
    order = ["same number", "likely same", "check", "different number", "unlikely"]
    return sorted(out, key=lambda r: (order.index(r["answer"]), -r["score"], r["a"], r["b"]))


def show(rows: list[dict]) -> None:
    for r in rows:
        print(f"\n{r['answer'].upper()}  {r['a']} and {r['b']}  (score {r['score']:.2f})")
        for k, v in r["evidence"].items():
            print(f"  {k:<9} {v}")
    print(f"\n{len(rows)} proposals. A person should confirm each one.")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="samefirm", description="Propose links between company records, with evidence.")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("link", help="compare two CSV files of companies")
    p.add_argument("left", type=Path)
    p.add_argument("right", type=Path)
    p.add_argument("--all", action="store_true", help="also show unlikely pairs")
    p.add_argument("--json", action="store_true")
    s = sub.add_parser("study", help="score the matcher on the downloaded lists")
    s.add_argument("--data", type=Path, default=Path("data"))
    s.add_argument("--reuse-pairs", action="store_true", help="skip the slow search and only fit and score")
    d = sub.add_parser("demo", help="link two made-up registries and write demo/index.html")
    d.add_argument("--out", type=Path, default=Path("demo/index.html"))
    args = parser.parse_args(argv)
    try:
        if args.command == "link":
            rows = link(read_firms(args.left), read_firms(args.right), *load_model(), args.all)
            if args.json:
                print(json.dumps(rows, ensure_ascii=False, indent=1))
            else:
                show(rows)
            return 0
        if args.command == "study":
            from .study import evaluate, find_pairs
            if not args.reuse_pairs:
                find_pairs(args.data)
            result, model = evaluate(args.data)
            Path("study").mkdir(exist_ok=True)
            Path("study/results.json").write_text(json.dumps(result, indent=1) + "\n")
            (HERE / "model.json").write_text(json.dumps(model, indent=1) + "\n")
            (HERE / "words.json").write_text((args.data / "words.json").read_text())
            print(json.dumps(result["methods"], indent=1))
            return 0
        from .demo import run_demo
        return run_demo(args.out)
    except (ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
