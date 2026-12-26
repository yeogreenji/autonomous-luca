# How this was built: a JetBrains IDE in a headless loop

This is the write-up for the bonus prize. It is an account of what actually happened, including
the parts that did not work.

## The constraint that shaped everything

The machine this project was built on has no display. That is not a stylistic choice — it is a
cloud container with a shell and nothing else. So the usual hackathon story ("I opened the IDE
and the agent and I worked side by side") was not available. The question became: can a JetBrains
IDE still be the thing that checks your work when nobody can look at its window?

The answer is yes, and the route is `bin/inspect.sh`, PyCharm's documented command-line
inspector. It is not a separate linter that happens to ship with the IDE. It starts a real
PyCharm instance, loads the project model from `.idea/`, and runs the IDE's own inspections —
the same ones that underline code in the editor — then writes one JSON file per inspection.

```
pycharm-2025.3/bin/inspect.sh fearless-room .idea/inspectionProfiles/FearlessRoom.xml out -format json
```

Because the project model is what it reads, `.idea/` stopped being a folder you gitignore and
became part of the source: the module, the interpreter binding, the inspection profile, the
project dictionary. All four are committed. Anyone can re-run the command and get our numbers.

## What it caught

The first run over `pipeline/` reported 24 problems.

Twenty-three were style and spelling: 15 statements joined with semicolons, 2 lines over 120
characters, 6 domain words (`laning`, `zopen`, `voidgrub` …) the dictionary did not know. Those
are worth fixing but nobody should call them defects. We split the statements, wrapped the
lines, and put the domain terms in the project dictionary rather than renaming real concepts to
please a spell checker.

The twenty-fourth was a real defect. `PyUnresolvedReferencesInspection` flagged an unresolved
`zstandard` import — and it was right, in a way a linter run on a developer's own machine would
not have been. The package was installed in our environment, so everything ran; what was missing
was any declaration that it is needed. There was no `requirements.txt`. The pipeline could not
be re-run from a clean checkout, and we would not have found that out until a judge tried.

With the caches cleared, the second run reports 0. The profile was then widened to the
JavaScript, HTML and CSS inspections for `web/`: no correctness findings, 8 identifier spellings.

The raw first-run JSON is committed at `docs/jetbrains/inspection-before/`.

## Three things that cost us time

**The config directory is `PyCharm2025.3`, not `PyCharmCE2025.3`.** We wrote the SDK definition
into the wrong path and the first real run came back with exactly two findings, both
`PyInterpreterInspection: No Python interpreter configured`. Everything else had silently
degraded. The lesson generalises: when a headless inspection returns almost nothing, suspect the
project model before you congratulate yourself.

**Caches survive your fixes.** After we had removed every semicolon — verified with `grep` — the
next run reported the same 17 findings at the same line numbers. `rm -rf ~/.cache/JetBrains/PyCharm2025.3`
between runs, or you will be debugging code that is already correct.

**Scope overrides your module excludes.** Passing `-d web` ignored the module's `excludeFolder`
and spell-checked 192 KB of champion names inside the aggregates JSON: 1,001 findings, none of
them real.

## What the agent did, and what it did not

Claude (via Claude Code) wrote most of the code and ran every command. The division of labour
that worked:

- **The agent is good at reading a feed you have never seen.** GRID's LoL data has an empty
  `roles` field. The agent sampled a series, found that player positions are recoverable from
  the state frames, and proposed inferring roles from average laning position between 90 and
  420 seconds. That is the kind of proposal that is cheap to make and expensive to validate.
- **The IDE is good at telling the agent it is wrong.** The missing dependency is the clearest
  case: the agent had no way to notice, because its environment already had the package.
- **The agent is bad at knowing when it is impressed with itself.** The first cut of the demo
  video asserted "twenty champions gone by game three" over a panel reading "0 champions". It
  took an independent reviewer that had never seen the project to catch it.

## Honest accounting

We did not use Junie and we did not use JetBrains Air. Air's CLI requires a JetBrains Account
with an active AI subscription and opens a browser to sign in, neither of which a headless
container can do. We checked, found the cost, and said no rather than claiming a tool we never
ran.

No PyCharm window was ever opened in this project. We state that in the submission too.

## Numbers

- Pipeline over 745 series feeds: about 1 minute.
- `inspect.sh` over `pipeline/`: about 90 seconds per run, including starting the IDE.
- IDE findings: 24 → 0 on `pipeline/`, then 8 spellings and 0 correctness findings on `web/`.
- Bugs the IDE could not have caught, found by a Playwright UI test we wrote afterwards: 2.
