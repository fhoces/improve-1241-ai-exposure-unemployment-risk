#!/bin/bash
# Tests that must fail, second version. Usage: bash test/run_tests_v2.sh <inputs folder> [python]
set -u
H=$(cd "$(dirname "$0")/.." && pwd); I=$(cd "$1" && pwd); PY=${2:-python3}; T=$(mktemp -d); R="$H/out/v2/tests.txt"; : > "$R"
say() { echo "$1" | tee -a "$R"; }
cp -R "$I" "$T/in"
rm "$T/in/oews_state/oesm16st.zip"
"$PY" -I "$H/code/run_v2.py" "$T/in" "$T/o1" 2>&1 | grep -q "STOP: input missing" && say "missing state table stops the run: PASSED" || say "missing state table stops the run: FAILED"
cp "$I/oews_state/oesm16st.zip" "$T/in/oews_state/"; printf "x" >> "$T/in/oews_state/oesm16st.zip"
"$PY" -I "$H/code/run_v2.py" "$T/in" "$T/o2" 2>&1 | grep -q "STOP: input is not the file" && say "changed byte in a state table stops the run: PASSED" || say "changed byte in a state table stops the run: FAILED"
cp "$I/oews_state/oesm16st.zip" "$T/in/oews_state/"
awk 'NR==1 || NR%10' "$I/risk/demoData_unemploymentRisk.csv" > "$T/in/risk/demoData_unemploymentRisk.csv"
"$PY" -I "$H/code/run_v2.py" "$T/in" "$T/o3" --no-hash-check 2>&1 | grep -q "^rows: .*FAILED" && say "a tenth of the rows removed trips the row check: PASSED" || say "a tenth of the rows removed trips the row check: FAILED"
rm -r "$T"
