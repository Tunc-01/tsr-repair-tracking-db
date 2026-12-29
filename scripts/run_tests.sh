#!/usr/bin/env bash
# Runs the automated tests and saves a log with the environment header.
# Usage: bash scripts/run_tests.sh <label>   (log goes to evidence/test_run_<label>.txt)
set -u
cd "$(dirname "$0")/.."
label="${1:-run}"
out="evidence/test_run_${label}.txt"
mkdir -p evidence
{
  echo "TSR automated test run: ${label}"
  echo "Date: $(date '+%Y-%m-%d %H:%M:%S %Z')"
  echo "Git commit: $(git rev-parse --short HEAD 2>/dev/null || cat VERSION.txt 2>/dev/null || echo n/a)"
  echo "Host: $(uname -sm)"
  echo "MySQL: $(mysql -u "${TSR_DB_USER:-root}" -N -e 'SELECT VERSION()' 2>/dev/null)"
  echo "Python: $(python3 --version 2>&1)"
  echo "Command: python3 -m pytest -v -rA"
  echo "------------------------------------------------------------"
  python3 -m pytest -v -rA -p no:cacheprovider 2>&1
} | tee "$out"
