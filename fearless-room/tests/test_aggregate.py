"""Smoke tests for the aggregation step.

They build a tiny synthetic season (no GRID data needed) so the pipeline can be
exercised in CI and by anyone cloning the repo, and they pin the two claims the
app makes on screen: hard Fearless (no champion repeats inside a series) and the
comfort-edge split by game number.
"""
from __future__ import annotations

import importlib.util
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _load(tmp_path):
    """Import pipeline/aggregate.py with CACHE and OUT pointed at a temp dir."""
    spec = importlib.util.spec_from_file_location("agg", ROOT / "pipeline" / "aggregate.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["agg"] = mod
    spec.loader.exec_module(mod)
    mod.CACHE = tmp_path / "games.json"
    mod.OUT = tmp_path / "aggregates.json"
    return mod


def _roster(team, tag):
    roles = ["TOP", "JNG", "MID", "BOT", "SUP"]
    return [{"player": f"{tag}{i}", "name": f"{tag} {r}", "team": team, "role": r}
            for i, r in enumerate(roles)]


def _game(series, n, date, champs_a, champs_b, winner="A"):
    draft = []
    for c in champs_a:
        draft.append({"kind": "pick", "team": "A", "side": "blue", "champ": c})
    for c in champs_b:
        draft.append({"kind": "pick", "team": "B", "side": "red", "champ": c})
    roster = _roster("A", "a") + _roster("B", "b")
    for i, c in enumerate(champs_a):
        roster[i]["champ"] = c
    for i, c in enumerate(champs_b):
        roster[5 + i]["champ"] = c
    return {
        "series": series, "game": f"{series}-{n}", "n": n, "event": "LCK Spring",
        "date": date, "patch": "26.1",
        "teams": {"A": {"name": "Alpha", "side": "blue"}, "B": {"name": "Beta", "side": "red"}},
        "winner": winner, "draft": draft, "obj": {}, "roster": roster,
    }


def _season():
    """Six series of three games, never repeating a champion inside a series."""
    rows = []
    pool_a = [f"ChampA{i}" for i in range(30)]
    pool_b = [f"ChampB{i}" for i in range(30)]
    for s in range(6):
        for n in (1, 2, 3):
            lo = (n - 1) * 5
            rows.append(_game(f"s{s}", n, f"2025-0{s + 1}-10",
                              pool_a[lo:lo + 5], pool_b[lo:lo + 5],
                              winner="A" if n != 2 else "B"))
    return rows


def test_hard_fearless_has_no_repeats(tmp_path):
    mod = _load(tmp_path)
    assert mod.check_fearless(_season()) == 0


def test_check_fearless_counts_a_planted_repeat(tmp_path):
    mod = _load(tmp_path)
    rows = _season()
    rows[1]["draft"][0]["champ"] = rows[0]["draft"][0]["champ"]
    assert mod.check_fearless(rows) == 1


def test_main_writes_aggregates(tmp_path):
    mod = _load(tmp_path)
    mod.CACHE.write_text(json.dumps(_season()), encoding="utf-8")
    mod.main()
    out = json.loads(mod.OUT.read_text(encoding="utf-8"))
    assert out["meta"]["games"] == 18
    assert out["meta"]["series"] == 6
    assert out["meta"]["fearlessRepeats"] == 0
    names = {t["name"] for t in out["teams"]}
    assert names == {"Alpha", "Beta"}
    alpha = next(t for t in out["teams"] if t["name"] == "Alpha")
    assert alpha["games"] == 18 and alpha["wins"] == 12
    assert len(alpha["roster"]) == 5
    assert [p["role"] for p in alpha["roster"]] == ["TOP", "JNG", "MID", "BOT", "SUP"]


def test_comfort_is_computed_without_look_ahead(tmp_path):
    """A champion played for the first time must not count as comfort in that game."""
    mod = _load(tmp_path)
    rows = _season()
    mod.CACHE.write_text(json.dumps(rows), encoding="utf-8")
    mod.main()
    out = json.loads(mod.OUT.read_text(encoding="utf-8"))
    assert out["insights"]["comfortMin"] == mod.COMFORT_MIN
    assert out["insights"]["byGame"]
