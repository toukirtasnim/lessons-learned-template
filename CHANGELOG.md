# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and versions follow [Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-12-14

### Added

- Automated Excel workbook (`lessons-learned-template.xlsx`): Dashboard
  with live KPI tiles, needs-attention table and charts; Lessons Log
  with dropdowns, date validation, conditional formatting and a formula
  Flag column; Instructions sheet. Worked fictional example filled in.
- CSV and Markdown versions of the same lessons learned log.
- `lessons_check.py` validator (Python standard library only):
  root-cause, action/owner/due-date and where-applied rules, overdue
  and stale-Open warnings, `--today`, `--strict`, `--json`, `--report`,
  exit codes 0/1/2.
- Clean, broken (filed-and-forgotten), and blank examples, one-command
  demo, 45-minute workshop guide, and an 82-test suite.
