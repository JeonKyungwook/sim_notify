# sim_notify — 프로젝트 지침 (Instructions)

## 목표
RTL/NPU 시뮬레이션(VCS·Xcelium 등)과 Design Compiler 합성이 끝나면 사람이 창을 보고 있지 않아도
휴대폰·데스크탑(ntfy / Slack / Discord 웹훅 중 선택)으로 "끝났음 + 성공/실패 + 에러 수 + 로그 마지막 줄"을 보내는 알리미.

## Context (환경)
- 시뮬레이션은 연구실 Linux 서버에서 셸 명령(make sim, ./run.sh 등)으로 실행된다.
- 완료 판정: (1) 명령 프로세스 종료 코드, (2) 로그의 완료 마커(`$finish`, `Simulation complete`, `UVM_REPORT`).
- 마커는 시뮬레이터 프로파일(`PROFILES`)에 정의. UVM 요약줄(`UVM_ERROR : 0`)과 `no error` 같은 문장은 에러로 세지 않는다(HW2 검증 결과).
- watch 모드는 종료 코드를 알 수 없어 0으로 가정한다 → 로그 에러 수가 유일한 실패 신호.

## 규칙 (반드시 지킬 것)
1. 웹훅 URL·토큰은 코드에 절대 쓰지 않는다. 환경변수 `SIM_NOTIFY_WEBHOOK`(채널은 `SIM_NOTIFY_CHANNEL` 또는 `--channel`) 로만 받는다.
2. 원본 시뮬레이션 로그는 읽기 전용. 알리미는 로그를 수정·삭제하지 않는다.
3. 외부 전송은 "완료 알림 1건"으로 제한. 로그 전문을 보내지 않고 마지막 8줄 + 집계만 보낸다(코드 SEND_N=8).
4. 전송 실패 시 3회 재시도 후 `pending_notify.json` 에 남기고 종료 코드 0 이외로 끝낸다(조용히 실패 금지).
5. 코드 또는 known_errors.txt를 바꾸면 `python3 tests/eval.py`(고정 로그 세트, 오판정 0), `python3 examples/verify_examples.py`(공개 예시 기대 출력 일치), `sh tests/edge_cases.sh`를 다시 돌린다. eval 통과 전에는 evalstamp 경고가 뜬다. 기대 출력(`examples/*/expected_*.txt`)은 판정 규칙을 일부러 바꿨을 때만 `--update`로 다시 만들고 diff를 사람이 확인한다.
6. 표준 라이브러리만 사용(서버에 pip 설치 권한이 없을 수 있음). 서버 python3는 3.6, 소스는 ASCII만. Linux와 Windows(cp949 콘솔) 둘 다에서 돌아야 한다: 파일은 `encoding="utf-8", errors="replace"`로 읽고, 테스트의 하위 프로세스 출력도 UTF-8로 받는다.
7. 보고서·캡처·저장소에 ntfy 토픽, 서버 계정명·호스트명, PDK 이름을 남기지 않는다(가린 뒤 사용). 실제 연구실 로그는 저장소·ZIP에 넣지 않는다.

## 사람이 정한 판정 기준·결정 (요약, 상세는 skills/sim-notify/SKILL.md '사람이 정한 것')
- 판정은 규칙(PROFILES)으로만. AI는 `triage` 발췌를 받아 원인 후보 1~3개 + 근거 줄 번호만 제시한다.
- exit 0이어도 에러 줄이 있으면 FAIL. UVM 요약줄·`no error`·스크립트 에코는 에러가 아니다.
- 무해 에러는 사람이 승인한 목록(known_errors.txt, 메시지 단위 정규식)으로만 known 처리. `--new-only`면 NEW가 있을 때만 FAIL. 발췌를 외부로 보낼 때 마스킹 여부는 사람이 정한다.
- 완료 기준: `tests/eval.py` 오판정 0건, 알림 도착과 판정 결과는 별도 기록.

## 검증 항목
- 성공 케이스: 알림에 `SUCCESS`, exit=0, error=0 이 찍히는가
- 실패 케이스: 알림에 `FAIL`, exit≠0, error 개수, 마지막 줄에 에러 문장이 보이는가
- 웹훅 서버가 없을 때: 재시도 후 pending 파일이 남는가
- Ctrl+C: 알림 없이 runs.csv에 INTERRUPTED·sent=no가 남는가
- 이력: `verify --runs runs.csv` 문제 0
