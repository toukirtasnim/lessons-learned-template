# Lessons learned workshop — 45 minutes from workshop to applied actions

A facilitation script for running a lessons learned session with this
template. You need the Excel workbook on a shared screen, the project
timeline, and the people who did the work. The goal is not a list of
observations; it is actions with owners and dates that land somewhere
named.

## Before the session (10 minutes, facilitator only)

- Open `lessons-learned-template.xlsx` and read the Instructions sheet.
- Run `sh examples/demo.sh` once so you have seen a filed-and-forgotten
  log fail: 18 errors and 6 warnings, each one named.
- Bring the milestone list and the incident/complaint log. Lessons hide
  in dates, not in opinions.
- Set the ground rule in the invite: we describe events and causes, we
  do not assign blame to people. Owners own actions, not failures.

## Minute 0–5 — Agree what counts as a lesson

A lesson is not "communication could be better". A lesson in this
template has five parts: what happened, the root cause (for anything
that needs improvement), the lesson itself in at least 40 characters of
plain words, a recommended action (required for High impact; a Went
well row without one is warned about, because nothing is set up to
repeat it), and — before it can be called Applied or Not taken
forward — `where_applied`: where it landed, or the reason it was not
taken forward.

The checker also requires: a unique `id` on every row;
`date_recorded` in `YYYY-MM-DD`; a `project`, `what_happened`, and
`lesson` on every row; and `action_due` on or after `date_recorded`.

Agree the value lists now, because the checker enforces them:

- **phase:** Initiation, Planning, Execution, Monitoring, Closure
- **category:** Scope, Schedule, Cost, Quality, People, Communication,
  Suppliers, Technology, Risk
- **type:** Went well, Needs improvement
- **impact:** High, Medium, Low
- **status:** Open, In progress, Applied, Not taken forward

## Minute 5–20 — Capture what happened, phase by phase

Walk the timeline phase by phase. For each event worth keeping, fill one
row together: id, date recorded, project, phase, category, type,
what happened. Capture Went well rows with the same energy as problems —
a success with no recommended action is a warning, because nothing is
set up to repeat it.

Watch for duplicate what-happened text. If the same event appears twice,
merge the rows or say what was different this time.

## Minute 20–32 — Root causes and lessons

For every Needs improvement row, ask "why" until the root cause is
something the team can change — a missing check, a wrong assumption, a
handover that never happened — not "the supplier was late". The checker
rejects Needs improvement with no root cause.

Then write the lesson as an instruction to the next project: who does
what, when. Under 40 characters is flagged as too vague to act on, and
it usually is. "Plan better" helps nobody; "Confirm lead times against
the exact specification ordered, not the catalogue quote" does.

## Minute 32–40 — Actions, owners, dates, and honest closures

Every High impact lesson needs a recommended action, one named owner
(never a team), and a due date. Open and In progress rows need an owner
and a due date too. An action without a date never becomes overdue,
which is how lessons get filed and forgotten.

Close rows honestly in the room:

- **Applied** only when you can name where it landed in
  `where_applied` — the project, document, or process that changed.
- **Not taken forward** is a legitimate answer, but `where_applied`
  must hold the reason it was not taken forward. A recorded reason
  stops the same lesson being re-litigated next year.
- Check the Dashboard needs-attention table, including overdue
  actions, flagged rows, high impact without an owner, and stale Open
  lessons recorded more than 90 days ago. Every number above zero
  gets a name and a date before the session ends.

## Minute 40–45 — Run the checker and agree the review rhythm

Export the log (click the **Lessons Log** sheet first, then Save As CSV)
and run:

```sh
python3 lessons_check.py your-lessons.csv --strict
```

Fix every ERROR in the room. Read every WARNING out loud — an overdue
action, a stale Open lesson, a Went well with nothing set up to repeat
it, a future date — and decide whether each is acceptable. Then agree
the rhythm: review Open and In progress actions monthly, update the
Dashboard as-of date, and watch the applied % climb. If it does not
climb, the workshop was theatre.

## What this workshop does not fix

The checker verifies completeness, not truth. It cannot tell whether a
root cause is honest or a lesson is the real one. That judgement is the
team's — this template just makes sure every lesson leaves the room
with a cause, an action, an owner, a date, and a place to land.
