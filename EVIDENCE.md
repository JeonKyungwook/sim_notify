# EVIDENCE — HW1 feedback -> what was done (2026-09-29)

| HW1 feedback | Done | Evidence in this ZIP |
|---|---|---|
| Judge against >=1 REAL simulator log | Yes (real Design Compiler log, 7,188 lines, exit 0 + 11 `Error:` lines) | `tests/logs/dc_real_syn_topo.log`, `tests/logs/expected.tsv` rows `exit0_*` |
| Attach real notification screenshot | Yes (server -> ntfy.sh -> phone/desktop, HTTP 200) | `tests/ntfy_received_2026-09-29.png` |
| Record the human-defined judging criteria and what was changed in CLAUDE.md / SKILL.md | Yes | `skills/sim-notify/SKILL.md` sections "판정 규칙", "사람이 정한 것 (D1~D7)", "변경 기록"; `CLAUDE.md` |
| Fixed input log set: normal end / UVM_ERROR / compile error / hang / exit 0 with errors, >=1 each | Yes (9 cases, 5 types) | `tests/logs/*.log`, `tests/logs/expected.tsv` |
| Limit the AI role: rule-based judgement; AI gets first-error +/-N lines and returns 1~3 cause candidates with line numbers | Yes | `sim_notify.py triage`, `EVIDENCE.md` section below (real DC log run) |
| Masking of RTL signal names before external send is a human decision | Yes | `triage --mask REGEX` (opt-in), SKILL.md D6 |
| Completion criterion: ~10 past logs, 0 misjudgement, top-3 cause hit count; record notification delivery separately from sim pass/fail | Yes (defined + measured: 0/9 misjudged) | `tests/eval.py`, `eval_output.txt`, SKILL.md "완료 기준" |
| First step: webhook env on lab server, real success/fail logs, regex tuning, phone receipt | Partly: env + phone receipt + real FAIL-type log done; real SUCCESS log to be collected on next run_synthesis | this file |

## eval.py output (fixed log set)
```
type                 file                     expect   got      e_exp e_got result
normal_finish        vcs_uvm_pass.log         SUCCESS  SUCCESS  0    0    OK
normal_finish        pass.log                 SUCCESS  SUCCESS  0    0    OK
uvm_error            fail.log                 FAIL     FAIL     2    2    OK
uvm_error            tricky.log               FAIL     FAIL     6    6    OK
compile_error        vcs_compile_error.log    FAIL     FAIL     2    2    OK
hang                 vcs_hang.log             FAIL     FAIL     0    -    OK
other_simulator      xcelium_fail.log         FAIL     FAIL     5    5    OK
exit0_with_errors    dc_real_syn_topo.log     FAIL     FAIL     11   11   OK
exit0_known_benign   dc_real_syn_topo.log     SUCCESS  SUCCESS  0    0    OK

misjudgements: 0 / 9
```

## triage on the real DC log (rule-based excerpt -> AI cause candidates)
Command: `python3 sim_notify.py triage --log tests/logs/dc_real_syn_topo.log --first 3 --context 6 --mask "/home/\S+"`
AI (Claude Sonnet 5) received ONLY the excerpt (no file access, no tools). Returned candidates with line refs:

| Error (line) | Candidate 1 | Candidate 2 | Candidate 3 | Human check |
|---|---|---|---|---|
| PWR-201 (1395, 1476) SAIF not found | SAIF never generated (no sim/dump) — refs 1394,1475 | DC run dir differs, relative path `../SIM/..` wrong — refs 1394,1475 | filename/suffix mismatch (`<design>.<scenario>.saif`) — refs 1393,1474 | to confirm on server: `ls ../SIM/FUNCTION/*saif*` |
| CMD-015 (6899) dft_signal_defs.tcl | file not in search_path (DFT defs not generated) — ref 6896 CMD-030 | `[which]` returned empty -> "Sourcing script file" blank — ref 6897 | DFT flag mismatch (marked "outside excerpt") | Candidate 1 confirmed by line 6896 |

Top-3 hit: CMD-015 -> yes (candidate 1). PWR-201 -> pending human confirmation.

## Real synthesis run (2026-09-30 01:11 KST) — first end-to-end use on the lab server
- `run_synthesis` line replaced by `python3 ~/<path>/sim_notify.py run --plain --name syn_topo_filter --log ./logs/all.log -- dc_shell -topo -f script/dc.tcl`
- First attempt did NOT finish: dc.tcl ends with `#exit`, so dc_shell waited at the `dc_shell-topo>` prompt and the
  line-buffered tee hid the prompt. Fix (v2.4): run mode gives the child stdin=/dev/null (tool exits at end of script)
  and streams output byte-by-byte; `--interactive` restores the old behaviour.
- Result: phone alert `[syn_topo_filter/dc] DONE  exit=0  time=00:18:53  errors=12  warnings=812`, server printed
  `[sim_notify] sent via ntfy (HTTP 200)`. Screenshot kept privately (shows PDK library names; not published).
- Delivery (HTTP 200 + phone) and judgement (exit 0 but 12 `Error:` lines -> would be FAIL without --ignore) recorded separately.
- Server setup trail (3 failures -> fixed -> HTTP 200): screenshot kept privately (shows account/host; not published).

## Notification delivery (recorded separately from judgement)
- 2026-09-29 17:01 KST, lab server (tcsh, vendor Python 3.6) -> `https://ntfy.sh/<topic>` -> HTTP 200 -> phone + desktop received (screenshot above).
- Issues met and fixed on the way: Python 3.7-only syntax (argparse `required=`, Popen `text=`), non-ASCII source broken by EUC-KR terminal, missing CA bundle in vendor Python (`SSL_CERT_FILE` / auto-detect).
