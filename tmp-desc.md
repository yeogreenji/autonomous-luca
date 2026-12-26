## Inspiration

Fearless draft changes what a coach has to prepare. A champion picked in game 1 is gone for both teams for the rest of the series, so the question stops being "what is the best pick" and becomes "what will still be there in game 4". Scouting tools answer the first question. We built one for the second.

Before writing anything we checked that the format in the data really is hard Fearless. Across all **728 series and 1,697 games** in the GRID starter set (2025-01-15 to 2026-10-13, 43 teams, LCK / LCS / LEC / LTA North / LTA South) there are **zero repeat picks** inside a series, game 5 included. The pipeline re-runs that check every build and the number is printed on the board, so the premise is verified rather than assumed.

## What it does

**Fearless Board.** You pick the two teams and walk through the series. Each slot is a champion search that knows who is in it: typing in Cloud9's top slot ranks champions by the games that player has actually played, marks anything already burned with the game it went in, and shows pro games, win rate and recent games on every row. Champions that player has games on come first, burned ones kept in place among them, because in this format the fact that your best champion is already gone is the thing you need to see, not the thing to sort to the bottom. Three panels answer the three questions a coach asks in the five minutes before a draft:

- **Ban calls, ranked by pool pressure.** In Fearless, a ban is worth more against a player whose
remaining comfort pool is already shallow. Each call names the player, the evidence ("17 pro games, 65% WR, 4 in the last 180 days") and the consequence ("leaves Quid 11 comfort picks for up to 5 games"), and says outright when the pool runs out before the series does.
- **Their likely picks, by role, still available.** Recency-weighted volume × win rate, filtered
by what the series has already burned.
- **Pool health.** How many comfort champions each of the ten players has left, as a bar, with
the named picks underneath.

Two more calls sit beside them: **deny-pick candidates** (champions both same-role players are comfortable on, where taking one both secures it and burns it for them) and a **side call** that compares each team's blue and red record against the data set baseline — and refuses to recommend a side when the sample is under 20 games or the gap is under 8 points, because a coach should not trade draft priority for noise.

**Opponent Scout.** Priority picks, phase-1 bans they make and bans made against them, player pools, early-objective rates against the league average, and what they reach for in game 3+.

**League Insights.** The three measurements the board rests on, with their sample sizes.

## What the data says

| | G1 | G2 | G3 | G4 | G5 |
|---|---|---|---|---|---|
| Games | 594 | 470 | 260 | 66 | 24 |
| Picks on a champion the player has never played | 17.2% | 16.7% | 20.6% | 22.1% | 26.2% |
| Picks that are comfort picks (3+ prior pro games) | 55.4% | 56.0% | 51.1% | 50.0% | 41.7% |
| Win rate of the team with more comfort picks | 59.3% (n=430) | 56.8% (n=345) | 54.5% (n=187) | 53.1% (n=49) | 76.2% (n=21) |

Pools do run dry: by game 5 a quarter of all picks are champions that player has never played in this data set. The comfort edge is real but it *decays* — 59% in game 1 down to 55% in game 3 — which is the opposite of the intuition that familiar champions matter more when the pool is thin. The game 5 figure looks dramatic and we label it as what it is: 21 games, not enough. Every number on the site carries its n for the same reason.

## How we built it

`pipeline/extract.py` streams the GRID series files and reduces each game to one row: picks and bans in order, with rollbacks and re-picks resolved, plus laning positions sampled between 90 and 420 seconds of game clock. Roles are inferred from those positions rather than from metadata — top is the player furthest along the y−x diagonal, the bot pair is furthest the other way, the support is the World Atlas buyer in that pair, the jungler is whichever of the remaining two roams more.

`pipeline/aggregate.py` turns those rows into `web/data/aggregates.json`. The important property is that **nothing looks ahead**: a player's "comfort" on a champion at game N counts only games before that game's date, so the win rates on the Insights tab are the ones a coach could have had at the time, not hindsight. Four tests cover this, including one that plants a repeat pick to prove the Fearless check can fail.

The site is plain HTML, CSS and JavaScript — no framework, no build step — reading one JSON file. It opens on a phone without horizontal scroll; the champion picker becomes a bottom sheet under 640 px.

Two test suites run against it. `tests/test_aggregate.py` covers the aggregation, including a test that plants a repeat pick to prove the Fearless check can fail. `tests/ui_smoke.js` drives the real page in Chromium through seven checks — Enter commits a full champion name, blur resolves an unambiguous prefix, text matching nothing is dropped rather than invented, locking game 1 burns ten champions, the side call renders with its samples, no horizontal scroll at 390 px, no console errors. The last of those caught a real bug: pressing Enter detached the input while the browser still had a `change` event queued for it, and the half-typed text was written back as a champion nobody could ever pick.

Only aggregates are published. The raw feeds and per-game extracts stay out of the repository.

## Built with JetBrains

**PyCharm Community 2025.3** (build PY-253.28294.336) is the IDE for this project. `.idea/` is in the repository: the module, the interpreter binding, the inspection profile and the project dictionary. The machine this was developed on is headless, so rather than the IDE window we used PyCharm's documented command-line inspector, which starts a real PyCharm instance and runs the IDE's own inspections:

```
inspect.sh fearless-room .idea/inspectionProfiles/FearlessRoom.xml out -format json
```

The first run over `pipeline/` reported **24 problems**. One was a real defect: an unresolved `zstandard` import, which meant the pipeline could not be re-run from a clean checkout — there was no `requirements.txt`. The other 23 were style and spelling: 15 E702 (statements joined with semicolons), 2 E501, and 6 domain words the dictionary did not know. We added the dependency file, split the statements, wrapped the lines, and put the domain terms in the project dictionary rather than renaming them. With the caches cleared the second run reports **0**. The profile was then widened to the JavaScript, HTML and CSS inspections for `web/`: no correctness findings, 8 identifier spellings. The raw first-run results are committed in `docs/jetbrains/inspection-before/` so the run can be checked rather than taken on trust.

**Qodana** runs alongside it in CI as a second opinion: `jetbrains/qodana-python-community` on every push, SARIF uploaded as a build artifact. It reports 0 now. We list it second on purpose — the IDE is what the rules name, and Qodana is not on that list.

## What's next

Role inference is currently unvalidated against a labelled set — we can state the method but not its accuracy, and that is the first thing we would measure. Beyond that: patch-aware comfort (weighting recent patches higher), and a coach-facing note field so prep from one series carries into the next.