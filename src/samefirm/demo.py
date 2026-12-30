"""Link two small made-up registries and write the page."""

import json
from pathlib import Path

from .cli import link, load_model, read_firms, show
from .names import latin

ROOT = Path(__file__).resolve().parents[2]


def run_demo(out: Path) -> int:
    left, right = read_firms(ROOT / "examples/registry-a.csv"), read_firms(ROOT / "examples/registry-b.csv")
    model, weight = load_model()
    rows = link(left, right, model, weight)
    print("Two made-up registries. No real companies.")
    show(rows)
    study = json.loads((ROOT / "study/results.json").read_text())
    print("\nSaved study on real records, test half:")
    for name, m in study["methods"].items():
        print(f"  {name}: {m['right']} right, {m['wrong']} wrong, finds {m['recall']:.0%}")
    firms = {f.id: {"names": f.names, "latin": [latin(n) for n in f.names],
                    "place": ", ".join(v for v in (f.addresses[0][k] for k in ("line", "city", "postcode", "country")) if v),
                    "number": f.ids[0][1] if f.ids else ""} for f in left + right}
    linked = {r["a"] for r in rows} | {r["b"] for r in rows}
    data = json.dumps({"rows": rows, "firms": firms, "alone": sorted(set(firms) - linked), "study": study},
                      ensure_ascii=False, separators=(",", ":"))
    page = Path(__file__).with_name("page.html").read_text()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page.replace("/*DATA*/null", data.replace("</", "<\\/")))
    print(f"\nwrote {out}")
    return 0
