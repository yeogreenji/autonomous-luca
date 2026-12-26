"""Step 1 - extract per-game draft + early-objective facts from GRID LoL feeds.

Reads the licensed GRID data from a local clone (STL_DATA_DIR) and writes a LOCAL,
git-ignored cache (.cache/games.json). Nothing produced here may be committed:
it is a derived extract of the licensed data. Step 2 (aggregate.py) turns it into
team-level aggregates, which are safe to ship with the web app.

Usage:
    pip install zstandard            # Python <= 3.13
    STL_DATA_DIR=../stl-hackathon-2026-grid-starter python pipeline/extract.py
"""
from __future__ import annotations

import csv
import json
import os
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

try:  # Python 3.14+
    from compression import zstd as _z  # type: ignore

    def zopen(p):
        return _z.open(p, "rt", encoding="utf-8")
except ImportError:  # pragma: no cover
    import zstandard

    def zopen(p):
        return zstandard.open(p, "rt", encoding="utf-8")

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = pathlib.Path(os.environ.get("STL_DATA_DIR", ROOT.parent / "stl-hackathon-2026-grid-starter"))
CACHE = ROOT / ".cache"

OBJECTIVES = {
    "player-killed-player": "firstBlood",
    "player-completed-slayDragon": "firstDragon",
    "player-completed-slayVoidGrub": "firstGrub",
    "player-completed-slayRiftHerald": "firstHerald",
    "player-destroyed-tower": "firstTower",
    "player-completed-slayBaron": "firstBaron",
}
# every drake variant counts toward "firstDragon"
DRAKES = ("Dragon", "Drake")


def _game_of(ev):
    games = (ev.get("seriesState") or {}).get("games") or []
    if not games:
        return None
    for g in reversed(games):
        if "draftActions" in g:
            return g
    return games[-1]


SUPPORT_ITEM_ID = "8ab7ac32"  # World Atlas (support starter); GRID leaves it unnamed
SUPPORT_ITEMS = {"World Atlas", "Runic Compass", "Bounty of Worlds"}
LANE_WINDOW = (90, 420)  # seconds of game clock used to read laning positions


def _new():
    return {"draft": [], "obj": {}, "pos": {}, "sup": []}


def _track_positions(out, g):
    c = (g.get("clock") or {}).get("currentSeconds")
    if c is None or not (LANE_WINDOW[0] <= c <= LANE_WINDOW[1]):
        return
    rec = None
    for team in g.get("teams") or []:
        for p in team.get("players") or []:
            pos = p.get("position")
            if not pos:
                continue
            rec = rec or out.setdefault(g["id"], _new())
            x, y = pos["x"], pos["y"]
            a = rec["pos"].setdefault(p["id"], [0, 0.0, 0.0, 0.0, 0.0])
            d = x - y
            a[0] += 1
            a[1] += x
            a[2] += y
            a[3] += d
            a[4] += d * d


def assign_roles(players, pos, sup_buyers):
    """players: roster rows of ONE team. Returns {player_id: role} from laning positions.
    top = most top-lane (y-x largest), bot pair = most bot-lane (x-y largest),
    support = World Atlas buyer in the bot pair, jungle = larger spread of the remaining two."""
    stats = {}
    for p in players:
        a = pos.get(p["player"])
        if not a or a[0] < 5:
            return {}
        n = a[0]
        mean_d = a[3] / n
        var_d = a[4] / n - mean_d ** 2
        stats[p["player"]] = (mean_d, var_d)
    if len(stats) != 5:
        return {}
    order = sorted(stats, key=lambda k: stats[k][0])  # most negative (x-y) => top lane
    top = order[0]
    bot_pair = order[-2:]
    sup = [b for b in bot_pair if b in sup_buyers]
    sup = sup[0] if len(sup) == 1 else min(bot_pair, key=lambda k: stats[k][0])
    adc = bot_pair[0] if bot_pair[1] == sup else bot_pair[1]
    rest = [k for k in order[1:3]]
    jg = max(rest, key=lambda k: stats[k][1])
    mid = rest[0] if rest[1] == jg else rest[1]
    return {top: "TOP", jg: "JNG", mid: "MID", adc: "BOT", sup: "SUP"}


def parse_series(path: str) -> dict:
    """Return {game_id: {draft:[...], obj:{...}}} for one series file."""
    out: dict[str, dict] = {}
    rolled_back: set[str] = set()
    with zopen(path) as f:
        for line in f:
            env = json.loads(line)
            for ev in env["events"]:
                t = ev["type"]
                if t == "series-!started-game":
                    tid = (ev.get("target") or {}).get("id")
                    if tid:
                        rolled_back.add(tid)
                    continue
                g0 = _game_of(ev)
                if g0 is not None:
                    _track_positions(out, g0)
                if t == "player-purchased-item":
                    tgt = ev["target"]
                    nm = (tgt.get("state") or {}).get("name") or (tgt.get("stateDelta") or {}).get("name") or ""
                    if g0 is not None and (tgt.get("id", "").startswith(SUPPORT_ITEM_ID) or nm in SUPPORT_ITEMS):
                        out.setdefault(g0["id"], _new())["sup"].append(ev["actor"]["id"])
                    continue
                is_draft = t in ("team-banned-character", "team-picked-character")
                is_undo = t in ("team-!banned-character", "team-!picked-character")
                obj_key = OBJECTIVES.get(t)
                if t.startswith("player-completed-slay") and t.endswith(DRAKES):
                    obj_key = "firstDragon"
                if not (is_draft or is_undo or obj_key):
                    continue
                g = _game_of(ev)
                if not g:
                    continue
                rec = out.setdefault(g["id"], _new())
                if is_draft or is_undo:
                    team = ev["actor"]["id"]
                    tgt = ev["target"]
                    name = (tgt.get("state") or {}).get("name") or (tgt.get("stateDelta") or {}).get("name")
                    kind = "ban" if "banned" in t else "pick"
                    if is_undo:
                        for i in range(len(rec["draft"]) - 1, -1, -1):
                            a = rec["draft"][i]
                            if a["team"] == team and a["champ"] == name and a["kind"] == kind:
                                rec["draft"].pop(i)
                                break
                    else:
                        side = (ev["actor"].get("state") or {}).get("side")
                        rec["draft"].append({"kind": kind, "team": team, "side": side, "champ": name})
                elif obj_key not in rec["obj"]:
                    st = ev["actor"].get("state") or {}
                    team = st.get("teamId")
                    secs = ((g.get("clock") or {}).get("currentSeconds"))
                    if team:
                        rec["obj"][obj_key] = {"team": str(team), "t": secs}
    for gid in rolled_back:
        out.pop(gid, None)
    return out


def main() -> None:
    if not (DATA / "lol" / "series.csv").exists():
        sys.exit(f"GRID data not found at {DATA}. Set STL_DATA_DIR to your clone of stl-hackathon-2026-grid-starter.")
    series = {r["series_id"]: r for r in csv.DictReader(open(DATA / "lol" / "series.csv", encoding="utf-8"))}
    games = [r for r in csv.DictReader(open(DATA / "meta" / "games.csv", encoding="utf-8")) if r["title"] == "lol"]
    rosters: dict[str, list] = {}
    for r in csv.DictReader(open(DATA / "meta" / "rosters.csv", encoding="utf-8")):
        if r["title"] == "lol" and r["participation_status"] == "active":
            rosters.setdefault(r["game_id"], []).append(
                {"team": r["team_id"], "player": r["player_id"], "name": r["player_name"], "champ": r["character_name"]}
            )

    files = sorted({str(DATA / s["file"]) for s in series.values()})
    parsed: dict[str, dict] = {}
    with ProcessPoolExecutor() as ex:
        for res in ex.map(parse_series, files, chunksize=8):
            parsed.update(res)

    rows = []
    for g in games:
        if g["session_valid"] != "True" or g["finished"] != "True" or not g["winner_team_id"]:
            continue
        s = series.get(g["series_id"], {})
        p = parsed.get(g["game_id"], _new())
        roster = rosters.get(g["game_id"], [])
        for tid in (g["team1_id"], g["team2_id"]):
            tp = [x for x in roster if x["team"] == tid]
            roles = assign_roles(tp, p["pos"], set(p["sup"]))
            for x in tp:
                x["role"] = roles.get(x["player"])
        rows.append({
            "series": g["series_id"], "game": g["game_id"], "n": int(g["game_number"]),
            "event": s.get("event", ""), "date": g["started_at"][:10], "patch": g["patch"],
            "teams": {g["team1_id"]: {"name": g["team1_name"], "side": g["team1_side"]},
                      g["team2_id"]: {"name": g["team2_name"], "side": g["team2_side"]}},
            "winner": g["winner_team_id"],
            "draft": p["draft"], "obj": p["obj"],
            "roster": roster,
        })
    CACHE.mkdir(exist_ok=True)
    (CACHE / "games.json").write_text(json.dumps(rows), encoding="utf-8")
    with_draft = sum(1 for r in rows if len(r["draft"]) >= 10)
    print(f"games: {len(rows)}  with full draft: {with_draft}  -> {CACHE/'games.json'} (local only, git-ignored)")


if __name__ == "__main__":
    main()
