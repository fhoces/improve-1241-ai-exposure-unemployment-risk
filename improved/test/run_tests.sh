#!/bin/bash
# Tests that must fail. Usage: bash test/run_tests.sh <inputs folder> [python]
set -u
H=$(cd "$(dirname "$0")/.." && pwd); I=$(cd "$1" && pwd); PY=${2:-python3}; T=$(mktemp -d); R="$H/out/tests.txt"; : > "$R"
say() { echo "$1" | tee -a "$R"; }
cp -R "$I" "$T/in"
rm "$T/in/sml/SML_score.csv"
"$PY" -I "$H/code/run_all.py" "$T/in" "$T/o1" 2>&1 | grep -q "STOP: input missing" && say "missing file stops the run: PASSED" || say "missing file stops the run: FAILED"
cp "$I/sml/SML_score.csv" "$T/in/sml/"; printf "x" >> "$T/in/sml/SML_score.csv"
"$PY" -I "$H/code/run_all.py" "$T/in" "$T/o2" 2>&1 | grep -q "STOP: input is not the file" && say "changed byte stops the run: PASSED" || say "changed byte stops the run: FAILED"
cp "$I/sml/SML_score.csv" "$T/in/sml/"
awk 'NR==1 || NR%10' "$I/risk/demoData_unemploymentRisk.csv" > "$T/in/risk/demoData_unemploymentRisk.csv"
"$PY" -I "$H/code/run_all.py" "$T/in" "$T/o3" --no-hash-check 2>&1 | grep -q "^rows: .*FAILED" && say "a tenth of the rows removed trips the row check: PASSED" || say "a tenth of the rows removed trips the row check: FAILED"
rm -r "$T"
