#!/bin/sh
# Regression tests for a run's workbook.
# Usage: sh tests/run_tests.sh CANDIDATE.xlsx
#   T1: CANDIDATE equals tests/reference_output.xlsx (the output of this code version) cell for cell
#   T3: rulebook step 0 patterns on made-up answers (test_personal_data.py)
T=$(cd "$(dirname "$0")" && pwd); C=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
cd "$T"
echo "== T1 vs reference output of this code"; python3 -I compare.py "$C" reference_output.xlsx | grep -E "mapping:|IDs:|organisations:|RESULT"
echo "== T3 personal data patterns (rulebook step 0)"; python3 -I test_personal_data.py
echo "== T4 same answer, same code (rulebook 3.6)"; python3 -I test_same_answer.py
