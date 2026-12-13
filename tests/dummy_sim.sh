#!/usr/bin/env bash
# 더미 시뮬레이션: $1 = pass|fail , $2 = 걸리는 초(기본 3)
MODE=${1:-pass}; SEC=${2:-3}
echo "Chronologic VCS simulator (dummy)"; echo "Loading npu_top_tb ..."
for i in $(seq 1 $SEC); do echo "[cycle $((i*1000))] running ... "; sleep 1; done
echo "Warning: (dummy) uninitialized reg in mac_array"
if [ "$MODE" = "fail" ]; then
  echo "UVM_ERROR @ 3000: scoreboard mismatch exp=0x1a got=0x1b"
  echo "Error-[TB] result compare failed"; echo "\$finish at 3000"; exit 1
fi
echo "UVM_REPORT: 0 errors"; echo "\$finish at $((SEC*1000))"; exit 0
