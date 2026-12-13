#!/bin/sh
# Edge-case checks for sim_notify (no network needed except E8, which uses a dead local port on purpose).
# usage: sh tests/edge_cases.sh [path/to/sim_notify.py]     -> prints each case and its exit code
# POSIX shell only (Linux/macOS, or Git Bash on Windows). Interpreter: $PY (default python3),
# e.g. on Windows Git Bash where python3 is the Store stub: PY=python sh tests/edge_cases.sh
D=$(cd "$(dirname "$0")" && pwd); N=${1:-$D/../sim_notify.py}; T=$(mktemp -d); L=$D/logs; K=$D/../known_errors.txt
cd "$T" || exit 1
PY=${PY:-python3}
run() { echo "### $1"; shift; "$@"; echo "rc=$?"; }
: > empty.log
run "E1 empty log (expect: FAIL, done_marker=no)"            "$PY" "$N" check --log empty.log
run "E2 missing log in check (expect: explicit not-found)"    "$PY" "$N" check --log nope.log
run "E3 missing log in triage (expect: no traceback)"          "$PY" "$N" triage --log nope.log
run "E4 --known path typo (expect: warning, not silent)"       "$PY" "$N" check --log "$L/fail.log" --known known_TYPO.txt --new-only
cp "$K" k_bad.txt; echo 'UIT-453(' >> k_bad.txt
run "E5 bad regex line in known list (expect: reported, skipped)" "$PY" "$N" check --log "$L/fail.log" --known k_bad.txt --new-only
printf 'timestamp,name,profile,status,exit_code,elapsed,errors,new_errors,known_errors,warnings,log,sent\n' > bad.csv
printf '2026-10-21 10:00:00,b1,dc,SUCCESS,0,00:01:00,12,1,10,5,x.log,yes\n2026-10-21 10:01:00,b2,-,INTERRUPTED,130,00:00:10,0,0,0,0,x.log,yes\n2026-10-21 10:02:00,b3,dc,FAIL,0,00:00:10,0,0,0,,x.log,yes\n' >> bad.csv
run "E6 broken run history (expect: 5 problems)"               "$PY" "$N" verify --runs bad.csv
mkdir bin; printf '#!/bin/sh\nprintf "\\nReceived Signal 2 from: PID=1 (UID=1)\\n\\nProcess terminated by interrupt.\\n"\nexit 1\n' > bin/dc_shell; chmod +x bin/dc_shell
run "E7 dc_shell dies before printing its banner (expect profile dc in history)" env PATH="$T/bin:$PATH" SIM_NOTIFY_WEBHOOK= "$PY" "$N" run --name e7 --log e7.log --runs e7.csv -- dc_shell -f x.tcl
tail -1 e7.csv | cut -d, -f2-5
run "E8 webhook unreachable (expect: 3 retries, pending_notify.json, rc=2)" env SIM_NOTIFY_WEBHOOK=https://127.0.0.1:9/dead "$PY" "$N" run --name e8 --log e8.log --runs e8.csv -- echo hi
ls pending_notify.json && tail -1 e8.csv | cut -d, -f2-4,12
rm -rf "$T"
