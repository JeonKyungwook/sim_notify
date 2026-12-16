---
name: sim-notify
description: RTL 시뮬레이션·합성(VCS, Xcelium, Design Compiler) 로그를 규칙으로 판정하고 끝나면 ntfy/Slack/Discord로 알림을 보낸다. "시뮬(합성) 돌리고 끝나면 알려줘", "이 로그 판정해줘", "첫 에러 원인 후보 뽑아줘" 류 요청에 사용.
version: 3.5 (2026-12-16) — 교수 피드백(중간·HW5) 반영: 요약 에러 수≠에러 줄이면 미분류로 FAIL, 완료 마커는 로그 전체에서, verify 값 범위 검사, 알림·이력에 판 번호와 live/replay, 전송 전 경로 가림, 웹 재연결 뒤 놓친 알림 불러오기. 외부 사용자 테스트 1·2·3차 반영: known 추가 전 위험 확인(근본 원인 경고, 근본 원인이 NEW 인 동안 연쇄 에러 추가 불가), 웹 첫 화면 단계화, FAIL 이유 한 줄, 결과에서 known 한 줄 추가, 웹훅 미설정 안내 (판정 규칙은 v2.6과 동일)
---
# sim-notify 스킬 — 시뮬레이션/합성 완료 판정·알림

## 용도
긴 시뮬·합성을 사람이 지켜보지 않아도 되게 한다. (1) 명령을 감싸 실행하거나 이미 도는 로그를 감시, (2) 로그를 **규칙(정규식 프로파일)** 으로 판정, (3) 결과 1건을 웹훅으로 전송, (4) 선택: 첫 에러 발췌를 AI에 주고 원인 후보만 받는다. 본체 `sim_notify.py` (표준 라이브러리, Python 3.6+, 영문 전용 소스, Linux·Windows). 처음 쓰는 사람은 README.md의 5분 체험과 `examples/`(합성 예시·기대 출력)부터.

## 입력
| 항목 | 값 | 비고 |
|---|---|---|
| 로그 경로 / 실행 명령 | `--log x.log` / `-- make sim` | 이미 도는 작업은 watch 모드(`--pid`) |
| 작업 이름 | `--name syn_topo_filter` | 알림 제목에 그대로 |
| 프로파일 | `--profile auto\|vcs\|xcelium\|dc` | auto = 로그 앞 4000자에서 감지, 실패 시 vcs |
| 알림 채널 | `SIM_NOTIFY_WEBHOOK` URL로 자동 판별(ntfy/Slack/Discord), `--channel`로 강제 | 값은 대화·코드에 넣지 않음 |
| 무시 에러 | `--ignore REGEX` / `SIM_NOTIFY_IGNORE` | **사람이 승인한** 무해 에러 코드만 |
| 판정 생략 | `--plain` | 성공/실패 대신 `DONE`만 (사람 결정 D1) |
| 아는 에러 목록 | `--known known_errors.txt` + `--new-only` | 사람 승인 정규식(메시지 단위). 목록 밖 에러만 NEW → FAIL (v2.5) |
| 실행 이력 | `--runs runs.csv` | 실행마다 1행(판정 status와 전송 sent를 별도 열). `verify`로 검사 (v2.5) |
| HTTPS 인증서 | 시스템 CA 자동 탐색, `SSL_CERT_FILE`로 지정 | 벤더 파이썬(CA 없음) 대응 |

## 판정 규칙 (사람이 정함, 코드 `PROFILES`에 그대로 구현)
| 유형 | 규칙 | 판정 |
|---|---|---|
| 정상 종료 | 완료 마커 있음(`$finish`/UVM Report Summary/`Thank you...`) + 에러 줄 0 + exit 0 | SUCCESS |
| UVM_ERROR / 런타임 에러 | `UVM_ERROR @…`, `Error-[…]`, `Error:`, `*E,`, FATAL, Segmentation fault 줄 ≥1 | FAIL (errors=줄 수, UVM 요약 숫자가 있으면 그 값 이상) |
| 컴파일 에러 | `Error-[SE]`, `Error-[IND]` 등 컴파일 단계 에러 줄 | FAIL |
| hang (출력 멈춤) | watch 모드에서 `--timeout` 안에 완료 마커 없음 | FAIL, exit=124 |
| exit 0인데 에러 있음 | 종료 코드와 무관하게 에러 줄이 있으면 | FAIL (DC 실제 로그: exit 0, Error 11줄) |
| 무해 에러 | `--ignore` 목록(사람 승인)에 해당하는 줄 | 세지 않음 |
| 아는 에러(known) | `known_errors.txt` 패턴에 맞는 줄 | 세되 known으로 표시. `--new-only`면 NEW 0 + exit 0 → SUCCESS |
| 사용자 중단 | Ctrl+C(포그라운드 그룹 SIGINT) | 알림 없음, runs.csv에 INTERRUPTED·exit 130·sent=no (v2.6, D7) |
| 세지 않는 것 | UVM 요약 카운트 줄(`UVM_ERROR : 0`), `no error …` 문장, 스크립트 에코(`exit 1`, `puts "RM-Error…"`), `Information: … error messages` | 에러 아님 |

고정 로그 세트: `tests/logs/expected.tsv` (26건: 형식을 맞춘 합성 로그 7 + 실제 DC 로그 10개 기반 18 + 재구성 1). 각 행은 판정·errors 수와, 필요하면 첫 에러 줄 번호·NEW 개수까지 대조한다. `python3 tests/eval.py` 가 전부 판정해 오판정 수를 출력하고, 0이면 `known_errors.txt.evalstamp`를 쓴다. 실제 연구실 로그는 배포본에 없으므로 해당 행은 SKIPPED(통과로 세지 않음).

## 절차
1. **환경 확인** `echo ${SIM_NOTIFY_WEBHOOK:+set}` → 비어 있으면 화면 출력 모드라고 알린다. 처음이면 `sim_notify.py test`로 수신 확인.
2. **사전 판정** `sim_notify.py check --log <로그> [--known known_errors.txt --new-only]` → profile / done_marker / errors / new·known / 판정 + 줄별 NEW/KNOWN(v3.1부터 `L<줄 번호>:` 포함). 로그가 없으면 `log not found`, exit 2. `WARNING: ... changed since the last fixed-set eval`이 나오면 먼저 `tests/eval.py`.
3. **검산(필수)** 3-a 매칭 줄에 오탐(요약줄·`no error`·에코) 없는지 / 3-b `tail -30`의 실제 결과와 판정이 같은지, 다르면 **판정 불일치**로 기록 / 3-c UVM 요약 숫자 == errors.
4. **실행** `run --name … --log … --known … --new-only --runs runs.csv -- <명령>` 또는 `watch --log … --pid …`. DC처럼 초반 출력이 버퍼에 묶이는 툴은 `--profile dc`를 명시한다(로그에 툴 배너가 없으면 run 모드는 명령 이름으로 추정 — T3 시도 1 대응).
5. **전송 확인** `[sim_notify] sent via <채널> (HTTP 200)` + 기기 수신. `pending_notify.json`이 생기면 전송 실패 → 보고. **알림 도착과 판정 결과는 따로 기록**한다.
6. **(선택) 원인 후보 — AI 역할은 여기까지만** `sim_notify.py triage --log <로그> --first 3 --context 5 [--mask REGEX] --out excerpt.txt`
   → 규칙으로 뽑은 발췌만 AI에 주고 "에러별 원인 후보 1~3개 + 근거 줄 번호 + 확인 명령 1줄, 발췌 밖 추측은 표시"만 받는다. 판정은 AI에 맡기지 않는다. **RTL 신호명·경로를 서버 밖으로 내보낼지는 사람이 `--mask`로 결정.**
7. **보고**: 결과 형식대로. 규칙·known 목록을 고쳤으면 `tests/eval.py`로 회귀(오판정 0)와 `examples/verify_examples.py`(기대 출력 일치) 확인. 이력은 `verify --runs runs.csv`(문제 0).

## 결과 형식
```
[작업이름/프로파일] SUCCESS|FAIL|DONE  exit=<코드>  time=<hh:mm:ss>
errors=<n> warnings=<n> + 로그 마지막 8줄
검산: 오탐 n / 누락 n / 판정 불일치 여부 / 알림 도착(채널·HTTP 코드·기기) / 확인 못 한 것
(선택) 원인 후보 표: 에러 줄 | 후보 1~3 | 근거 줄 | 확인 명령
```

## 완료 기준 (중간 프로젝트, 2026-10-21 측정)
- [x] 고정 로그 세트(유형 5개 각 ≥1건 + 실제 로그)에서 `tests/eval.py` 오판정 0건 — 0/26 (실제 DC 로그 10개 기반 18행 포함, 첫 에러 줄 10건·NEW 개수 12건 일치)
- [x] 실제 로그 ~10건 — 실제 DC 로그 10개(성공 5: 9/7·10/9·10/20 T5·10/22 N1·N2 / 실패 5: 9/30·10/20 T4·10/22 E1·E2·E3). 이후 `tools/pull_synth_logs.sh`가 합성마다 PC로 자동 보관
- [x] 원인 후보 top-3 일치 기록 — CMD-015(9/7) 후보1 일치(근거 6896), PWR-201 후보1 일치(사람 확인: 이 플로우는 SAIF를 만들지 않음) → 2/2
- [x] 알림 도착과 판정을 별도 기록 — runs.csv `sent` vs `status` 열 (T2: SUCCESS + sent=failed)
- [x] 실제 성공·실패 로그 각 1건 이상 — 성공(known만) 10/9·10/20 T5, 실패(NEW) 10/20 T4 VER-41 (exit 0인데 FAIL)
- [x] 실제 작업 end-to-end 수신 — 9/30, 10/9, 10/20(T4·T5) 합성 알림 HTTP 200

## 사람이 정한 것 (결정 기록)
| # | 결정 | 반영 위치 |
|---|---|---|
| D1 | "성공/실패는 관심 없다, 끝났음만 알려라" → `--plain`(DONE) 추가, run_synthesis에 적용 | sim_notify.py, run_synthesis |
| D2 | 알림은 ntfy(폰+데스크탑)와 Slack 둘 다 되게, 사용자가 URL로 선택 | `--channel`, 자동 판별 |
| D3 | 서버 터미널이 EUC-KR → 소스·명령은 영문만 | 소스 ASCII 전용 |
| D4 | 판정 기준은 위 표대로(exit 0이어도 에러 줄 있으면 FAIL, UVM 요약줄·`no error`는 제외) | PROFILES, expected.tsv |
| D5 | 무해 에러(SAIF 없음 PWR-201, DFT 모델 없음 UIT-453 등)는 사람이 목록으로 승인해야만 제외 | `--ignore` |
| D6 | 알림에는 로그 마지막 8줄·집계만(로그 전문·RTL 본문 금지); 발췌 외부 전송 시 마스킹 여부는 사람이 결정 | CLAUDE.md 규칙 3, `triage --mask` |
| D7 | 강제 종료(Ctrl+C) 시 알림 불필요. 단 이력에는 남긴다(v2.6) | KeyboardInterrupt → INTERRUPTED 행 |
| D8 | known 목록은 코드가 아니라 **메시지 단위**로 승인(`dft_signal_defs.*CMD-015`) — 같은 CMD-015라도 Calibre itk.tcl은 NEW | known_errors.txt |
| D9 | known 목록을 바꾸면 고정 세트 재검사 전까지 경고(부탁 대신 구조, HW4 피드백) | evalstamp |
| D10 | 발췌 마스킹 범위: 계정 디렉터리만(`/home/[^/]+`). `/home/\S+`는 파일 이름까지 지워 원인 단서가 사라짐(T4 VER-41 발췌로 확인) | triage --mask |

## 입력 금지
웹훅 URL·ntfy 토픽 이름(공개 토픽은 누구나 구독·발송 가능 — HW3 피드백), 서버 계정명·호스트명, PDK·메모리 컴파일러 이름, 미공개 RTL 소스 본문. 캡처는 이 항목을 가린 뒤 사용. 로그는 판정·발췌에 필요한 부분만.

## 알려진 한계
- 프로파일 vcs/xcelium/dc. 실제 로그로 검증한 것은 dc뿐(vcs·xcelium은 형식을 맞춘 합성 로그).
- xcelium: `$finish(1)` 소스 에코 줄까지 세어 errors가 1~2 많을 수 있음(판정 영향 없음).
- watch 모드는 종료 코드를 모름 → 로그 에러 수가 유일한 실패 신호.
- known 분류는 사람 목록에 의존 — 새 에러가 우연히 known 패턴에 맞으면 놓친다.
- 이 플로우에는 '에러 0'인 성공 로그가 없다(SAIF·DFT 에러가 구조적) → 성공은 known-only SUCCESS로만 확인.
- DC는 analyze 단계 에러(VER-41)가 나도 끝까지 돌고 exit 0 → 종료 코드만으로는 실패를 놓친다(T4).
- 터미널이 아닌 곳에서 dc_shell만 신호를 받으면(배경 실행) 알리미는 FAIL로 알림(T3 시도 1). 사용자 Ctrl+C와 구분 못 함.

## 변경 기록
- v1 (HW1) 단일 정규식 → HW2 검증에서 오탐(`no error`, `UVM_ERROR : 0`)·지침/코드 불일치 발견
- v2 (HW3 ①) 프로파일 구조, 오탐 제거, `check`, 검산 절차 / v2.1 (HW3 ③) xcelium 프로파일, 화면 출력 모드 exit 0
- v2.2 채널 선택(ntfy/Slack/Discord), `test` / py3.6 호환, ASCII 소스, CA 자동 탐색, `dc` 프로파일(실제 로그로 검증), `--ignore`, `--plain`
- v2.4 (9/30) run 모드 stdin=/dev/null + 바이트 스트리밍(dc_shell이 프롬프트에서 멈추던 문제), `--interactive`. 실제 합성 1건 end-to-end 수신
- v2.3 (HW1 피드백) 고정 로그 세트 9건 + `tests/eval.py`(오판정 0), `triage`(AI 역할 한정), 완료 기준·사람 결정 기록
- v2.5 (10/9, HW4) `--known`/`--new-only`, `--runs`, `verify`. known 패턴 순서 오류(CMD-015) 발견·수정
- v2.6 (10/20) Ctrl+C → INTERRUPTED 행, evalstamp 경고. 서버 엣지 시험 T0~T7
- v2.6 10/21 수정: 서버 엣지 시험·엣지 스크립트에서 찾은 결함 3건 — 없는 로그는 `log not found` exit 2(check/triage), `--known` 파일 없음 경고, 로그에 배너가 없으면 run 모드가 명령 이름으로 profile 추정. tests/eval.py 정비(없는 로그 SKIPPED, evalstamp 기록, 첫 에러 줄 검사, 18건), tests/edge_cases.sh 추가. 10/22 합성 로그 자동 보관(PC 쪽 pull, 서버 읽기만) + 실제 합성 5회 추가, 고정 세트 26건(NEW 개수 검사 추가). 10/20 서버 T0~T7은 수정 전 파일(md5 6714e6be)로 수행
- v3.0 (12월, 기말 패키지화) 판정 규칙 변경 없음. Windows(cp949) 콘솔에서 출력이 죽지 않게(표현 못 하는 문자는 `?`), 로그·목록·CSV를 UTF-8로 읽기, `--version`, run 모드 명령 실행 불가 → exit 127 FAIL(이전엔 traceback). `examples/` 합성 예시 + `verify_examples.py`, README 한국어 시작 문서, CHANGELOG.md. 고정 세트는 공개본에서 12행 실행 / 14행 SKIPPED(실제 로그 미포함)
- v3.5 (12/16, 교수 피드백) 중간 피드백 4건·HW5 피드백 3건 반영. **판정 규칙 변경 2건(사람이 정함)**: UVM 요약의 UVM_ERROR+UVM_FATAL 수가 찾은 UVM 에러 줄 수와 다르면 남는 수를 미분류(NEW)로 세고 SUCCESS를 막는다. 완료 마커는 마지막 20줄이 아니라 로그 전체에서 찾는다. 고정 세트에 두 경우 추가(0/15)
- v3.4 (12/16, 외부 사용자 테스트 3차 간이) 웹만 변경: 근본 원인이 NEW 인 동안 연쇄 에러는 웹에서 추가 불가, 여러 종류 연속 추가 경고, 'NEW 0 이 목표가 아님' 문구. 사람이 정한 기준 추가: known 은 NEW 를 없애는 도구가 아니라 무해 판단을 기록하는 목록이다
- v3.3 (12/16, 외부 사용자 테스트 2차) 웹만 변경: [+ known] 확인 상자(근본 원인·연쇄 에러·반복 경고), 기본 아닌 known 목록 경고, 실시간 알림 판정 표시. 사람이 정한 기준 추가: 첫 에러(근본 원인)와 그 연쇄 에러는 known에 넣지 않는다
- v3.2 (12/16, 외부 사용자 테스트 1차) 판정 규칙 변경 없음. 웹훅이 없을 때 `printing only` 다음에 설정 방법 5줄 안내(공개 예시 05 기대 출력 갱신). 웹: 첫 화면 3단계, 업로드 상자 위, FAIL 이유 한 줄, [+ known] 버튼, 판정에 쓴 known 목록 표시, 실시간 알림 탭 받기/보내기 구분
- v3.1 (12/13, 가상 시연 마찰점) 판정 규칙 변경 없음. `check`의 에러 줄에 로그 줄 번호 `L<n>:`(웹과 같음), `triage` 머리줄 `errors=<전체>, showing first <n>`, `| head`로 잘라 볼 때 BrokenPipe traceback 없이 종료. 공개 예시 기대 출력 갱신
