#!/bin/sh
# One-command demo: an applied-lessons log passes, a filed-and-forgotten log fails.
set -u
cd "$(dirname "$0")/.." || exit 2
echo "== Clean lessons log (expect READY, exit 0) =="
python3 lessons_check.py examples/clean-lessons.csv --today 2026-12-14 || exit 1
echo
echo "== Broken lessons log (expect NOT READY, exit 1) =="
python3 lessons_check.py examples/broken-lessons.csv --today 2026-12-14
code=$?
echo "exit=$code (1 means problems found, as expected)"
[ "$code" -eq 1 ]
