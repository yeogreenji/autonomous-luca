# Fearless Room

Draft prep for League of Legends **Fearless** series (Category 2: LoL Macro Scouting & Draft Management).

A coach picks an opponent and gets, in seconds:

- **Fearless Board** - a Bo5 board that tracks burned champions across games, ranks **ban calls by pool pressure**
  (how much of a player's remaining comfort pool a ban removes, amplified when the pool is already shallow),
  predicts the opponent's likely picks per role from what is still available, shows **pool health** for both teams,
  and lists **deny-pick** candidates (comfort champions both same-role players share). Every call shows its sample size.
- **Opponent Scout** - record, side split, G1-2 vs G3+ form, first-pick tendencies, phase-1 bans, player pools,
  early-objective first-to rates and timings vs league, and what they fall back to in Game 3+.
- **League Insights** - how Fearless changes drafting across 1,697 pro games: the comfort-edge win rate by game number and
  the share of never-before-played champions rising from 17% (G1) to 26% (G5).

## Run it

```bash
# 1. Get the official data NEXT TO this repo (never inside it)
git clone --filter=blob:none --sparse https://github.com/cloud9esports/stl-hackathon-2026-grid-starter.git
cd stl-hackathon-2026-grid-starter && git sparse-checkout set --no-cone meta /lol/ && cd ..

# 2. Build the aggregates (Python 3.14+, or `pip install zstandard` on 3.13 and older)
cd fearless-room
STL_DATA_DIR=../stl-hackathon-2026-grid-starter python pipeline/extract.py   # ~1 min, writes .cache/ (git-ignored)
python pipeline/aggregate.py                                                  # writes web/data/aggregates.json

# 3. Serve the app
python -m http.server 8000 -d web   # open http://localhost:8000
```

No framework and no build step: the app is three static files plus one aggregates JSON.

## How it works

| Step | File | What it does |
|---|---|---|
| Extract | `pipeline/extract.py` | Streams each GRID LoL series feed, records draft actions in order (handles `!` rollbacks), first blood / grub / dragon / herald / tower / baron with game clock, and each player's laning position (90-420 s) to infer roles. Output stays in `.cache/` (git-ignored). |
| Aggregate | `pipeline/aggregate.py` | Builds team, player and champion **aggregates** only (counts, rates). Comfort is computed chronologically from games *before* each match, so the insights have no look-ahead. Also verifies hard Fearless on every series (0 repeat picks). |
| App | `web/` | Vanilla JS. Series state is kept in the browser's localStorage. |

Data rules: the GRID data is licensed for this hackathon only. This repo never contains feeds, `meta/` copies or
per-game extracts; `web/data/aggregates.json` holds aggregate results only.

## Built with JetBrains

See `docs/AI_WORKFLOW.md`. (Fill in the IDE / JetBrains Air / Junie steps you actually used.)

## License

MIT for the code. GRID data is not included and not covered by this license.
