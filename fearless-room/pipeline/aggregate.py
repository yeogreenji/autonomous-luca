"""Step 2 - turn the local per-game cache into TEAM-LEVEL AGGREGATES for the web app.

Output: web/data/aggregates.json. It contains only counts, rates and sums per team,
player and champion (no per-game rows, no event feeds), which the GRID starter README
lists as fine to commit ("aggregate results are fine to commit").

Usage: python pipeline/aggregate.py   (after pipeline/extract.py)
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache" / "games.json"
OUT = ROOT / "web" / "data" / "aggregates.json"

COMFORT_MIN = 3          # a player's champion counts as "comfort" after this many prior games on it
RECENT_DAYS = 180        # "recent" window for recency-weighted tendencies
INSIGHT_FROM = "2025-04-01"  # skip the first months for comfort insights (no history yet)
OBJ_KEYS = ["firstBlood", "firstGrub", "firstDragon", "firstHerald", "firstTower", "firstBaron"]


def league_of(event: str) -> str:
    for k in ("LCK", "LEC", "LCS", "LTA North", "LTA South", "LTA Cross"):
        if event.startswith(k):
            return {"LTA Cross": "LTA"}.get(k, k)
    return "Other"


def main() -> None:
    rows = json.loads(CACHE.read_text(encoding="utf-8"))
    rows.sort(key=lambda row: (row["date"], row["series"], row["n"]))
    last_date = dt.date.fromisoformat(rows[-1]["date"])
    recent_cut = (last_date - dt.timedelta(days=RECENT_DAYS)).isoformat()

    # ---------- modal role per player ----------
    role_votes: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    pname: dict[str, str] = {}
    for r in rows:
        for p in r["roster"]:
            pname[p["player"]] = p["name"].strip()
            if p.get("role"):
                role_votes[p["player"]][p["role"]] += 1
    role = {pid: c.most_common(1)[0][0] for pid, c in role_votes.items()}

    # ---------- per team / per player accumulators ----------
    teams_acc: dict[str, dict] = {}

    def team(team_id, name):
        acc = teams_acc.get(team_id)
        if not acc:
            acc = teams_acc[team_id] = {
                "id": team_id, "name": name, "leagues": collections.Counter(), "games": 0, "wins": 0,
                "series": set(), "lastDate": "", "lastSeries": "",
                "side": {"blue": [0, 0], "red": [0, 0]},
                "byGame": collections.defaultdict(lambda: [0, 0]),
                "picks": collections.defaultdict(lambda: [0, 0, 0]),       # n, wins, recent n
                "pickByGame": collections.defaultdict(collections.Counter),
                "firstPick": collections.Counter(),                          # their 1st pick when they own pick 1
                "bans": collections.defaultdict(lambda: [0, 0, 0]),         # n, phase-1 n, recent n
                "bansVs": collections.Counter(),                             # what opponents ban vs them (phase 1)
                "obj": {key: [0, 0, 0] for key in OBJ_KEYS},                 # taken, games, sum seconds when taken
                "lastRoster": {},
            }
        acc["name"] = name  # keep latest broadcast name
        return acc

    pool: dict[str, dict] = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0, 0]))
    history: dict[tuple, int] = collections.Counter()  # (player, champ) -> prior games (chronological)

    # insights
    by_n = collections.defaultdict(lambda: {"games": 0, "picks": 0, "newPicks": 0, "comfortPicks": 0,
                                            "edgeGames": 0, "edgeWins": 0, "blueWins": 0})
    # league -> n -> [edge games, edge wins]
    by_n_league = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))

    for r in rows:
        tids = list(r["teams"].keys())
        lg = league_of(r["event"])
        recent = r["date"] >= recent_cut
        # draft order: phase-1 bans = first 6 bans
        ban_i = 0
        first_pick_done = False
        for a in r["draft"]:
            tid = a["team"]
            if tid not in r["teams"]:
                continue
            t = team(tid, r["teams"][tid]["name"])
            opp = [x for x in tids if x != tid][0]
            if a["kind"] == "ban":
                ban_i += 1
                b = t["bans"][a["champ"]]
                b[0] += 1
                b[2] += recent
                if ban_i <= 6:
                    b[1] += 1
                    team(opp, r["teams"][opp]["name"])["bansVs"][a["champ"]] += 1
            else:
                if not first_pick_done:
                    t["firstPick"][a["champ"]] += 1
                    first_pick_done = True
                won = r["winner"] == tid
                p = t["picks"][a["champ"]]
                p[0] += 1
                p[1] += won
                p[2] += recent
                t["pickByGame"][str(r["n"])][a["champ"]] += 1

        comfort = {}
        for tid in tids:
            t = team(tid, r["teams"][tid]["name"])
            won = r["winner"] == tid
            side = r["teams"][tid]["side"]
            t["leagues"][lg] += 1
            t["games"] += 1
            t["wins"] += won
            t["series"].add(r["series"])
            if r["date"] >= t["lastDate"]:
                if r["series"] != t["lastSeries"]:
                    t["lastRoster"] = {}
                t["lastDate"], t["lastSeries"] = r["date"], r["series"]
                for p in r["roster"]:
                    if p["team"] == tid:
                        t["lastRoster"][p["player"]] = 1
            if side in t["side"]:
                t["side"][side][0] += 1
                t["side"][side][1] += won
            bg = t["byGame"][str(r["n"])]
            bg[0] += 1
            bg[1] += won
            for k in OBJ_KEYS:
                o = r["obj"].get(k)
                if o:
                    t["obj"][k][1] += 1
                    if o["team"] == tid:
                        t["obj"][k][0] += 1
                        t["obj"][k][2] += o["t"] or 0
            # comfort / novelty (computed with history BEFORE this game -> no leakage)
            c = n_new = 0
            for p in r["roster"]:
                if p["team"] != tid:
                    continue
                prior = history[(p["player"], p["champ"])]
                c += prior >= COMFORT_MIN
                n_new += prior == 0
                if r["date"] >= INSIGHT_FROM:
                    by_n[r["n"]]["picks"] += 1
                    by_n[r["n"]]["newPicks"] += prior == 0
                    by_n[r["n"]]["comfortPicks"] += prior >= COMFORT_MIN
            comfort[tid] = c
        if r["date"] >= INSIGHT_FROM:
            s = by_n[r["n"]]
            s["games"] += 1
            blue = [x for x in tids if r["teams"][x]["side"] == "blue"]
            s["blueWins"] += bool(blue) and r["winner"] == blue[0]
            a, b = tids
            if comfort[a] != comfort[b]:
                more = a if comfort[a] > comfort[b] else b
                s["edgeGames"] += 1
                s["edgeWins"] += r["winner"] == more
                e = by_n_league[lg][str(r["n"])]
                e[0] += 1
                e[1] += r["winner"] == more
        # update history + player pools AFTER the game
        for p in r["roster"]:
            history[(p["player"], p["champ"])] += 1
            pp = pool[p["player"]][p["champ"]]
            pp[0] += 1
            pp[1] += r["winner"] == p["team"]
            pp[2] += recent

    # ---------- serialise ----------
    def top(d, n=40):
        items = sorted(d.items(), key=lambda kv: -(kv[1][0] if isinstance(kv[1], list) else kv[1]))
        return dict(items[:n])

    teams_out = []
    for tm in teams_acc.values():
        if tm["games"] < 6:
            continue
        roster = []
        for pid in tm["lastRoster"]:
            pl = pool[pid]
            roster.append({
                "id": pid, "name": pname.get(pid, pid), "role": role.get(pid, "?"),
                "pool": dict(sorted(pl.items(), key=lambda kv: -kv[1][0])[:25]),
            })
        order = {"TOP": 0, "JNG": 1, "MID": 2, "BOT": 3, "SUP": 4}
        roster.sort(key=lambda member: order.get(member["role"], 9))
        teams_out.append({
            "id": tm["id"], "name": tm["name"], "league": tm["leagues"].most_common(1)[0][0],
            "games": tm["games"], "wins": tm["wins"], "series": len(tm["series"]), "lastDate": tm["lastDate"],
            "side": tm["side"], "byGame": dict(tm["byGame"]),
            "picks": top(tm["picks"], n=60),
            "pickByGame": {game_no: dict(c.most_common(15))
                           for game_no, c in tm["pickByGame"].items()},
            "firstPick": dict(tm["firstPick"].most_common(10)),
            "bans": top(tm["bans"], n=30), "bansVs": dict(tm["bansVs"].most_common(15)),
            "obj": tm["obj"], "roster": roster,
        })
    teams_out.sort(key=lambda entry: (entry["league"], entry["name"]))

    insights = {
        "comfortMin": COMFORT_MIN, "from": INSIGHT_FROM,
        "byGame": {str(game_no): v for game_no, v in sorted(by_n.items())},
        "edgeByLeague": {lg: dict(v) for lg, v in by_n_league.items()},
    }
    meta = {"games": len(rows), "series": len({r["series"] for r in rows}), "first": rows[0]["date"],
            "last": rows[-1]["date"], "recentDays": RECENT_DAYS,
            "fearlessRepeats": check_fearless(rows),  # no champion is ever picked twice in a series
            "champions": sorted({a["champ"] for r in rows for a in r["draft"] if a.get("champ")}),
            "leagueObj": league_obj(rows),
            "source": "GRID esports data (Sky's The Limit 2026 starter). Aggregates only."}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"meta": meta, "insights": insights, "teams": teams_out}, separators=(",", ":")),
                   encoding="utf-8")
    print(f"teams: {len(teams_out)}  -> {OUT}  ({OUT.stat().st_size//1024} KB)")


def league_obj(rows) -> dict:
    """League-wide average time (s) each objective is first taken - for 'vs league' context."""
    acc = {k: [0, 0] for k in OBJ_KEYS}
    for r in rows:
        for k in OBJ_KEYS:
            o = r["obj"].get(k)
            if o and o.get("t"):
                acc[k][0] += o["t"]
                acc[k][1] += 1
    return {k: round(v[0] / v[1]) if v[1] else None for k, v in acc.items()}


def check_fearless(rows) -> int:
    seen: dict[str, set] = collections.defaultdict(set)
    repeats = 0
    for r in sorted(rows, key=lambda row: (row["series"], row["n"])):
        picks = {a["champ"] for a in r["draft"] if a["kind"] == "pick"}
        repeats += len(picks & seen[r["series"]])
        seen[r["series"]] |= picks
    return repeats


if __name__ == "__main__":
    main()
