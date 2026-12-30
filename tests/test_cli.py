import json
import re
from pathlib import Path

import pytest

from samefirm.cli import link, load_model, main, read_firms

ROOT = Path(__file__).resolve().parents[1]
A, B = ROOT / "examples/registry-a.csv", ROOT / "examples/registry-b.csv"


def answers():
    return {(r["a"], r["b"]): r for r in link(read_firms(A), read_firms(B), *load_model())}


def test_example_registries_link_as_intended():
    got = answers()
    assert {k: v["answer"] for k, v in got.items()} == {
        ("A1", "B1"): "likely same", ("A2", "B2"): "likely same", ("A3", "B3"): "check", ("A4", "B4"): "likely same",
        ("A5", "B5"): "likely same", ("A7", "B7"): "different number", ("A8", "B9"): "same number"}
    # Two golden stars in different towns share only common words.
    assert not any("A6" in k for k in got)
    assert all(r["evidence"] for r in got.values())


def test_points_explain_the_score():
    import math
    model, _ = load_model()
    for r in answers().values():
        z = model.base + sum(r["points"].values())
        assert 1 / (1 + math.exp(-z)) == pytest.approx(r["score"], abs=0.02)


@pytest.mark.parametrize("text, message", [
    ("name\nVega\n", "missing column id"), ("id,name\n1,\n", "id and name are needed"), ("id,name\n1,Vega\n1,Orion\n", "used twice")])
def test_bad_files_are_errors(text, message, tmp_path, capsys):
    path = tmp_path / "bad.csv"
    path.write_text(text)
    assert main(["link", str(path), str(B)]) == 2
    assert message in capsys.readouterr().err


def test_only_id_and_name_are_needed(tmp_path, capsys):
    path = tmp_path / "small.csv"
    path.write_text("id,name\n1,Lazurit Pribor JSC\n")
    assert main(["link", str(path), str(B), "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [(r["a"], r["b"]) for r in rows] == [("1", "B2")]


def test_demo_is_self_contained_and_shows_the_saved_study(tmp_path, capsys):
    page = tmp_path / "index.html"
    assert main(["demo", "--out", str(page)]) == 0
    text = page.read_text()
    assert not re.search(r"(src|href)=|https?://", text)
    data = json.loads(re.search(r"const D=(\{.*?\}),\$=", text).group(1))
    assert data["study"] == json.loads((ROOT / "study/results.json").read_text())
    assert data["alone"] == ["A6", "B6", "B8"]
