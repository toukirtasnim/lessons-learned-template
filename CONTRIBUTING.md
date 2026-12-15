# Contributing

Thanks for helping improve this lessons learned template.

## Before you open an issue

- Run the demo: `sh examples/demo.sh` — the clean log should say READY
  and the broken log should say NOT READY.
- Run the tests: `python3 -m unittest discover -s tests -v`
- Search existing issues for the same problem.

## Pull requests

- Keep the validator Python standard library only — no new dependencies.
- Keep the rules identical everywhere they are stated: README, `--help`,
  the Excel Instructions sheet, and `docs/lessons-learned-workshop.md`.
  A rule changed in one place and not the others will be sent back.
- Add or update a test for every rule change; all tests must pass.
- Use fictional example data only. No real project, company, or person
  names, and no secrets of any kind.
- Keep the Excel workbook and the CSV example in sync: the Lessons Log
  worked example must match `examples/clean-lessons.csv` row for row.

## What fits this repo

One job: a lessons learned log whose lessons get applied instead of
filed and forgotten. Meeting-note mining, sentiment analysis, and
portfolio roll-ups are out of scope — see "What it does NOT do" in the
README.
