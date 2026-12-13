#!/usr/bin/env bash
# pull_synth_logs.sh - after each finished SYN_topo synthesis, copy the server's all.log into synth_logs/.
# The server is read-only here: one ssh (cat/stat/sha256sum/date/tail) + one scp (server -> PC).
# Usage: pull_synth_logs.sh [--dry-run] [--runs-file LOCAL_RUNS_CSV [--log-file LOCAL_LOG]]
set -u

# Site settings come from environment variables (nothing site-specific is stored in this file):
#   PULL_SSH_HOST     <user>@<server>          login used for ssh/scp
#   PULL_SSH_KEY      <ssh key path>           private key file (BatchMode, no password prompt)
#   PULL_SSH_KNOWN    <known_hosts path>       known_hosts file for that server
#   PULL_REMOTE_DIR   <remote_dir>             work folder relative to the remote home (holds runs.csv)
#   PULL_SYN_DIR      <design>/SYN_topo        synthesis folder relative to PULL_REMOTE_DIR (holds logs/all.log)
#   PULL_LOCAL_DIR    <local_dir>              PC folder for the copies, index.csv and pull.log
SSH_HOST="${PULL_SSH_HOST:-<user>@<server>}"
SSH_KEY="${PULL_SSH_KEY:-<ssh key path>}"
SSH_KNOWN="${PULL_SSH_KNOWN:-<known_hosts path>}"
REMOTE_DIR="${PULL_REMOTE_DIR:-<remote_dir>}"
SYN_DIR="${PULL_SYN_DIR:-<design>/SYN_topo}"
REMOTE_RUNS="~/$REMOTE_DIR/runs.csv"
REMOTE_LOG="~/$REMOTE_DIR/$SYN_DIR/logs/all.log"
REMOTE_LOG_SCP="$REMOTE_DIR/$SYN_DIR/logs/all.log"      # relative to the remote home
LOCAL_DIR="${PULL_LOCAL_DIR:-<local_dir>}"
MTIME_TOL=600                                             # all.log mtime vs runs.csv timestamp, seconds

INDEX="$LOCAL_DIR/index.csv"
PULL_LOG="$LOCAL_DIR/pull.log"
HEADER='run_timestamp,name,status,exit_code,elapsed,errors,new_errors,known_errors,warnings,local_file,sha256,lines,copied_at,check,note'
SSH_OPTS=(-o BatchMode=yes -o ConnectTimeout=15 -o IdentitiesOnly=yes -o LogLevel=ERROR
          -i "$SSH_KEY" -o UserKnownHostsFile="$SSH_KNOWN")

DRY=0; RUNS_FILE=''; LOG_FILE=''
while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run)   DRY=1 ;;
    --runs-file) RUNS_FILE="$2"; shift ;;
    --log-file)  LOG_FILE="$2"; shift ;;
    *) echo "unknown option: $1" >&2; exit 64 ;;
  esac
  shift
done
TAG=''; [ -n "$RUNS_FILE" ] && TAG=' (runs-file)'; [ $DRY = 1 ] && TAG="$TAG (dry-run)"

unset_vars=''
case "$LOCAL_DIR" in *'<'*) [ $DRY = 0 ] && unset_vars="$unset_vars PULL_LOCAL_DIR" ;; esac
if [ -z "$RUNS_FILE" ]; then
  for v in "$SSH_HOST" "$SSH_KEY" "$SSH_KNOWN" "$REMOTE_DIR" "$SYN_DIR"; do
    case "$v" in *'<'*) unset_vars="$unset_vars (PULL_SSH_HOST/PULL_SSH_KEY/PULL_SSH_KNOWN/PULL_REMOTE_DIR/PULL_SYN_DIR)"; break ;; esac
  done
fi
if [ -n "$unset_vars" ]; then echo "set these environment variables first:$unset_vars (see the header of this file)" >&2; exit 64; fi

plog() { [ $DRY = 1 ] && return 0; echo "[$(date '+%Y-%m-%d %H:%M')]$TAG $*" >> "$PULL_LOG"; }
say()  { echo "$*"; }

# ---- 1. read server state (one ssh connection) --------------------------------------------
if [ -n "$RUNS_FILE" ]; then
  RUNS=$(cat "$RUNS_FILE") || exit 64
  if [ -n "$LOG_FILE" ]; then
    MTIME=$(stat -c %Y "$LOG_FILE"); SHA=$(sha256sum < "$LOG_FILE" | cut -d' ' -f1)
    TZ_OFF=$(date +%z); TAIL=$(tail -n 5 "$LOG_FILE")
  else
    MTIME=''; SHA=''; TZ_OFF=$(date +%z); TAIL=''
  fi
else
  OUT=$(ssh "${SSH_OPTS[@]}" "$SSH_HOST" \
        "cat $REMOTE_RUNS; echo @@META; stat -c %Y $REMOTE_LOG; sha256sum $REMOTE_LOG; date +%z; echo @@TAIL; tail -n 5 $REMOTE_LOG" 2>/dev/null)
  if [ $? -eq 255 ] || ! grep -q '^@@META$' <<< "$OUT"; then
    plog "ssh failed"; say "ssh failed ($SSH_HOST)"; exit 2
  fi
  RUNS=$(sed '/^@@META$/,$d' <<< "$OUT")
  META=$(sed -n '/^@@META$/,/^@@TAIL$/p' <<< "$OUT" | sed '1d;$d')
  MTIME=$(sed -n 1p <<< "$META"); SHA=$(sed -n 2p <<< "$META" | cut -d' ' -f1); TZ_OFF=$(sed -n 3p <<< "$META")
  TAIL=$(sed '1,/^@@TAIL$/d' <<< "$OUT")
fi
RUNS=$(tr -d '\r' <<< "$RUNS")

if [ ! -f "$INDEX" ] && [ $DRY = 0 ]; then echo "$HEADER" > "$INDEX"; fi
in_index()     { [ -f "$INDEX" ] && cut -d, -f1 "$INDEX" | grep -qxF "$1"; }
sha_in_index() { [ -f "$INDEX" ] && cut -d, -f11 "$INDEX" | grep -qxF "$1"; }
add_index()    { [ $DRY = 1 ] && return 0; echo "$1" >> "$INDEX"; }

# ---- 2. pick rows: SYN_topo all.log rows not yet in index.csv -----------------------------
SYN=$(awk -F, 'NR>1 && $11 ~ /\/SYN_topo\/logs\/all\.log$/' <<< "$RUNS")
LAST_TS=$(tail -n 1 <<< "$SYN" | cut -d, -f1)    # the current all.log can only belong to this row
NEW=0; COPIED=0; MISSED=0; SKIPPED=0; MISSED_LIST=''; STATE='ok'

while IFS=, read -r ts name profile status exit_code elapsed errors new_e known_e warns log sent; do
  [ -z "$ts" ] && continue
  in_index "$ts" && continue
  row="$ts,$name,$status,$exit_code,$elapsed,$errors,$new_e,$known_e,$warns"
  case "$status" in
    INTERRUPTED)
      NEW=$((NEW+1)); SKIPPED=$((SKIPPED+1))
      add_index "$row,,,,$(date '+%Y-%m-%d %H:%M:%S'),skipped_interrupted,log incomplete (Ctrl+C)"
      say "skip   $ts INTERRUPTED"; continue ;;
    SUCCESS|FAIL) ;;
    *) continue ;;
  esac
  NEW=$((NEW+1))

  # ---- 3. earlier rows were already overwritten; only the last row can be copied ----------
  if [ "$ts" != "$LAST_TS" ]; then
    MISSED=$((MISSED+1)); MISSED_LIST="$MISSED_LIST $ts"
    add_index "$row,,,,$(date '+%Y-%m-%d %H:%M:%S'),missed_overwritten,all.log was overwritten by a later run"
    say "missed $ts $status (overwritten)"; continue
  fi

  fname="$(date -d "$ts" +%Y%m%d_%H%M%S)_${name}_${status}_e${errors}_n${new_e}.log"
  if [ -n "$RUNS_FILE" ] && [ -z "$LOG_FILE" ]; then
    say "candidate $ts -> $fname (log checks skipped: no --log-file)"; continue
  fi
  if [ -n "$SHA" ] && sha_in_index "$SHA"; then
    say "dup    $ts sha already in index.csv -> not copied"; plog "dup sha for $ts, not copied"; NEW=$((NEW-1)); continue
  fi
  row_epoch=$(date -d "$ts $TZ_OFF" +%s)
  diff=$(( MTIME - row_epoch )); diff=${diff#-}
  if ! grep -q 'Thank you\.\.\.' <<< "$TAIL"; then
    STATE="wait"; plog "not copied $ts: no 'Thank you...' at end of all.log (synthesis running or aborted)"
    say "wait   $ts no 'Thank you...' in all.log tail"; NEW=$((NEW-1)); continue
  fi
  if [ "$diff" -gt "$MTIME_TOL" ]; then
    STATE="wait"; plog "not copied $ts: all.log mtime differs by ${diff}s (> ${MTIME_TOL}s)"
    say "wait   $ts all.log mtime differs by ${diff}s"; NEW=$((NEW-1)); continue
  fi

  # ---- 4. copy to .part, verify, rename ---------------------------------------------------
  if [ $DRY = 1 ]; then say "would copy $ts -> $fname"; continue; fi
  if [ -n "$RUNS_FILE" ]; then
    src="$LOG_FILE"; part=''                         # test mode: check the local stand-in, copy nothing
  else
    part="$LOCAL_DIR/$fname.part"
    if ! scp "${SSH_OPTS[@]}" -q "$SSH_HOST:$REMOTE_LOG_SCP" "$part" 2>/dev/null; then
      rm -f "$part"; plog "scp failed for $ts"; say "scp failed"; exit 2
    fi
    src="$part"
  fi
  got_sha=$(sha256sum < "$src" | cut -d' ' -f1)
  got_e=$(grep -c '^Error:' "$src"); got_w=$(grep -c '^Warning:' "$src"); lines=$(wc -l < "$src")
  check=OK; note=''
  [ "$got_sha" != "$SHA" ] && { check=MISMATCH; note="$note sha changed during copy;"; }
  [ "$got_e" != "$errors" ] && { check=MISMATCH; note="$note Error lines $got_e vs runs.csv $errors;"; }
  [ "$got_w" != "$warns" ] && { check=MISMATCH; note="$note Warning lines $got_w vs runs.csv $warns;"; }
  [ "$check" = MISMATCH ] && fname="${fname%.log}_CHECK.log"
  if [ -n "$RUNS_FILE" ]; then
    say "judge  $ts -> $fname check=$check${note:+ (${note# })}"; continue
  fi
  mv "$part" "$LOCAL_DIR/$fname"
  add_index "$row,$fname,$got_sha,$lines,$(date '+%Y-%m-%d %H:%M:%S'),$check,${note# }"
  COPIED=$((COPIED+1)); say "copied $ts -> $fname check=$check"
  [ "$check" = MISMATCH ] && STATE="mismatch"
done <<< "$SYN"

# ---- 8. one-line summary -------------------------------------------------------------------
SUMMARY="new=$NEW copied=$COPIED missed=$MISSED skipped=$SKIPPED $STATE"
plog "$SUMMARY"
[ -n "$MISSED_LIST" ] && plog "missed_overwritten:$MISSED_LIST"
say "$SUMMARY"
exit 0
