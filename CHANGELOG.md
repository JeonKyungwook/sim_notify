# CHANGELOG

형식: 버전 (날짜, 과제) — 바뀐 것. 날짜는 2026년. v2.x 이전 항목은 `skills/sim-notify/SKILL.md`의 '변경 기록', 기존 README, git log에서 확인되는 것만 옮겼습니다.

## v3.5.0 (12/16, 교수 피드백 반영: 중간 프로젝트·HW5)
중간 보고서 피드백의 '기말 수정 방향' 4건과 HW5 피드백 3건을 반영했습니다. **판정 규칙이 두 곳 바뀌었습니다(①②).** `tests/eval.py` 오판정 0(고정 세트에 ①② 경우 3행 추가, 0/15), `examples` 7/7(05의 알림 둘째 줄에 판 번호만 추가, `--update` 후 diff 확인), `parity.js` 불일치 0, `smoke.js` 실패 0.

- ① (중간) 오류 원문 수와 요약 수가 다르면 성공을 막음: VCS·Xcelium 로그의 UVM 요약 `UVM_ERROR :`+`UVM_FATAL :` 합이 실제로 찾은 UVM_ERROR/UVM_FATAL 줄 수와 다르면 남는 수를 **미분류(UNCLASSIFIED)** 로 errors·NEW에 더하고, 수가 다르면 `--new-only`·known 목록과 상관없이 FAIL. `check`에 `UNCLASSIFIED: …` 줄, 알림에도 같은 줄. 이전에는 요약 수를 errors의 하한으로만 써서 `--new-only`면 `UVM_ERROR : 3`인데 SUCCESS가 나왔음(`tests/logs/vcs_summary_mismatch.log`)
- ② (중간) 완료 표식 확인을 마지막 20줄 표시 범위와 분리: 완료 마커를 로그 전체에서 찾음(TAIL_N=20은 알림 본문용으로만 남김). 완료 뒤 후처리 출력이 20줄 넘게 붙은 로그가 이전에는 `done_marker=no`로 FAIL이었음(`tests/logs/vcs_postproc_after_finish.log`, 31줄). 그런 로그는 `note: done marker at L…` 줄로 알려 줌
- ③ (중간) 이력 검사에 값 범위 추가: `verify`가 판정 종류(SUCCESS/FAIL/DONE/INTERRUPTED), 전송값(yes/no/print/failed), 프로파일, 개수 음수, exit 정수, 시간 HH:MM:SS, 시각 형식, source(live/replay)를 검사하고 문제마다 `line 6 (syn_top): status='PASS' …`처럼 줄·이름·칸·값을 표시. 웹 `verifyRuns`도 같은 검사(예시 `runs_with_problems.csv`에 범위 오류 행 추가, 문제 3→7)
- ④ (중간) 적용 버전과 재전송 구분: 알림 둘째 줄 끝에 `v3.5.0`, `runs.csv` 새 파일에 `version`·`source` 열. 저장 로그를 다시 보낼 때 `--replay` → 알림 첫 줄 `REPLAY`, `source=replay`, 웹 카드에 '재전송' 표시. 기존 `runs.csv`는 원래 머리줄을 유지해 열이 어긋나지 않음. 서버에 올린 뒤 `--version`으로 확인(README 6-2)
- HW5-1 페이지가 닫혔을 때의 안내: [실시간 알림]에 "열려 있는 동안만 받음, 자리를 비울 때는 휴대폰 ntfy 앱 구독" 안내
- HW5-2 재연결 뒤 놓친 알림 확인: 연결이 끊겼다 다시 붙거나 잠든 탭으로 돌아오면 마지막으로 받은 알림 시각 이후를 ntfy에서 다시 불러와 "놓친 알림 n건 불러옴" 표시
- HW5-3 전송 전 경로 가림: `run`/`watch`가 알림을 **보내기 전에** `/home/<계정>`·`/opt/…`·`/tools/…`를 웹과 같은 규칙으로 가림(기본 켜짐, `--no-mask`로 끔, `--mask REGEX`/`SIM_NOTIFY_MASK`로 추가)
- `VERSION = "3.5.0"`

## v3.4.0 (12/16, 외부 사용자 테스트 3차 간이 확인 반영)
3차 간이 확인(v3.3, U2·U4, T4만)에서 F11의 확인 상자는 떴지만 두 사람 모두 주황 경고를 보고도 [확인했고 그래도 추가]를 반복해 근본 원인 1줄만 남기고 전부 known 으로 넣었습니다(NEW 1 / known 157·163). 이유는 둘 다 "NEW 를 없애야 하는 줄 알았다". 이를 F12로 반영했습니다. CLI 판정·출력은 그대로(버전 번호만 변경), 웹만 바뀌었습니다. `tests/eval.py` 오판정 0, `examples` 7/7, `parity.js` 불일치 0, `smoke.js` 실패 0.

- F12-1 추가 상자 맨 위에 "목표는 NEW 를 0 으로 만드는 것이 아님, 진짜 문제가 있는 로그는 FAIL 로 남는 것이 맞는 결과, 보통 한두 종류만 추가" 문구
- F12-2 근본 원인 후보(VER-*·syntax error·.v 등)가 **아직 NEW 로 남아 있는 동안** 그 뒤의 연쇄 에러는 웹에서 추가할 수 없음(확인 상자에 추가 버튼 대신 [근본 원인 줄 보기]). 꼭 필요하면 known_errors 편집에서 사람이 직접 씀. 흔히 무해한 종류(DFT·test model·CTL·SAIF)는 위치와 관계없이 추가 가능
- F12-3 같은 로그에서 2종류째부터 "이미 n종류를 추가했습니다" 경고, 3종류째부터 버튼 이름이 "그래도 n번째 종류 추가", 추가 결과에 누적 종류 수 표시
- 테스터 로그 확인: 3차에서 U2·U4가 추가한 연쇄 에러(UID-4·UID-22·UID-109·CMD-036·LBR-0 등)는 모두 추가 불가, 의도한 무해 항목(U1 PWR-201, U2 CMD-015, U3 CTL, U4 UIT-453)은 그대로 초록
- `VERSION = "3.4.0"`, smoke 5d(F12) 확인 항목 추가

## v3.3.0 (12/16, 외부 사용자 테스트 2차 반영)
2차 테스트(v3.2, 같은 4명)에서 새로 나온 문제 F09~F11을 반영했습니다. CLI 판정·출력은 v3.2와 같고(버전 번호만 변경) 웹만 바뀌었습니다. `tests/eval.py` 오판정 0, `examples` 7/7, `web/tests/parity.js` 불일치 0, `smoke.js` 실패 0.

- F11 (U2·U3·U4: [+ known] 한 번으로 연쇄 에러 UID-4 ×85, 실제 에러 CMD-036, 근본 원인 VER-294를 '무해'로 승인) [+ known]은 바로 추가하지 않고 확인 상자를 엶: 코드·NEW 줄 수·첫 줄·추가될 패턴과 위험 안내. 규칙: 첫 NEW 줄이 RTL·문법 에러(VER-*, syntax error, .v/.sv/.vhd)면 **근본 원인 후보(빨강)**, 그런 에러 뒤에 나온 에러는 **연쇄 에러 후보(주황)**, 5줄 이상 반복은 **주황**, DFT·test model·CTL·SAIF는 **흔히 무해(초록)**. 추가는 두 번째 버튼으로만. 추가 버튼은 필터 칩과 분리한 상자로 옮기고 "무해 = 결과물에 영향 없는 것, 첫 에러와 연쇄 에러는 넣지 말 것" 안내. 테스터 로그 4개에서 의도한 무해 항목(U1 PWR-201, U2 CMD-015, U3 CTL, U4 UIT-453)은 모두 초록, 테스터가 실제로 잘못 고른 항목은 모두 빨강·주황임을 확인
- F10 (U1·U3: '저장된 목록' 안내 문장을 보고도 [기본값으로]를 누르지 않음) 기본 목록이 아니면 노란 경고 상자 + [기본 목록으로 다시 판정] 버튼
- F09 (U3: 알림의 FAIL을 전송 실패로 오해) [실시간 알림] 카드에 '판정' 표시, "여기 뜬 알림은 전송 성공, SUCCESS/FAIL은 로그 판정 결과" 안내
- `VERSION = "3.3.0"`, smoke 확인 항목 추가

## v3.2.0 (12/16, 외부 사용자 테스트 1차 반영)
외부 사용자 4명(U1~U4, 진행자 노트북에서 대면 진행, 2026-12-16)의 1차 테스트에서 나온 문제 F01~F08을 반영했습니다. 판정 규칙(`PROFILES`, known/NEW 분류, SUCCESS/FAIL 조건)은 그대로이며 `tests/eval.py` 오판정 0, `examples` 7/7, `web/tests/parity.js` 불일치 0입니다.

- F01 (U1·U4 설문: 첫 화면 난해, 합성을 직접 해야 하는 줄 앎) 웹 첫 화면을 "1 예시 판정 → 2 내 로그 → 3 서버 설치(선택)" 세 줄 버튼으로 줄이고 "시뮬레이션·합성을 직접 돌릴 필요 없습니다"를 맨 위에 씀. 입력 항목·조건·규칙 설명은 [더 알아보기]로 접음
- F02 (U2: 업로드 상자 위치 혼동) [로그 판정 체험]에서 내 로그 올리기 상자를 예시 카드 위로 올리고 강조
- F03 (U3: 아는 에러가 있는데 FAIL이라 당황) 판정 아래에 이유 한 줄: "NEW n줄 때문에 FAIL, known m줄은 판정에서 빠짐, 첫 NEW 줄 L…" + [NEW 줄만 보기]. known만 있으면 "모두 known이라 SUCCESS"
- F04 (U2/T5: ZIP 바깥 폴더에서 실행해 `can't open file`) README·다운로드 탭에 "압축을 풀면 폴더가 한 번 더 생길 수 있음, `dir`/`ls`로 sim_notify.py 확인" 추가
- F06 (U3/T6: 웹에 토픽을 넣었는데 알림이 안 옴) CLI: 웹훅이 없을 때 "보내지 않았음 + Linux/PowerShell/cmd 설정 명령" 5줄 안내 추가(첫 줄 `SIM_NOTIFY_WEBHOOK not set -> printing only`는 그대로). 웹 [실시간 알림] 탭에 "여기 토픽은 받기용, 보내는 터미널에 환경변수로 따로" 안내와 명령 추가. **출력이 바뀌어 `examples/05_run_print_only/expected_run.txt`를 `--update`로 다시 만들었고 diff는 안내 5줄뿐임을 확인함**
- F07 (U1~U4 전원: T4에서 무해한 줄을 '추가'하는 단계를 아무도 안 함) 판정 결과의 에러 코드 목록에 NEW 코드마다 [+ known: 코드] 버튼. 누르면 그 코드의 첫 NEW 줄 **메시지**를 정규식으로 이스케이프해 목록에 한 줄 추가하고 바로 다시 판정(저장은 사람이 따로). 테스터 로그 4개에서 기대 결과와 같음을 확인
- F08 (U2→U3: 앞사람이 저장한 known 목록이 다음 사람 판정에 남음) 판정 결과에 "판정에 쓴 known 목록: 기본 / 이 브라우저 저장본 / 저장 안 한 목록 (n개)" + [기본값으로]
- F05 (U3: TASK.txt가 무슨 파일인지 모름) 테스터 배포 파일 이름을 `할일_먼저읽기.txt`로 바꾸고 T3·T4를 줄 나눠 씀(저장소 밖 테스터 묶음)
- `web/tests/smoke.js`에 v3.2 확인 항목 추가, `VERSION = "3.2.0"`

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
