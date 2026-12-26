# JetBrains tooling used on this project

## PyCharm Community 2025.3 — the IDE's own inspections

PyCharm Community 2025.3 (build PY-253.28294.336) was installed on the Linux machine this
project is developed on and run through its documented command-line inspector:

```
pycharm-2025.3/bin/inspect.sh \
    fearless-room \
    fearless-room/.idea/inspectionProfiles/FearlessRoom.xml \
    <output-dir> -v1 -format json -d fearless-room/pipeline
```

This starts a real PyCharm instance in the background and runs the IDE's inspections, not a
separate linter. The project is a normal PyCharm project: `.idea/` is committed, with the module,
the interpreter binding, the inspection profile (`.idea/inspectionProfiles/FearlessRoom.xml`)
and the project dictionary. The IDE was driven from the command line rather than through its
window, because this project is developed on a headless machine.

### What it found and what changed

First run over `pipeline/` — **24 problems**:

| Inspection | Count | What it was |
|---|---|---|
| PyPep8Inspection | 17 | 15 × E702 (several statements joined by `;`), 2 × E501 (line over 120 chars) |
| SpellCheckingInspection | 6 | domain words (`laning`, `zopen`, `pname`, `tids`) |
| PyUnresolvedReferencesInspection | 1 | `Module 'zstandard' not found` |

Those raw results are kept in `inspection-before/` so the run can be checked.

Fixes:
- every `a += 1; b += 2` line in `pipeline/aggregate.py` and `pipeline/extract.py` split into
  separate statements, and the two long lines wrapped;
- `requirements.txt` added, declaring `zstandard` (the optional dependency used only when
  re-reading the raw GRID feeds) and `pytest`;
- the four domain words added to `.idea/dictionaries/project.xml` rather than renamed, since
  they are the terms the sport uses.

Second run after the fixes, with the IDE caches cleared: **0 problems**. `pytest` still passes.

### Second pass over the front end

The profile was then widened to the IDE's JavaScript, HTML and CSS inspections and run over
`web/`. It reported **no correctness problems** in `app.js`, `index.html` or `style.css` —
only 8 spelling hits on identifiers (`CMIN`, `mmss`, `thead`, `tbody`, `mousedown`, `Segoe`,
`voidgrub`), which went into the project dictionary. Those 8 are kept in
`inspection-before/web-SpellCheckingInspection.json`. The 1,001 further hits on champion names
inside `web/data/aggregates.json` are not in that file: the data folder is excluded from the
module, and only the explicit `-d web` scope of this one run reached it.

## Qodana (secondary)

`qodana.yaml` and `.github/workflows/qodana-fearless-room.yml` run
`jetbrains/qodana-python-community` on every push to the working branch and upload the SARIF
report as a build artifact. It found 12 problems on its first run, which were fixed; a change
made while fixing them introduced 2 more, which were also fixed. It currently reports 0.
