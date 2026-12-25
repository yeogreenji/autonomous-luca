# AI-Powered Workflow Story (draft for the bonus prize)

> Draft. Replace the bracketed parts with what actually happened in your JetBrains IDE before submitting.
> Only claim tools you really used.

## Setup
- IDE: [PyCharm / WebStorm] with **JetBrains Air**, directing a coding agent ([Claude / Junie]).
- Data: official GRID starter repo, cloned next to the project and read through `STL_DATA_DIR`.

## Where the agent saved the most time
1. **Schema discovery** - the agent read `AGENTS.md`, sampled one Cloud9 Kia series, and found that the feed carries
   ordered `team-banned-character` / `team-picked-character` events, so pick/ban *order* is recoverable.
2. **Role inference without a role field** - GRID's `roles` field is empty for LoL. The agent proposed reading each
   player's average laning position between 90 and 420 seconds (top lane = y-x high, bot lane = x-y high, jungle =
   highest positional spread, support = World Atlas buyer). Modal role per player matched known rosters
   (e.g. Thanatos TOP 133/142, Blaber JNG 134/142).
3. **Verifying the rule before modelling it** - instead of assuming, the agent checked all 728 series: 0 repeated picks,
   including Game 5, so the board models hard Fearless.
4. **No-leakage insight** - comfort is counted only from games before each match, so the "comfort edge" numbers are honest.
5. **Licence guard** - the agent split the pipeline into a local extract (`.cache/`, git-ignored) and an aggregates-only
   output, following the starter repo's data rules.

## What I (the human) decided
- [Which category and why, which coach questions mattered, what to cut, reviewing every diff in Air before accepting.]

## Numbers
- Pipeline over 745 series feeds: ~1 minute on a laptop.
- [Time from first prompt to working board: X hours.]
