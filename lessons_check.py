#!/usr/bin/env python3
"""Validate a lessons learned CSV so lessons are applied, not filed away.

A lessons learned log fails in a quiet way: the workshop happens, the
rows are written, and nobody ever applies them. This checker reads one
CSV log (one row per lesson) and says READY or NOT READY, naming every
problem: a lesson with no root cause, a high-impact lesson with no
action, owner, or due date, an "Applied" lesson that never says where
it was applied, an action that is overdue or has sat Open for over
90 days.

Offline, Python standard library only, read-only unless --report is used.
"""
import argparse
import csv
import io
import json
import os
import re
import sys
from datetime import date

REQUIRED_COLUMNS = [
    "id", "date_recorded", "project", "phase", "category", "type",
    "what_happened", "root_cause", "impact", "lesson",
    "recommended_action", "action_owner", "action_due", "status",
    "where_applied",
]
PHASES = ["Initiation", "Planning", "Execution", "Monitoring", "Closure"]
CATEGORIES = [
    "Scope", "Schedule", "Cost", "Quality", "People", "Communication",
    "Suppliers", "Technology", "Risk",
]
TYPES = ["Went well", "Needs improvement"]
IMPACTS = ["High", "Medium", "Low"]
STATUSES = ["Open", "In progress", "Applied", "Not taken forward"]
OPEN_STATUSES = {"Open", "In progress"}
STALE_OPEN_DAYS = 90
MIN_LESSON_CHARS = 40
MAX_FILE_BYTES = 10_000_000
MAX_ROWS = 10_000
MAX_FIELD_CHARS = 10_000


def _lookup(values):
    return {value.casefold(): value for value in values}


PHASE_LOOKUP = _lookup(PHASES)
CATEGORY_LOOKUP = _lookup(CATEGORIES)
TYPE_LOOKUP = _lookup(TYPES)
IMPACT_LOOKUP = _lookup(IMPACTS)
STATUS_LOOKUP = _lookup(STATUSES)


def parse_date(value):
    """Strict YYYY-MM-DD only; return a date or None."""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value or ""):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _field(row, name):
    return (row.get(name) or "").strip()


def check(rows, today):
    """Return (errors, warnings, counts) for parsed CSV rows (list of dicts)."""
    errors, warnings = [], []
    counts = {
        "total": len(rows),
        "went_well": 0,
        "needs_improvement": 0,
        "high_impact": 0,
        "open_actions": 0,
        "overdue": 0,
        "applied": 0,
        "applied_percent": 0,
        "by_phase": {phase: 0 for phase in PHASES},
        "by_category": {category: 0 for category in CATEGORIES},
        "by_status": {status: 0 for status in STATUSES},
    }
    seen_ids = {}
    seen_events = {}

    if not rows:
        errors.append(
            "no lessons: the log has a header but no rows -- add at least "
            "one lesson, or the workshop produced nothing to apply")
        return errors, warnings, counts

    for line, row in enumerate(rows, start=2):
        lesson_id = _field(row, "id")
        label = lesson_id or f"row {line}"

        if not lesson_id:
            errors.append(f"row {line}: missing id -- give every lesson a "
                          "short unique id, e.g. LL-01")
        elif lesson_id.casefold() in seen_ids:
            errors.append(
                f"{label}: duplicate id (first on row "
                f"{seen_ids[lesson_id.casefold()]}) -- ids are how actions "
                "get referenced, so they must be unique")
        else:
            seen_ids[lesson_id.casefold()] = line

        raw_recorded = _field(row, "date_recorded")
        recorded = parse_date(raw_recorded) if raw_recorded else None
        if recorded is None:
            errors.append(
                f"{label}: invalid date_recorded '{raw_recorded}' "
                "(use YYYY-MM-DD)")
        elif recorded > today:
            warnings.append(
                f"{label}: date_recorded {raw_recorded} is in the future "
                f"(today is {today.isoformat()}) -- check the date")

        if not _field(row, "project"):
            errors.append(f"{label}: missing project -- which project did "
                          "this lesson come from?")

        phase = PHASE_LOOKUP.get(_field(row, "phase").casefold())
        if phase is None:
            errors.append(
                f"{label}: invalid phase '{_field(row, 'phase')}' "
                f"(use one of: {', '.join(PHASES)})")
        else:
            counts["by_phase"][phase] += 1

        category = CATEGORY_LOOKUP.get(_field(row, "category").casefold())
        if category is None:
            errors.append(
                f"{label}: invalid category '{_field(row, 'category')}' "
                f"(use one of: {', '.join(CATEGORIES)})")
        else:
            counts["by_category"][category] += 1

        lesson_type = TYPE_LOOKUP.get(_field(row, "type").casefold())
        if lesson_type is None:
            errors.append(
                f"{label}: invalid type '{_field(row, 'type')}' "
                f"(use one of: {', '.join(TYPES)})")
        elif lesson_type == "Went well":
            counts["went_well"] += 1
        else:
            counts["needs_improvement"] += 1

        what_happened = _field(row, "what_happened")
        if not what_happened:
            errors.append(f"{label}: missing what_happened -- describe the "
                          "event before drawing the lesson from it")
        else:
            key = " ".join(what_happened.casefold().split())
            if key in seen_events:
                warnings.append(
                    f"{label}: duplicate what_happened text (first on row "
                    f"{seen_events[key]}) -- merge the rows or say what was "
                    "different this time")
            else:
                seen_events[key] = line

        if lesson_type == "Needs improvement" and not _field(row, "root_cause"):
            errors.append(
                f"{label}: Needs improvement with no root_cause -- a lesson "
                "without a cause becomes advice nobody can act on")

        impact = IMPACT_LOOKUP.get(_field(row, "impact").casefold())
        if impact is None:
            errors.append(
                f"{label}: invalid impact '{_field(row, 'impact')}' "
                f"(use one of: {', '.join(IMPACTS)})")
        elif impact == "High":
            counts["high_impact"] += 1

        lesson = _field(row, "lesson")
        if not lesson:
            errors.append(f"{label}: missing lesson -- what should the next "
                          "project do differently, or repeat?")
        elif len(lesson) < MIN_LESSON_CHARS:
            warnings.append(
                f"{label}: lesson is {len(lesson)} characters (under "
                f"{MIN_LESSON_CHARS}) -- too vague to act on; say who does "
                "what, when")

        action = _field(row, "recommended_action")
        owner = _field(row, "action_owner")
        raw_due = _field(row, "action_due")
        due = parse_date(raw_due) if raw_due else None
        if raw_due and due is None:
            errors.append(
                f"{label}: invalid action_due '{raw_due}' (use YYYY-MM-DD)")

        status = STATUS_LOOKUP.get(_field(row, "status").casefold())
        if status is None:
            errors.append(
                f"{label}: invalid status '{_field(row, 'status')}' "
                f"(use one of: {', '.join(STATUSES)})")
        else:
            counts["by_status"][status] += 1
            if status in OPEN_STATUSES:
                counts["open_actions"] += 1
            if status == "Applied":
                counts["applied"] += 1

        where_applied = _field(row, "where_applied")

        if impact == "High":
            if not action:
                errors.append(
                    f"{label}: High impact with no recommended_action -- "
                    "the biggest lessons need a concrete next step")
            if not owner:
                errors.append(
                    f"{label}: High impact with no action_owner -- name one "
                    "person, not a team")
            if not raw_due:
                errors.append(
                    f"{label}: High impact with no action_due -- an action "
                    "without a date never becomes overdue")

        if status in OPEN_STATUSES:
            if not owner:
                errors.append(
                    f"{label}: status {status} with no action_owner -- who "
                    "is carrying this action?")
            if not raw_due:
                errors.append(
                    f"{label}: status {status} with no action_due -- give "
                    "the action a date or it will sit here forever")

        if status == "Applied" and not where_applied:
            errors.append(
                f"{label}: status Applied with no where_applied -- name the "
                "project, document, or process where this lesson landed")
        if status == "Not taken forward" and not where_applied:
            errors.append(
                f"{label}: status Not taken forward with no where_applied "
                "-- for this status, where_applied holds the reason it was "
                "not taken forward; write that reason there")

        if due is not None and recorded is not None and due < recorded:
            errors.append(
                f"{label}: action_due {raw_due} is before date_recorded "
                f"{raw_recorded} -- an action cannot be due before the "
                "lesson was recorded")

        if status in OPEN_STATUSES and due is not None and due < today:
            counts["overdue"] += 1
            warnings.append(
                f"{label}: action was due {raw_due} and is still {status} "
                "-- finish it, re-date it with a reason, or mark it "
                "Not taken forward")
        if (status == "Open" and recorded is not None
                and (today - recorded).days > STALE_OPEN_DAYS):
            warnings.append(
                f"{label}: recorded {raw_recorded}, more than "
                f"{STALE_OPEN_DAYS} days ago, and still Open -- start it, "
                "or close it as Not taken forward with a reason")
        if lesson_type == "Went well" and not action:
            warnings.append(
                f"{label}: Went well with no recommended_action -- nothing "
                "is set up to repeat this success on the next project")

    if counts["total"]:
        counts["applied_percent"] = round(
            counts["applied"] * 100 / counts["total"])
    return errors, warnings, counts


def verdict(errors, warnings, strict=False):
    if errors or (strict and warnings):
        return "NOT READY"
    return "READY"


def summary_line(counts):
    return (
        f"{counts['total']} lesson(s) -- {counts['went_well']} went well, "
        f"{counts['needs_improvement']} needs improvement, "
        f"{counts['high_impact']} high impact, "
        f"{counts['open_actions']} open action(s), "
        f"{counts['overdue']} overdue, {counts['applied']} applied "
        f"({counts['applied_percent']}% applied)")


def render_text(errors, warnings, counts, strict=False):
    lines = [f"{verdict(errors, warnings, strict)}: {summary_line(counts)}"]
    for error in errors:
        lines.append(f"  ERROR: {error}")
    for warning in warnings:
        lines.append(f"  WARNING: {warning}")
    if not errors and not warnings:
        lines.append("  Every lesson has a cause, an action, an owner, and "
                     "a place it landed. Nothing filed and forgotten.")
    elif not errors and not strict:
        lines.append("  No errors. Warnings above are worth a look before "
                     "you share it (use --strict to fail on warnings).")
    return "\n".join(lines)


def render_report(errors, warnings, counts, strict=False):
    lines = [
        "# Lessons learned check",
        "",
        f"**Verdict: {verdict(errors, warnings, strict)}** -- "
        f"{summary_line(counts)}",
        "",
        f"- Went well: {counts['went_well']}",
        f"- Needs improvement: {counts['needs_improvement']}",
        f"- High impact: {counts['high_impact']}",
        f"- Open actions (Open + In progress): {counts['open_actions']}",
        f"- Overdue actions: {counts['overdue']}",
        f"- Applied: {counts['applied']} ({counts['applied_percent']}%)",
        "",
        "## Errors",
        "",
    ]
    lines += [f"- {error}" for error in errors] or ["- None."]
    lines += ["", "## Warnings", ""]
    lines += [f"- {warning}" for warning in warnings] or ["- None."]
    lines.append("")
    return "\n".join(lines)


def load_rows(path):
    """Return (rows, error_message). Exactly one of the two is not None.

    The file is read with a hard size cap and parsed with row and field
    caps, so malformed or hostile input fails cleanly with exit code 2
    instead of a traceback or unbounded memory use.
    """
    try:
        with open(path, "rb") as handle:
            raw = handle.read(MAX_FILE_BYTES + 1)
    except FileNotFoundError:
        return None, f"{path}: file not found"
    except IsADirectoryError:
        return None, f"{path}: is a directory, not a CSV file"
    except OSError as exc:
        return None, f"{path}: cannot read file ({exc.strerror or exc})"
    if len(raw) > MAX_FILE_BYTES:
        return None, (f"{path}: file is larger than {MAX_FILE_BYTES} bytes "
                      "-- a lessons log should not be; check the export")
    if not raw.strip():
        return None, (f"{path}: file is empty -- expected a CSV with "
                      "header: " + ",".join(REQUIRED_COLUMNS))
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None, f"{path}: not valid UTF-8 text -- save the CSV as UTF-8"
    if "\x00" in text:
        return None, (f"{path}: cannot parse CSV (contains a NUL byte -- "
                      "this looks like a binary file, not a CSV export)")

    csv.field_size_limit(MAX_FIELD_CHARS * 10)
    try:
        reader = csv.DictReader(io.StringIO(text, newline=""))
        if reader.fieldnames is None:
            return None, (f"{path}: file is empty -- expected a CSV with "
                          "header: " + ",".join(REQUIRED_COLUMNS))
        header = [(name or "").strip() for name in reader.fieldnames]
        lowered = [name.casefold() for name in header]
        if len(header) > 1000:
            return None, (f"{path}: header has {len(header)} columns -- "
                          "expected the 15 template columns")
        seen, duplicates = set(), set()
        for name in lowered:
            if name and name in seen:
                duplicates.add(name)
            seen.add(name)
        duplicates = sorted(duplicates)
        if duplicates:
            return None, (f"{path}: duplicate column(s) in header: "
                          f"{', '.join(duplicates)}")
        canonical = {name.casefold(): name for name in REQUIRED_COLUMNS}
        missing = [name for name in REQUIRED_COLUMNS
                   if name.casefold() not in lowered]
        if missing:
            return None, (f"{path}: missing column(s): {', '.join(missing)} "
                          f"(expected header: {','.join(REQUIRED_COLUMNS)})")
        rows = []
        for raw_row in reader:
            if None in raw_row:
                return None, (f"{path}: row {reader.line_num} has more "
                              "fields than the header -- check for an "
                              "unquoted comma")
            row = {}
            for key, value in raw_row.items():
                name = canonical.get((key or "").strip().casefold(),
                                     (key or "").strip())
                row[name] = value or ""
            for value in row.values():
                if len(value) > MAX_FIELD_CHARS:
                    return None, (f"{path}: row {reader.line_num} has a "
                                  f"field longer than {MAX_FIELD_CHARS} "
                                  "characters -- shorten it; a lesson is "
                                  "not a report")
            if any(value.strip() for value in row.values()):
                rows.append(row)
                if len(rows) > MAX_ROWS:
                    return None, (f"{path}: more than {MAX_ROWS} lessons "
                                  "-- split the log by programme or year")
        return rows, None
    except csv.Error as exc:
        return None, f"{path}: cannot parse CSV ({exc})"


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Validate a lessons learned CSV so lessons are applied, "
                    "not filed and forgotten. Exit codes: 0 READY, "
                    "1 NOT READY, 2 usage or input error.",
        epilog="Rules: every lesson needs a unique id, a YYYY-MM-DD "
               "date_recorded, a project, a valid phase (Initiation, "
               "Planning, Execution, Monitoring, Closure), category "
               "(Scope, Schedule, Cost, Quality, People, Communication, "
               "Suppliers, Technology, Risk), type (Went well, Needs "
               "improvement), what_happened, impact (High, Medium, Low), "
               "lesson, and status (Open, In progress, Applied, Not taken "
               "forward). Needs improvement needs a root_cause. High impact "
               "needs a recommended_action, action_owner, and action_due. "
               "Open and In progress need an action_owner and action_due. "
               "Applied needs where_applied; for Not taken forward, "
               "where_applied holds the reason it was not taken forward. "
               "action_due must not be before date_recorded. Warnings: an "
               "overdue Open/In progress action, an Open lesson recorded "
               "more than 90 days ago, Went well with no recommended_action "
               "(nothing set up to repeat it), duplicate what_happened "
               "text, a lesson under 40 characters (too vague to act on), "
               "and a future date_recorded.")
    parser.add_argument("csv_file", help="lessons learned CSV to check")
    parser.add_argument("--today", default=None,
                        help="treat this date as today, YYYY-MM-DD "
                             "(default: the real today; mainly for tests "
                             "and demos)")
    parser.add_argument("--strict", action="store_true",
                        help="warnings also make the verdict NOT READY")
    parser.add_argument("--json", action="store_true",
                        help="print machine-readable JSON instead of text")
    parser.add_argument("--report", default=None, metavar="PATH",
                        help="also write a Markdown check report to PATH "
                             "(the only mode that writes a file; it never "
                             "overwrites the input CSV)")
    args = parser.parse_args(argv)

    today = date.today()
    if args.today:
        today = parse_date(args.today)
        if today is None:
            parser.error(f"--today '{args.today}' is not a valid YYYY-MM-DD date")

    if args.report and (
            os.path.realpath(args.report) == os.path.realpath(args.csv_file)
            or (os.path.exists(args.report) and os.path.exists(args.csv_file)
                and os.path.samefile(args.report, args.csv_file))):
        parser.error("--report must not overwrite the input CSV")

    rows, load_error = load_rows(args.csv_file)
    if load_error:
        print(f"ERROR: {load_error}", file=sys.stderr)
        return 2

    errors, warnings, counts = check(rows, today)
    result = verdict(errors, warnings, args.strict)

    if args.report:
        try:
            with open(args.report, "w", encoding="utf-8") as handle:
                handle.write(render_report(errors, warnings, counts,
                                           args.strict))
        except OSError as exc:
            print(f"ERROR: cannot write report to {args.report} "
                  f"({exc.strerror or exc})", file=sys.stderr)
            return 2

    if args.json:
        print(json.dumps({
            "verdict": result,
            "counts": counts,
            "errors": errors,
            "warnings": warnings,
        }, indent=2))
    else:
        print(render_text(errors, warnings, counts, args.strict))
    return 0 if result == "READY" else 1


if __name__ == "__main__":
    sys.exit(main())
