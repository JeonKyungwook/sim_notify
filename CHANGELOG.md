# CHANGELOG

형식: 버전 (날짜, 과제) — 바뀐 것. 날짜는 2026년. v2.x 이전 항목은 `skills/sim-notify/SKILL.md`의 '변경 기록', 기존 README, git log에서 확인되는 것만 옮겼습니다.

## v3.1.0 (12/13, 가상 시연 마찰점 반영)
가상 시연(레퍼런스 실행, 2026-12-13)의 마찰점 목록 V03·V09·V10·V13·V14·V15를 반영했습니다. 판정 규칙(`PROFILES`, known/NEW 분류, SUCCESS/FAIL 조건)은 그대로이며 `tests/eval.py` 오판정 0입니다.

- V09 `check`: NEW/KNOWN/ERR 줄 앞에 로그 줄 번호를 붙임(`  NEW  : L664: Error: …`). 웹 대시보드 표기와 같음. **출력 형식이 바뀌어 `examples/*/expected_*.txt` 5개를 `python examples/verify_examples.py --update`로 다시 만들었고, diff는 줄 번호 추가와 triage 머리줄뿐임을 확인함.** `web/tests/parity.js`는 새 형식을 읽고 CLI와 웹의 줄 번호까지 비교함(불일치 0)
- V10 `triage` 머리줄: `error_lines=3 (showing first 3 …)` → `errors=164, showing first 3 (context +/-5)`. 전체 에러 수와 보여 준 개수를 따로 적음
- V15 `check … | head -2`처럼 출력을 파이프로 잘라 보면 `BrokenPipeError` traceback(Windows는 `OSError: [Errno 22]`)이 붙던 문제 → 조용히 종료(exit 1)
- V03 README 4절: `cd sim_notify_v3.1   # ZIP이면 이 이름, git clone이면 sim_notify`
- V13 README 4절: `unzip`이 없을 때 `python3 -m zipfile -e sim_notify_v3.1.zip .`
- V14 README 4절: `tests/eval.py` 기대 출력에 `evalstamp NOT written …` 줄을 넣고, 실제 로그가 없는 ZIP에서는 정상이라고 설명
- `VERSION = "3.1.0"`

## v3.0.0 (12월, 기말 프로젝트: 패키지화)
**다른 연구자가 README만 보고 로컬에서 돌려 볼 수 있게 만든 판.** 판정 규칙(`PROFILES`, known/NEW 분류, SUCCESS/FAIL 조건)은 바꾸지 않았습니다 — `tests/eval.py` 결과 동일(오판정 0).

추가
- `sim_notify.py --version` (`VERSION = "3.0.0"`)
- `examples/`: 공개용 합성 예시 5개 시나리오(정상 완료, 시뮬 에러, known만 있는 합성(목록 있음/없음), NEW 섞인 합성 + 발췌, run 모드 화면 출력), 입력 로그·known 목록·명령·기대 출력, 대조 스크립트 `examples/verify_examples.py`, 툴 대신 로그를 출력하는 `examples/fake_sim.py`(EDA 툴 없이 run 모드 체험)
- `CHANGELOG.md`(이 파일), README를 한국어 시작 문서로 재작성(입력 슬롯 표, 사용 조건, 5분 체험, 결과 읽는 법, FAQ)

수정
- Windows 호환: 콘솔·파이프 인코딩(cp949 등)이 ✅/❌ 아이콘을 표현하지 못하면 `UnicodeEncodeError`로 죽던 문제 → 같은 인코딩을 유지하고 표현 못 하는 문자만 `?`로 바꿔 출력(Python 3.7+ `reconfigure`, 3.6은 버퍼 재포장)
- 로그·known 목록·`runs.csv`·`triage --out`을 OS와 무관하게 UTF-8(`errors="replace"`)로 읽고 씀. 이전에는 OS 기본 인코딩(Windows cp949, 서버는 로캘)에 따라 달랐음. 규칙 정규식은 ASCII라 판정 결과는 같음
- run 모드에서 `--` 뒤 명령을 찾지 못하면 traceback으로 끝나고 알림도 없던 문제 → `could not start command …` 출력, exit=127로 FAIL 알림·이력 기록
- `tests/eval.py`: 하위 프로세스 출력을 UTF-8로 명시해 Windows에서 `UnicodeDecodeError`로 멈추던 문제 해결
- `tests/edge_cases.sh`: 파이썬 실행 이름을 `PY` 환경변수로 바꿀 수 있게 함(Windows Git Bash: `PY=python sh tests/edge_cases.sh`). POSIX 셸 전용임을 명시

확인한 환경: Windows 11 + Python 3.14 / 3.12(PowerShell, Git Bash), WSL Ubuntu + Python 3.12. Python 3.6 경로는 서버에서 다시 확인 필요(코드상 3.6 문법만 사용).

## v2.7 표기에 대해
최종 프로젝트 기반 커밋(a45d929, 12/11)은 메시지에 "midterm v2.7"이라고 적었지만, 그 시점 코드·SKILL.md 표기는 v2.6(10/21 수정 포함)입니다. v2.6 이후 v3.0 이전 사이에 추가된 것은 `tools/`(합성 로그 자동 보관)와 `web/`(HW5 대시보드)을 저장소에 합친 것입니다.

## v2.6 (10/20~10/22, 중간 프로젝트)
- Ctrl+C → 알림 없이 `runs.csv`에 `INTERRUPTED`·exit 130·sent=no (사람 결정 D7)
- evalstamp: `known_errors.txt`가 마지막 고정 세트 평가 이후 바뀌면 경고 (D9)
- 서버 엣지 시험 T0~T7 (10/20, 수정 전 파일로 수행)
- 10/21 수정: 없는 로그는 `log not found` + exit 2(check/triage), `--known` 파일 없음 경고, 로그에 툴 배너가 없으면 run 모드가 명령 이름으로 프로파일 추정. `tests/eval.py` 정비(없는 로그 SKIPPED, evalstamp, 첫 에러 줄 검사), `tests/edge_cases.sh` 추가
- 10/22: 합성 로그 자동 보관(`tools/pull_synth_logs.sh`, PC 쪽에서 가져오기, 서버는 읽기만) + 실제 합성 5회 추가, 고정 세트 26건(NEW 개수 검사 추가)

## v2.5 (10/9, HW4)
- `--known known_errors.txt`(사람 승인 정규식, 메시지 단위) → 에러를 NEW / known으로 분류, `--new-only`
- `--runs runs.csv` 실행 이력, `verify` 이력 검사
- known 패턴 순서 오류(CMD-015, 파일 이름이 코드보다 앞에 나옴) 발견·수정

## v2.4 (9/30)
- run 모드: 명령의 stdin을 `/dev/null`로(dc_shell이 프롬프트에서 멈추던 문제), 출력 바이트 단위 스트리밍, `--interactive`
- 실제 합성 1건 end-to-end 수신(ntfy, HTTP 200)

## v2.3 (HW1 피드백)
- 고정 로그 세트 9건 + `tests/eval.py`(오판정 0), `triage`(AI 역할을 원인 후보로 한정), 완료 기준·사람 결정 기록

## v2.2
- 채널 선택(ntfy / Slack / Discord), `test` 모드
- Python 3.6 호환, ASCII 전용 소스(서버 EUC-KR 터미널), CA 인증서 자동 탐색
- `dc` 프로파일(실제 DC 로그로 검증), `--ignore`, `--plain`

## v2.1 (HW3 ③)
- `xcelium` 프로파일, 웹훅 없을 때 화면 출력 모드는 exit 0

## v2 (HW3 ①)
- 시뮬레이터별 프로파일 구조, 오탐(`no error`, `UVM_ERROR : 0`) 제거, `check`, 검산 절차

## v1 (HW1)
- 단일 정규식 판정 + 웹훅 알림. HW2 검증에서 오탐과 지침/코드 불일치 발견 → v2
