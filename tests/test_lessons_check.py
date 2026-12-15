import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import lessons_check as lc  # noqa: E402

TODAY = date(2026, 12, 14)
HEADER = ",".join(lc.REQUIRED_COLUMNS)


def row(**overrides):
    base = {
        "id": "LL-01",
        "date_recorded": "2026-11-01",
        "project": "Fictional project",
        "phase": "Execution",
        "category": "Technology",
        "type": "Needs improvement",
        "what_happened": "The kiosks rejected older library cards",
        "root_cause": "Testing used only new cards",
        "impact": "Medium",
        "lesson": "Test against the oldest cards still in public use",
        "recommended_action": "Add legacy cards to the acceptance script",
        "action_owner": "Daniel Osei",
        "action_due": "2026-12-20",
        "status": "In progress",
        "where_applied": "",
    }
    base.update(overrides)
    return base


def check(rows, today=TODAY):
    return lc.check(rows, today)


class TestCleanRow(unittest.TestCase):
    def test_valid_row_has_no_errors_or_warnings(self):
        errors, warnings, counts = check([row()])
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])
        self.assertEqual(counts["total"], 1)

    def test_counts_for_valid_row(self):
        _, _, counts = check([row()])
        self.assertEqual(counts["needs_improvement"], 1)
        self.assertEqual(counts["went_well"], 0)
        self.assertEqual(counts["open_actions"], 1)
        self.assertEqual(counts["applied_percent"], 0)

    def test_case_insensitive_enum_values(self):
        errors, warnings, _ = check([row(phase="execution", type="needs IMPROVEMENT",
                                          impact="medium", status="in progress")])
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_surrounding_whitespace_is_ignored(self):
        errors, _, _ = check([row(phase="  Execution  ", id=" LL-01 ")])
        self.assertEqual(errors, [])


class TestIdentityAndRequiredFields(unittest.TestCase):
    def test_missing_id(self):
        errors, _, _ = check([row(id="")])
        self.assertTrue(any("missing id" in e for e in errors))

    def test_duplicate_id(self):
        errors, _, _ = check([row(), row(what_happened="Something else happened")])
        self.assertTrue(any("duplicate id" in e for e in errors))

    def test_duplicate_id_is_case_insensitive(self):
        errors, _, _ = check([row(), row(id="ll-01", what_happened="Other event")])
        self.assertTrue(any("duplicate id" in e for e in errors))

    def test_missing_project(self):
        errors, _, _ = check([row(project="")])
        self.assertTrue(any("missing project" in e for e in errors))

    def test_missing_what_happened(self):
        errors, _, _ = check([row(what_happened="")])
        self.assertTrue(any("missing what_happened" in e for e in errors))

    def test_missing_lesson(self):
        errors, warnings, _ = check([row(lesson="")])
        self.assertTrue(any("missing lesson" in e for e in errors))
        self.assertFalse(any("too vague" in w for w in warnings))

    def test_no_rows_is_an_error(self):
        errors, _, counts = check([])
        self.assertTrue(any("no lessons" in e for e in errors))
        self.assertEqual(counts["applied_percent"], 0)


class TestEnums(unittest.TestCase):
    def test_invalid_phase(self):
        errors, _, _ = check([row(phase="Delivery")])
        self.assertTrue(any("invalid phase" in e for e in errors))

    def test_invalid_category(self):
        errors, _, _ = check([row(category="Budget")])
        self.assertTrue(any("invalid category" in e for e in errors))

    def test_invalid_type(self):
        errors, _, _ = check([row(type="Bad")])
        self.assertTrue(any("invalid type" in e for e in errors))

    def test_invalid_impact(self):
        errors, _, _ = check([row(impact="Critical")])
        self.assertTrue(any("invalid impact" in e for e in errors))

    def test_invalid_status(self):
        errors, _, _ = check([row(status="Done")])
        self.assertTrue(any("invalid status" in e for e in errors))

    def test_every_valid_phase_accepted(self):
        for phase in lc.PHASES:
            errors, _, _ = check([row(phase=phase)])
            self.assertEqual(errors, [], phase)

    def test_every_valid_category_accepted(self):
        for category in lc.CATEGORIES:
            errors, _, _ = check([row(category=category)])
            self.assertEqual(errors, [], category)


class TestDates(unittest.TestCase):
    def test_invalid_date_recorded_format(self):
        errors, _, _ = check([row(date_recorded="01/11/2026")])
        self.assertTrue(any("invalid date_recorded" in e for e in errors))

    def test_invalid_date_recorded_value(self):
        errors, _, _ = check([row(date_recorded="2026-13-40")])
        self.assertTrue(any("invalid date_recorded" in e for e in errors))

    def test_blank_date_recorded(self):
        errors, _, _ = check([row(date_recorded="")])
        self.assertTrue(any("invalid date_recorded" in e for e in errors))

    def test_invalid_action_due(self):
        errors, _, _ = check([row(action_due="next Friday")])
        self.assertTrue(any("invalid action_due" in e for e in errors))

    def test_action_due_before_date_recorded(self):
        errors, _, _ = check([row(action_due="2026-10-01")])
        self.assertTrue(any("before date_recorded" in e for e in errors))

    def test_action_due_equal_to_date_recorded_is_fine(self):
        errors, _, _ = check([row(action_due="2026-11-01", status="Applied",
                                   where_applied="Somewhere real")])
        self.assertEqual(errors, [])

    def test_future_date_recorded_warns(self):
        _, warnings, _ = check([row(date_recorded="2027-01-05",
                                     action_due="2027-02-01")])
        self.assertTrue(any("in the future" in w for w in warnings))

    def test_parse_date_is_strict(self):
        self.assertIsNone(lc.parse_date("2026-1-5"))
        self.assertIsNone(lc.parse_date("20260105"))
        self.assertEqual(lc.parse_date("2026-01-05"), date(2026, 1, 5))


class TestActionRules(unittest.TestCase):
    def test_needs_improvement_without_root_cause(self):
        errors, _, _ = check([row(root_cause="")])
        self.assertTrue(any("no root_cause" in e for e in errors))

    def test_went_well_needs_no_root_cause(self):
        errors, _, _ = check([row(type="Went well", root_cause="")])
        self.assertEqual(errors, [])

    def test_high_impact_without_action(self):
        errors, _, _ = check([row(impact="High", recommended_action="")])
        self.assertTrue(any("High impact with no recommended_action" in e
                            for e in errors))

    def test_high_impact_without_owner(self):
        errors, _, _ = check([row(impact="High", action_owner="")])
        self.assertTrue(any("High impact with no action_owner" in e
                            for e in errors))

    def test_high_impact_without_due(self):
        errors, _, _ = check([row(impact="High", action_due="")])
        self.assertTrue(any("High impact with no action_due" in e
                            for e in errors))

    def test_open_without_owner(self):
        errors, _, _ = check([row(status="Open", action_owner="")])
        self.assertTrue(any("status Open with no action_owner" in e
                            for e in errors))

    def test_in_progress_without_due(self):
        errors, _, _ = check([row(action_due="")])
        self.assertTrue(any("status In progress with no action_due" in e
                            for e in errors))

    def test_applied_without_where_applied(self):
        errors, _, _ = check([row(status="Applied")])
        self.assertTrue(any("status Applied with no where_applied" in e
                            for e in errors))

    def test_applied_with_where_applied_is_fine(self):
        errors, _, counts = check([row(status="Applied",
                                        where_applied="Budget template v3")])
        self.assertEqual(errors, [])
        self.assertEqual(counts["applied"], 1)
        self.assertEqual(counts["applied_percent"], 100)

    def test_not_taken_forward_without_reason(self):
        errors, _, _ = check([row(status="Not taken forward")])
        self.assertTrue(any("where_applied holds the reason" in e
                            for e in errors))

    def test_not_taken_forward_with_reason_is_fine(self):
        errors, _, _ = check([row(
            status="Not taken forward",
            where_applied="Not taken forward: already covered elsewhere")])
        self.assertEqual(errors, [])

    def test_applied_needs_no_owner_or_due(self):
        errors, _, _ = check([row(status="Applied", action_owner="",
                                   action_due="", where_applied="Elsewhere")])
        self.assertEqual(errors, [])


class TestWarnings(unittest.TestCase):
    def test_overdue_open_action_warns_and_counts(self):
        _, warnings, counts = check([row(status="Open",
                                          action_due="2026-12-01")])
        self.assertTrue(any("still Open" in w for w in warnings))
        self.assertEqual(counts["overdue"], 1)

    def test_due_today_is_not_overdue(self):
        _, warnings, counts = check([row(action_due="2026-12-14")])
        self.assertEqual(counts["overdue"], 0)
        self.assertEqual(warnings, [])

    def test_applied_action_is_never_overdue(self):
        _, warnings, counts = check([row(status="Applied",
                                          action_due="2026-11-20",
                                          where_applied="Elsewhere")])
        self.assertEqual(counts["overdue"], 0)
        self.assertEqual(warnings, [])

    def test_stale_open_warns_after_90_days(self):
        _, warnings, _ = check([row(status="Open", date_recorded="2026-09-14",
                                     action_due="2027-01-15")])
        self.assertTrue(any("more than 90 days ago" in w for w in warnings))

    def test_open_at_exactly_90_days_does_not_warn(self):
        _, warnings, _ = check([row(status="Open", date_recorded="2026-09-15",
                                     action_due="2027-01-15")])
        self.assertFalse(any("more than 90 days" in w for w in warnings))

    def test_stale_in_progress_does_not_warn(self):
        _, warnings, _ = check([row(date_recorded="2026-06-01")])
        self.assertFalse(any("more than 90 days" in w for w in warnings))

    def test_went_well_without_action_warns(self):
        _, warnings, _ = check([row(type="Went well", root_cause="",
                                     recommended_action="")])
        self.assertTrue(any("nothing" in w and "repeat" in w
                            for w in warnings))

    def test_duplicate_what_happened_warns(self):
        _, warnings, _ = check([row(), row(id="LL-02")])
        self.assertTrue(any("duplicate what_happened" in w for w in warnings))

    def test_duplicate_what_happened_ignores_case_and_spacing(self):
        _, warnings, _ = check([
            row(),
            row(id="LL-02",
                what_happened="the  kiosks rejected older library cards")])
        self.assertTrue(any("duplicate what_happened" in w for w in warnings))

    def test_short_lesson_warns(self):
        _, warnings, _ = check([row(lesson="Plan better next time")])
        self.assertTrue(any("too vague" in w for w in warnings))

    def test_lesson_at_40_chars_does_not_warn(self):
        _, warnings, _ = check([row(lesson="x" * 40)])
        self.assertEqual(warnings, [])

    def test_lesson_at_39_chars_warns(self):
        _, warnings, _ = check([row(lesson="x" * 39)])
        self.assertTrue(any("39 characters" in w for w in warnings))


class TestCounts(unittest.TestCase):
    def test_summary_counts(self):
        rows = [
            row(id="LL-01", type="Went well", root_cause="", status="Applied",
                where_applied="Elsewhere", what_happened="Event one"),
            row(id="LL-02", impact="High", what_happened="Event two"),
            row(id="LL-03", status="Open", action_due="2026-12-01",
                what_happened="Event three"),
            row(id="LL-04", status="Not taken forward",
                where_applied="Reason given", what_happened="Event four"),
        ]
        _, _, counts = check(rows)
        self.assertEqual(counts["total"], 4)
        self.assertEqual(counts["went_well"], 1)
        self.assertEqual(counts["needs_improvement"], 3)
        self.assertEqual(counts["high_impact"], 1)
        self.assertEqual(counts["open_actions"], 2)
        self.assertEqual(counts["overdue"], 1)
        self.assertEqual(counts["applied"], 1)
        self.assertEqual(counts["applied_percent"], 25)

    def test_summary_line_format(self):
        _, _, counts = check([row()])
        self.assertEqual(
            lc.summary_line(counts),
            "1 lesson(s) -- 0 went well, 1 needs improvement, "
            "0 high impact, 1 open action(s), 0 overdue, 0 applied "
            "(0% applied)")

    def test_verdict_strict(self):
        self.assertEqual(lc.verdict([], ["w"]), "READY")
        self.assertEqual(lc.verdict([], ["w"], strict=True), "NOT READY")
        self.assertEqual(lc.verdict(["e"], []), "NOT READY")


class TestLoadRows(unittest.TestCase):
    def write(self, content, mode="w"):
        handle = tempfile.NamedTemporaryFile(
            mode=mode, suffix=".csv", delete=False,
            encoding=None if "b" in mode else "utf-8")
        handle.write(content)
        handle.close()
        self.addCleanup(os.unlink, handle.name)
        return handle.name

    def test_missing_file(self):
        rows, error = lc.load_rows("/nonexistent/lessons.csv")
        self.assertIsNone(rows)
        self.assertIn("file not found", error)

    def test_directory_is_not_a_csv(self):
        rows, error = lc.load_rows(ROOT)
        self.assertIsNone(rows)
        self.assertIn("directory", error)

    def test_empty_file(self):
        rows, error = lc.load_rows(self.write(""))
        self.assertIsNone(rows)
        self.assertIn("file is empty", error)

    def test_whitespace_only_file(self):
        rows, error = lc.load_rows(self.write("  \n\n"))
        self.assertIsNone(rows)
        self.assertIn("file is empty", error)

    def test_missing_column(self):
        rows, error = lc.load_rows(self.write("id,date_recorded\nLL-01,2026-11-01\n"))
        self.assertIsNone(rows)
        self.assertIn("missing column", error)

    def test_duplicate_header(self):
        rows, error = lc.load_rows(self.write(HEADER + ",id\n"))
        self.assertIsNone(rows)
        self.assertIn("duplicate column", error)

    def test_huge_header_rejected_promptly(self):
        rows, error = lc.load_rows(self.write("," * 100000 + "\n"))
        self.assertIsNone(rows)
        self.assertIn("columns", error)

    def test_extra_fields_in_row(self):
        line = ",".join(["x"] * (len(lc.REQUIRED_COLUMNS) + 1))
        rows, error = lc.load_rows(self.write(HEADER + "\n" + line + "\n"))
        self.assertIsNone(rows)
        self.assertIn("more fields than the header", error)

    def test_oversized_field(self):
        big = "x" * (lc.MAX_FIELD_CHARS + 1)
        rows, error = lc.load_rows(self.write(HEADER + "\n" + big + "\n"))
        self.assertIsNone(rows)
        self.assertIn("field longer than", error)

    def test_invalid_utf8(self):
        rows, error = lc.load_rows(self.write(b"\xff\xfe\x00bad", mode="wb"))
        self.assertIsNone(rows)
        self.assertIn("not valid UTF-8", error)

    def test_nul_byte_does_not_traceback(self):
        rows, error = lc.load_rows(
            self.write((HEADER + "\nLL-01,\x00\n").encode(), mode="wb"))
        self.assertIsNone(rows)
        self.assertIn("cannot parse CSV", error)

    def test_extra_column_is_ignored(self):
        content = (HEADER + ",Flag\n"
                   + ",".join(row()[c] for c in lc.REQUIRED_COLUMNS) + ",OK\n")
        rows, error = lc.load_rows(self.write(content))
        self.assertIsNone(error)
        errors, _, _ = check(rows)
        self.assertEqual(errors, [])

    def test_header_only_gives_no_rows(self):
        rows, error = lc.load_rows(self.write(HEADER + "\n"))
        self.assertIsNone(error)
        self.assertEqual(rows, [])

    def test_blank_lines_are_skipped(self):
        content = (HEADER + "\n\n"
                   + ",".join(row()[c] for c in lc.REQUIRED_COLUMNS) + "\n\n")
        rows, error = lc.load_rows(self.write(content))
        self.assertIsNone(error)
        self.assertEqual(len(rows), 1)

    def test_bom_is_accepted(self):
        content = "﻿" + HEADER + "\n" + ",".join(
            row()[c] for c in lc.REQUIRED_COLUMNS) + "\n"
        rows, error = lc.load_rows(self.write(content))
        self.assertIsNone(error)
        self.assertEqual(len(rows), 1)


def run_cli(*args):
    return subprocess.run(
        [sys.executable, os.path.join(ROOT, "lessons_check.py"), *args],
        capture_output=True, text=True, cwd=ROOT)


class TestCli(unittest.TestCase):
    def test_clean_example_ready(self):
        result = run_cli("examples/clean-lessons.csv", "--today", "2026-12-14")
        self.assertEqual(result.returncode, 0)
        self.assertIn("READY: 10 lesson(s) -- 4 went well, "
                      "6 needs improvement, 3 high impact, "
                      "4 open action(s), 0 overdue, 4 applied "
                      "(40% applied)", result.stdout)

    def test_broken_example_not_ready(self):
        result = run_cli("examples/broken-lessons.csv", "--today", "2026-12-14")
        self.assertEqual(result.returncode, 1)
        self.assertIn("NOT READY: 4 lesson(s)", result.stdout)
        self.assertEqual(result.stdout.count("  ERROR:"), 18)
        self.assertEqual(result.stdout.count("  WARNING:"), 6)

    def test_blank_example_not_ready(self):
        result = run_cli("examples/blank-lessons.csv", "--today", "2026-12-14")
        self.assertEqual(result.returncode, 1)
        self.assertIn("no lessons", result.stdout)

    def test_missing_file_exit_2(self):
        result = run_cli("examples/nope.csv")
        self.assertEqual(result.returncode, 2)
        self.assertIn("file not found", result.stderr)

    def test_bad_today_exit_2(self):
        result = run_cli("examples/clean-lessons.csv", "--today", "14-12-2026")
        self.assertEqual(result.returncode, 2)
        self.assertIn("--today", result.stderr)

    def test_unknown_flag_exit_2(self):
        result = run_cli("examples/clean-lessons.csv", "--bogus")
        self.assertEqual(result.returncode, 2)

    def test_json_output(self):
        result = run_cli("examples/clean-lessons.csv", "--today",
                         "2026-12-14", "--json")
        self.assertEqual(result.returncode, 0)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["verdict"], "READY")
        self.assertEqual(payload["counts"]["applied_percent"], 40)
        self.assertEqual(payload["errors"], [])

    def test_strict_fails_on_warnings(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "warn.csv")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(HEADER + "\n" + ",".join(
                    row(status="Open", action_due="2026-12-01")[c]
                    for c in lc.REQUIRED_COLUMNS) + "\n")
            relaxed = run_cli(path, "--today", "2026-12-14")
            strict = run_cli(path, "--today", "2026-12-14", "--strict")
        self.assertEqual(relaxed.returncode, 0)
        self.assertEqual(strict.returncode, 1)
        self.assertIn("NOT READY", strict.stdout)

    def test_report_writes_markdown(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = os.path.join(tmp, "report.md")
            result = run_cli("examples/clean-lessons.csv", "--today",
                             "2026-12-14", "--report", report)
            self.assertEqual(result.returncode, 0)
            with open(report, encoding="utf-8") as handle:
                text = handle.read()
        self.assertIn("**Verdict: READY**", text)
        self.assertIn("Applied: 4 (40%)", text)

    def test_report_must_not_overwrite_input(self):
        result = run_cli("examples/clean-lessons.csv", "--report",
                         "examples/clean-lessons.csv")
        self.assertEqual(result.returncode, 2)
        self.assertIn("must not overwrite", result.stderr)

    def test_report_must_not_overwrite_input_via_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            link = os.path.join(tmp, "link.csv")
            os.symlink(os.path.join(ROOT, "examples/clean-lessons.csv"), link)
            result = run_cli("examples/clean-lessons.csv", "--report", link)
        self.assertEqual(result.returncode, 2)
        self.assertIn("must not overwrite", result.stderr)

    def test_input_is_not_modified(self):
        path = os.path.join(ROOT, "examples/clean-lessons.csv")
        with open(path, "rb") as handle:
            before = handle.read()
        run_cli("examples/clean-lessons.csv", "--today", "2026-12-14")
        with open(path, "rb") as handle:
            self.assertEqual(handle.read(), before)

    def test_help_states_the_rules(self):
        result = run_cli("--help")
        self.assertEqual(result.returncode, 0)
        for phrase in ("root_cause", "where_applied holds the reason",
                       "90 days", "40 characters", "exit"):
            self.assertIn(phrase.lower(), result.stdout.lower())

    def test_demo_script(self):
        result = subprocess.run(["sh", "examples/demo.sh"],
                                capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("READY: 10 lesson(s)", result.stdout)
        self.assertIn("NOT READY: 4 lesson(s)", result.stdout)


if __name__ == "__main__":
    unittest.main()
