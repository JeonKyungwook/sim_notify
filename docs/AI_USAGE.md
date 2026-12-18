# AI 사용과 출처 기록 (sim_notify)

이 문서는 sim_notify를 만들면서 **어느 단계에서 어떤 AI를 썼는지**, 그리고 각 단계에서 **AI가 만든 것 / 사람이 정한 것 / 사람이 확인한 것**을 나눠 적은 기록이다.
근거는 저장소의 `git log`, `README.md`, `skills/sim-notify/SKILL.md`('사람이 정한 것' D1~D10), `CLAUDE.md`, 그리고 과제 폴더에 있는 HW1~HW5 보고서, 중간 프로젝트 최종 보고서, `SERVER_TESTS.md`, `VSCODE_*_지시문.md`, `검증기록_1026.md`이다. 과제 폴더 문서는 읽기만 했고 고치지 않았다.

- 표기 규칙: 문서에 근거가 없는 항목은 **미확인**이라고 적었다. 짐작해서 채운 칸은 없다.
- 모델 이름은 각 보고서에 적힌 그대로 옮겼다. "화면 표시명"은 당시 앱 화면에 보인 이름이다.
- 작성: 2026-12-11, Orca 워커(Claude Code, 모델 Claude Opus 5.5 `claude-opus-5-5`). 원문 대조는 이 워커가 했다.
- 갱신: 2026-12-18, 기말 단계(12/11~12/18) 기록을 기말 보고서 §7.1과 맞춤. 기말 보고서는 사용자가 검토했다.

## 1. 한눈에 보기

| 시기 | 단계 | AI 도구 · 모델 | AI가 만든 것 | 사람이 정한 것 | 사람이 확인한 것 |
|---|---|---|---|---|---|
| 2026-09-22 | HW1: 아이디어 → v1 | Claude Cowork 세션, Opus 5 계열(화면 표시명) | `CLAUDE.md` 규칙 6개, `SKILL.md`, `sim_notify.py` v1(약 100줄), 더미 시뮬·가짜 웹훅 테스트, 보고서 초안 | 아이디어 3개 중 하나 고르기(기준: 성공 확률), 폴더 접근 범위, 최종 검토 | 가짜 웹훅 수신 파일(`received.jsonl`)과 더미 로그의 SUCCESS/FAIL·에러 수 대조, `pending_notify.json` 생성, 종료 코드 0/2 |
| 2026-09-29 | HW2: 모델 등급 비교 | Cowork(Opus 5) + 하위 에이전트 Claude Fable 5.1 / Sonnet 5 / Haiku 4.5 | 같은 요청에 대한 3등급 답변 | 판정 기준: 통과/실패는 원문(grep·코드 실행·파일 줄)과 대조해 사람이 판정. '에러 줄'의 정의 | Haiku 4.5가 로그에 없는 'exit 0/1'을 근거로 든 것, 에러 수 오답(6, 정답 7), 첫 에러 줄 정정(6899 → 1395). 알리미 정규식이 `no error`를 에러로 세던 버그 발견 |
| 2026-09-29 | HW3: 스킬 v2~v2.3, 서버 투입 | Cowork(Opus 5)로 스킬·코드. 스킬 적용 2회·원인 후보 1회는 Sonnet 5 | 프로파일 구조(vcs/xcelium/dc), `check`, `triage`, 채널 선택, Python 3.6 호환, CA 자동 탐색, `tests/eval.py` | D1(`--plain`), D2(ntfy·Slack 둘 다), D3(소스 영문만), D4(판정 기준), D5(무해 에러는 사람 승인 목록만), D6(알림은 끝 8줄·집계만, 발췌 마스킹은 사람이 결정) | 서버(tcsh, Python 3.6)에서 직접 실행: py3.6 문법 오류 → 인코딩 오류 → CA 오류 3번 실패 후 HTTP 200, 폰 수신 화면. triage 원인 후보를 로그 원문과 대조(CMD-015 후보 1 일치) |
| 2026-09-30 | v2.4: 첫 실제 합성 알림 | **미확인**(보고서에 이 날짜의 모델 이름이 따로 없음) | run 모드 stdin=/dev/null, 바이트 단위 출력, `--interactive` | 서버 `run_synthesis` 한 줄을 알리미로 바꿈 | 실제 합성 알림 수신(DONE, exit=0, 18분 53초) |
| 2026-10-09~12 | HW4: v2.5 NEW/known·이력 | Claude Cowork, 화면 표시명 Fable 5.1 | `--known`/`--new-only`, `--runs`, `verify`, `known_errors.txt` 초안 | D8(known 목록은 메시지 단위로 승인), 목록 내용 승인 | 서버 실제 실행(17분 56초) → SUCCESS, NEW=0 known=11. 서버 `runs.csv` 행 대조 |
| 2026-10-20 | v2.6 + 서버 엣지 시험 T0~T7 | 안내서 `SERVER_TESTS.md` 작성: AI(중간 보고서 기준 Fable 5.1, 화면 표시명) | v2.6(Ctrl+C → INTERRUPTED, evalstamp), 시험 안내서 | D7(Ctrl+C면 알림 없이 이력만), D9(known 바뀌면 재검사 전 경고) | 시험 결과 문서. **실행 주체는 미확인**: 중간 보고서는 "본인이 서버에서 실행·캡처"라고 적었지만, 서버 시험 결과 문서에는 "제가 키보드로 Ctrl+C를 누를 수 없어서…" 같이 에이전트가 실행한 듯한 문장이 있다. 사용자 확인 필요 |
| 2026-10-21~22 | 결함 3건 수정, 고정 세트 26건, 로그 자동 보관 | Claude 세션(설정 모델 `claude-opus-5-5`), PC의 VS Code Claude Code(서버 ssh 가능) | 결함 수정(없는 로그 exit 2, `--known` 경고, 명령 이름으로 profile 추정), `tests/edge_cases.sh`, `tools/pull_synth_logs.sh`, 서버 합성 5회 실행(사용자 요청) | D10(마스킹 범위는 계정 디렉터리만), 고정 세트 기대값은 사람이 grep으로 먼저 셈 | eval 0/26, 합성 5회 결과, 오류를 넣은 회차마다 원복 후 `cmp`로 원본과 같음 확인 |
| 2026-10-26 | 중간 보고서 제출 전 검증 | Claude Cowork(`검증기록_1026.md`) | ZIP 재실행, 비밀값 grep 결과표 | 제출 여부 | **미확인**(검증표는 AI가 작성. 사람이 다시 확인한 기록은 없음) |
| 2026-10-20~30 | HW5: 웹앱(대시보드 → 알림 수신 v2.0) | Claude Cowork(Fable 5.1). 헤드리스 Chromium(Playwright)으로 검증. 서버 시험은 지시문을 받은 Claude Code가 실행 | `web/index.html`(정적 1장), `web/README.md`, 가짜 ntfy 서버(`fake_ntfy.py`, 이 저장소에는 없음) | 웹은 토픽 구독자 역할만, 토픽은 브라우저에만 저장, 로그는 브라우저 밖으로 안 보냄, AI API 키를 브라우저에 두지 않음 | Vercel 배포(GitHub 웹 업로드 → Import, 2026-10-29 첫 배포, 10-30 재배포)는 사람이 함. 서버 `runs.csv` 숫자와 웹 카드 숫자 대조, 폰 수신 |
| 2026-10-22 | 서버 시험 2(cocotb, v2.7) 지시문 | 지시문 대상: VS Code Claude | 지시문 `VSCODE_서버시험2_cocotb_지시문.md` | **미확인** | **미확인**: 실행했는지, 결과가 어디 있는지 문서에 없다. 또 커밋 a45d929 메시지에는 "midterm v2.7"이라고 되어 있지만 `sim_notify.py` 머리말은 v2.6이다 |
| 2026-12-11 | 기말: 패키지 v3.0 · 웹 v3.0 · 문서 | Orca 멀티 에이전트 IDE의 Claude Code 워커들(`final-pkg`, `final-web`, `final-docs`), 모두 `claude-opus-5-5` | Windows 호환, `examples`·`verify_examples`, README·CHANGELOG, 안내 사이트·`judge.js` 이식·parity/smoke, 이 문서·`SAFETY.md`·`MAINTENANCE.md`·`tools/make_release.py`, 실제 DC 로그 2개 마스킹 | 판정 규칙을 바꾸지 않는다는 조건, 탭 구성, 무엇을 공개할지(설계명·캡처 등), 이력 처리 방식 | eval·verify_examples·parity·smoke 통과 후 병합, 배포 |
| 2026-12-11~13 | 사용자 테스트 키트 · 테스터별 로그 · 가상 시연 · v3.1 | 같은 Orca 워커(`final-usertest`, `usertest-blocks`, `virtual-pilot`), `claude-opus-5-5` | `docs/user_test/` 양식, 테스터 로그 4개 합성·가림·정답지, 가상 사용자 역할 시연(V01~V17, **사용자 결과 아님**), V01~V16 수정 | 과제 선택, 모집, 무엇을 고치고 보류할지, 코너 이름도 가림(V16) | CLI·웹 판정 일치, 공개·배포 |
| 2026-12-16 | 외부 사용자 테스트 1~3차 · v3.2~v3.4 · 교수 피드백 반영 v3.5 | Claude Code `claude-opus-5-5` (총괄 세션) | 테스터 캡처·메모 판독, 기록표 작성, 캡처 가림, F01~F12 원인 추정·구현, 시험·배포 명령 실행, 중간·HW5 피드백 항목 대조와 7건 구현 | AI가 대신 수행한 결과는 사용자 결과로 쓰지 않기, 정답 알려 주지 않기, 고칠 항목·3차 진행, 피드백 반영 범위·판정 규칙 변경 | 사람(진행자)이 4명 세션 진행. 서버 사본 교체 전 백업 |
| 2026-12-18 | 4차 사용자 재확인 (v3.5) | Claude Code `claude-opus-5-5` (총괄 세션) | 재확인할 수정·과제 제안, 테스트 폴더·단계별 안내 준비, 캡처 판독, 토픽이 보인 캡처 3장 가림, 기록 정리, '놓친 알림 0건'의 원인을 코드로 확인 | 범위(UVM 등 다른 툴 로그는 목적 밖), 테스터(U3) 선정 | 진행·캡처는 사람. 도움 없이 혼자 수행했는지, U3의 답, 연결 끊김 경위는 진행자가 확인 |

## 2. AI에게 맡기지 않은 것 (설계로 막은 것)

- **판정**: SUCCESS/FAIL은 `sim_notify.py`의 규칙(`PROFILES`, `classify`, `finish`)만으로 정한다. AI는 판정에 관여하지 않는다(D4).
- **무해 에러 승인**: `known_errors.txt`에 넣을지 말지는 사람이 정한다(D5, D8). AI는 후보만 제안할 수 있다.
- **원인 분석의 범위**: AI는 `triage` 발췌만 받아 원인 후보 1~3개와 근거 줄 번호만 낸다. 발췌를 밖으로 보낼지, 어디까지 가릴지(`--mask`)는 사람이 정한다(D6, D10).
- **비밀값**: 웹훅 URL과 ntfy 토픽은 AI 대화·코드·저장소에 넣지 않는다(`CLAUDE.md` 규칙 1·7).

원인 후보 결과(사람이 확정): CMD-015는 후보 1이 맞았다(근거 6896줄). PWR-201은 후보 1이 맞았다(사람 확인: 이 플로우는 SAIF를 만들지 않음). top-3 일치 2/2. 출처는 `SKILL.md` 완료 기준과 `EVIDENCE.md`.

## 3. AI 답을 사람이 바로잡은 기록 (예)

| 언제 | AI 답 | 확인 방법 | 결과 |
|---|---|---|---|
| HW2 9/29 | Haiku 4.5: "exit 0/1이 로그에 있다", "완전 구현·검증됨" | 로그 grep 0건, 실행 기록 없음 | 근거 삭제. 재요청 때 "[파일:줄] 원문 인용, 없으면 '미확인'"을 붙임 |
| HW2 9/29 | Haiku 4.5: 7,188줄 DC 로그의 첫 에러 6899줄, 9개 | grep | 실제로는 1395줄, 11개 → "읽어서 세기" 대신 코드 실행 결과로 받기로 함 |
| HW2 → 10/20 | 근거로 든 "VCS 문서 UVM 1.2 Reporting 섹션" | VCS/VCSi User Guide L-2016.06 목차 확인 | 그런 섹션 없음 → 출처 삭제, 설계 근거는 D4로 유지 |
| HW3 | Xcelium 로그에서 SUCCESS 오판 | 스킬의 검산 단계(tail 대조) | xcelium 프로파일 추가 |

## 4. 외부 출처 · 사용한 도구

| 대상 | 쓴 곳 | 비고 |
|---|---|---|
| ntfy (공개 서버 ntfy.sh, 문서 https://docs.ntfy.sh/) | 알림 전송(HTTP POST, `Title`/`Priority`/`Tags` 헤더), 웹앱 구독(`/<topic>/json?poll=1`, `/<topic>/sse`) | 이번 작업에서는 링크가 열리는지 다시 확인하지 않음 |
| Slack Incoming Webhooks | `--channel slack` (JSON `{"text": ...}`) | 실제 Slack 전송 기록: **미확인**(실제 수신 기록은 ntfy뿐) |
| Discord Webhooks | `--channel discord` (JSON `{"content": ...}`, 2000자 제한 → `MAX_CHARS=1900`) | 실제 Discord 전송 기록: **미확인** |
| Python 표준 라이브러리 | `argparse`, `urllib.request`, `ssl`, `subprocess`, `csv`, `json`, `re`, `hashlib`, `zipfile` | 외부 패키지 없음(`CLAUDE.md` 규칙 6) |
| Synopsys Design Compiler N-2017.09-SP2 | 실제 합성 로그(`tests/logs/dc_real_*.log`, 마스킹본) | 로그 안의 `RM-Info` 스크립트는 연구실 합성 플로우의 일부. 툴과 스크립트는 저장소에 없음 |
| Vercel, GitHub | 웹앱 배포(https://simnotifydashboard.vercel.app) | 배포는 사람이 함 |
| Playwright(헤드리스 Chromium) | HW5 웹앱 검증 | 배포본에는 없음 |
| 수업 자료 Chapter 1~4, 과제 안내문, 기말 안내 PDF | 구조(지침/스킬 분리, 검산, 완료 기준) | 과제 폴더에 있음. 저장소에는 없음 |

라이선스: 2026-12-14 MIT `LICENSE`를 추가했다(사용자 결정). 대상은 sim_notify의 코드·문서·합성 예시 로그뿐이고, EDA 툴은 각 회사의 상용 제품으로 패키지에 들어 있지 않다.

## 5. 미확인 목록 (중간 이전 기록)

기말 단계(12/11~)의 모델은 위 표대로 모두 `claude-opus-5-5`로 확인했다. 아래는 중간 이전 문서에 근거가 없어 그대로 남긴 항목이다.

1. 2026-09-30 v2.4 작업에 쓴 모델 이름.
2. 2026-10-20 서버 시험을 실제로 누가 실행했는지(사람인지 에이전트인지). 문서끼리 표현이 다르다.
3. cocotb 서버 시험 2(v2.7)를 실행했는지, 그리고 v2.7과 저장소의 v2.6 머리말 중 어느 쪽이 맞는지.
4. 커밋 a45d929(2026-12-11, 작성자 전경욱)를 만들 때 AI가 관여했는지.
5. `검증기록_1026.md`의 결과를 사람이 다시 확인했는지.
