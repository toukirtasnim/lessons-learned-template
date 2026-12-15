# Lessons learned template — lessons get applied, not filed and forgotten

![Lessons learned template: Went well, Needs improvement and Applied lessons checked for a root cause, an action, an owner, a due date, and where each lesson landed](assets/lessons-learned.svg)

A free lessons learned template for project managers: an automated
Excel workbook with a live dashboard, plus CSV + Markdown and a
validator that stops lessons being **filed and forgotten**. No sign-up.

[![tests](https://github.com/toukirtasnim/lessons-learned-template/actions/workflows/test.yml/badge.svg)](https://github.com/toukirtasnim/lessons-learned-template/actions/workflows/test.yml)

**Before:** the workshop happens, the sticky notes become a document,
and the document goes in a folder. Next project, same supplier delay,
same rushed training, same surprise.
**After:** one row per lesson with a root cause, a recommended action,
one named owner, and a due date — and a status that only counts as
Applied when it names where the lesson actually landed.

## Excel workbook — start here

Open `lessons-learned-template.xlsx`. It has three sheets:

| Sheet | What it does |
|---|---|
| **Dashboard** | As-of date, live KPI tiles (total, went well, needs improvement, high impact, open actions, overdue, applied, applied %), needs-attention table, and charts by category and status — all formula-driven from the Lessons Log |
| **Lessons Log** | The log itself, pre-filled with the fictional worked example and formatted for 100 rows. Phase, category, type, impact, and status are dropdowns; dates are validated; the Flag column calculates itself |
| **Instructions** | Two-minute guide: what to type, what never to type over, the rules, and how to export for the checker |

Colour does the chasing: an overdue action turns the whole row red,
applied rows go green italic, high impact flags amber, and the
Dashboard Overdue tile and needs-attention counts turn red above zero.
Filters are on, headers are frozen, and the sheets print fit-to-width —
print the Dashboard for the steering meeting.

## Quickstart (one command)

```sh
sh examples/demo.sh
```

That runs the validator on a clean log where lessons are being applied
(READY) and a filed-and-forgotten log (NOT READY, every problem named).
To check your own log:

```sh
cp lessons-learned.csv my-lessons.csv   # edit it, then:
python3 lessons_check.py my-lessons.csv --today 2026-12-14
```

Python 3 standard library only. No install, nothing uploaded, read-only
unless you pass `--report`. No `chmod` step — everything runs through
`python3` or `sh`.

Clean example output (byte-true, `--today 2026-12-14`):

```text
READY: 10 lesson(s) -- 4 went well, 6 needs improvement, 3 high impact, 4 open action(s), 0 overdue, 4 applied (40% applied)
  Every lesson has a cause, an action, an owner, and a place it landed. Nothing filed and forgotten.
```

Broken example output (first lines; the full run names 18 errors and
6 warnings):

```text
NOT READY: 4 lesson(s) -- 1 went well, 3 needs improvement, 2 high impact, 2 open action(s), 1 overdue, 1 applied (25% applied)
  ERROR: LL-01: missing project -- which project did this lesson come from?
  ERROR: LL-01: invalid phase 'Delivery' (use one of: Initiation, Planning, Execution, Monitoring, Closure)
  ERROR: LL-01: invalid category 'Budget' (use one of: Scope, Schedule, Cost, Quality, People, Communication, Suppliers, Technology, Risk)
  ...
  WARNING: LL-04: action was due 2026-11-20 and is still In progress -- finish it, re-date it with a reason, or mark it Not taken forward
```

## The rules

These rules are identical in the validator (`--help`), the Excel
Instructions sheet, and the
[workshop guide](docs/lessons-learned-workshop.md):

- Every lesson needs a unique **id**, a `YYYY-MM-DD` **date_recorded**,
  a **project**, **what_happened**, a **lesson**, and valid **phase**
  (Initiation, Planning, Execution, Monitoring, Closure), **category**
  (Scope, Schedule, Cost, Quality, People, Communication, Suppliers,
  Technology, Risk), **type** (Went well, Needs improvement), **impact**
  (High, Medium, Low), and **status** (Open, In progress, Applied,
  Not taken forward).
- **Needs improvement** needs a **root_cause** — a lesson without a
  cause becomes advice nobody can act on.
- **High impact** needs a **recommended_action**, **action_owner**, and
  **action_due**. **Open** and **In progress** need an **action_owner**
  and **action_due** — an action without a date never becomes overdue.
- **Applied** needs **where_applied** naming where the lesson landed.
  For **Not taken forward**, **where_applied** holds the reason it was
  not taken forward — a recorded reason stops re-litigation.
- **action_due** must not be before **date_recorded**.
- Warnings: an overdue Open/In progress action; an Open lesson recorded
  more than **90 days** ago; **Went well** with no recommended_action
  (nothing set up to repeat it); duplicate **what_happened** text; a
  **lesson** under **40 characters** (too vague to act on); a future
  **date_recorded**.

## Make it yours

1. Open `lessons-learned-template.xlsx` and replace the fictional
   example rows (or copy `lessons-learned.csv` / `lessons-learned.md`
   if your team lives in docs).
2. Keep one row per lesson. Do not delete finished rows — mark them
   Applied or Not taken forward so the applied % stays honest.
3. Review Open and In progress actions monthly. Update the Dashboard
   as-of date, chase the needs-attention counts to zero, and watch the
   applied % climb.
4. Run the validator before you share the log, or in CI with `--strict`.
   From Excel: click the **Lessons Log** sheet first, then Save As CSV —
   Excel exports only the active sheet, and the checker needs the log,
   not the Dashboard. The Flag column can stay; the checker ignores
   extra columns.

## Field guide

| Column | What to write | Watch out for |
|---|---|---|
| `id` | Short unique id, e.g. `LL-01` | Reused ids make actions unreferenceable |
| `date_recorded` | `YYYY-MM-DD`, the day the lesson was recorded | Backdating hides stale Open lessons |
| `project` | The project the lesson came from | A log spanning projects needs this to stay searchable |
| `phase` | Initiation, Planning, Execution, Monitoring, or Closure | Filing everything under Execution hides planning failures |
| `category` | Scope, Schedule, Cost, Quality, People, Communication, Suppliers, Technology, or Risk | "Other" is where patterns go to die — there is no Other |
| `type` | Went well or Needs improvement | Only recording failures teaches the team to hide them |
| `what_happened` | The event, in plain words | Opinions here poison the root cause below |
| `root_cause` | Why it happened (required for Needs improvement) | "Supplier was late" is an event, not a cause |
| `impact` | High, Medium, or Low | Everything High means nothing is |
| `lesson` | Instruction to the next project, 40+ characters | "Plan better" is too vague to act on |
| `recommended_action` | The concrete next step | Required for High impact; without it, Went well cannot repeat |
| `action_owner` | One named person | A team name means nobody owns it |
| `action_due` | `YYYY-MM-DD` | No date = never overdue = filed and forgotten |
| `status` | Open, In progress, Applied, or Not taken forward | Applied without evidence is just optimism |
| `where_applied` | Where the lesson landed — or, for Not taken forward, the reason it was not taken forward | Leaving it blank fails the check either way |

## Checker options

```text
python3 lessons_check.py LESSONS.csv [options]

--today YYYY-MM-DD   treat this date as today (tests and demos)
--strict             warnings also make the verdict NOT READY
--json               machine-readable JSON instead of text
--report PATH        also write a Markdown check report to PATH
                     (never overwrites the input CSV)
```

| Exit code | Meaning |
|---|---|
| 0 | READY — no errors (and no warnings under `--strict`) |
| 1 | NOT READY — errors found, each one named |
| 2 | Usage or input error — missing/blank/malformed file, duplicate header, oversized field, bad `--today` |

## Files

| File | What it is |
|---|---|
| `lessons-learned-template.xlsx` | Automated workbook: Dashboard, Lessons Log, Instructions |
| `lessons-learned.csv` / `.md` | The same worked example for CSV/Markdown teams |
| `lessons_check.py` | The validator (Python standard library only) |
| `examples/clean-lessons.csv` | Lessons being applied — READY |
| `examples/broken-lessons.csv` | Filed-and-forgotten log — NOT READY, 18 errors |
| `examples/blank-lessons.csv` | Header only — your starting point |
| `examples/demo.sh` | One-command demo of both examples |
| `docs/lessons-learned-workshop.md` | 45-minute team workshop to run this |
| `tests/test_lessons_check.py` | 82 tests: `python3 -m unittest discover -s tests -v` |

## FAQ

### Is there a free lessons learned template I can download?

Yes — this one. The Excel workbook, CSV, and Markdown versions are all
here under the MIT licence. No sign-up, no email gate, nothing uploaded.

### What should a lessons learned log include?

What happened, the root cause, the lesson itself, a recommended action
with one owner and a due date, and a status that shows whether the
lesson was applied — and where. Capture what went well as well as what
needs improvement, or the team only learns to hide failures.

### When should you run a lessons learned session?

At project closure, and at major phase gates on long projects — while
the people who did the work are still around. The
[45-minute workshop guide](docs/lessons-learned-workshop.md) is a
facilitation script for exactly that session.

### How do you stop lessons learned being filed and forgotten?

Give every lesson an action, a named owner, and a due date; only call
it Applied when it names where it landed; record the reason when a
lesson is Not taken forward; and review open actions monthly against
the applied %. That is precisely what the validator and Dashboard check.

### What is the difference between a lesson and a root cause?

The root cause is why the event happened. The lesson is the instruction
to the next project that follows from it. "The supplier's lead time
assumed a standard finish" is a cause; "confirm lead times against the
exact specification ordered" is the lesson.

### Can I use this in Google Sheets or LibreOffice?

The workbook uses standard formulas, dropdowns, conditional formatting,
and charts, and is set to recalculate on open in Excel, LibreOffice
Calc, and Google Sheets; minor chart styling may differ between apps.
Its dashboard values were verified by recalculating the worked example
in LibreOffice before release.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `ERROR: ... file not found` (exit 2) | The CSV path is wrong. Run from the repo root, or pass the full path |
| `ERROR: ... missing column(s)` (exit 2) | The header row was edited. Restore it to the 15 columns in the field guide above |
| `ERROR: ... file is empty` (exit 2) | The CSV has no header. Start from `examples/blank-lessons.csv` |
| `ERROR: ... more fields than the header` (exit 2) | An unquoted comma in a text field. Quote fields containing commas, or export from Excel |
| Everything is suddenly overdue | The checker uses the real today. Pass `--today` for demos, or update the due dates — and check the Dashboard as-of date in Excel |
| Dashboard numbers look frozen | A formula cell was typed over. Re-download the workbook and paste your rows into the Lessons Log only |
| READY but the same failures repeat | The checker verifies completeness, not truth. A root cause nobody believes passes every rule — challenge causes in the workshop, not just fields |

## What it does NOT do

- It does not judge whether a lesson or root cause is true — only
  whether every lesson has a cause, an action, an owner, a date, and a
  place it landed.
- No sentiment analysis, no auto-generated lessons from meeting notes.
- No portfolio roll-up across programmes; one log per project or team.
- It does not send reminders. The Dashboard shows what is overdue; the
  chasing is still yours.

## More from this series

- [raid-log-template](https://github.com/toukirtasnim/raid-log-template) —
  risks, assumptions, issues, and dependencies with the same
  owner/date discipline.
- [raci-matrix-template](https://github.com/toukirtasnim/raci-matrix-template) —
  who is responsible, accountable, consulted, and informed.
- [decision-log-template](https://github.com/toukirtasnim/decision-log-template) —
  every decision with an owner, a reason, and a review date.
- [stakeholder-register-template](https://github.com/toukirtasnim/stakeholder-register-template) —
  who needs what from the project, and how often.
- [meeting-actions](https://github.com/toukirtasnim/meeting-actions) —
  meeting actions with owners and due dates, checked the same way.

## Licence

MIT — see [LICENSE](LICENSE). The worked example (Northgate Library
self-checkout rollout, and its people) is fictional.
