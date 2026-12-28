# Fearless Room

**Live demo: https://fearless-room-yeogreenji.vercel.app**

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

**PyCharm Community 2025.3** (build PY-253.28294.336) is the IDE this project is developed in.
It is a normal PyCharm project: [`.idea/`](.idea) is committed, with the module, the interpreter
binding, the inspection profile and the project dictionary. Because the machine is headless, the
IDE is driven through its documented command-line inspector (`inspect.sh`), which starts a real
PyCharm instance and runs the IDE's own inspections. The first run reported 24 problems across
`pipeline/`; after the fixes, and with the IDE caches cleared, it reports 0. The raw results of
the first run and the full write-up are in [`docs/jetbrains/`](docs/jetbrains/README.md).

**Qodana** — JetBrains' static analysis engine, the same inspections the IntelliJ-platform IDEs
run — gates every push to this project. The workflow is
[`.github/workflows/qodana-fearless-room.yml`](../.github/workflows/qodana-fearless-room.yml);
the config is [`qodana.yaml`](qodana.yaml). It runs the **Qodana Community for Python** linter,
which needs no licence and no Qodana Cloud token.

What it actually changed here: the first run reported 12 issues in `pipeline/aggregate.py` —
nine shadowed names, one PEP 8 naming violation, one unused parameter and one dictionary that
should have been a literal. Commit `ad7095b` fixes all twelve and adds four tests; `b72c93a`
clears the last two that the refactor itself introduced. The run is now clean, and each scan
uploads its SARIF report as a build artifact.

See `docs/AI_WORKFLOW.md` for how the code was written.

## Tests

```bash
pip install pytest && python -m pytest tests -q
```

Four tests build a small synthetic season, so the aggregation step runs without the licensed
GRID data. They pin the two numbers the app puts on screen: hard Fearless (no champion is ever
picked twice inside a series) and the comfort split by game number.

A browser smoke test covers the board itself — that the picker commits the full champion name
rather than the typed prefix, that text matching nothing is dropped instead of stored as a fake
champion, that locking a game burns ten champions, that the side call states its sample, and
that 390px has no horizontal scroll:

```
python3 -m http.server 8778 --directory web &
node tests/ui_smoke.js
```

## License

MIT for the code. GRID data is not included and not covered by this license.
