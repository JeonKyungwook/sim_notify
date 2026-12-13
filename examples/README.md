# 예시 입력과 기대 출력 (공개용 합성 예시)

여기 있는 로그는 모두 **사람이 형식만 맞춰 만든 합성 로그**입니다. 실제 연구실 로그, 서버 경로, 계정, 공정(PDK) 이름은 들어 있지 않습니다.
툴 이름·버전도 `X-0000.00` 같은 자리표시자입니다.

모든 명령은 **저장소 최상위 폴더**에서 실행합니다. `python`은 여러분의 Python 3.6+ 실행 이름(Linux는 보통 `python3`)입니다.
웹훅이 없어도 됩니다(아무것도 전송하지 않음).

## 시나리오 표

| # | 시나리오 | 입력 로그 | 사용한 known 목록 | 실행 명령 | 기대 출력 | 기대 판정 |
|---|---|---|---|---|---|---|
| 01 | 정상 완료 (VCS+UVM) | [01_sim_pass/sim.log](01_sim_pass/sim.log) | 없음 | `python sim_notify.py check --log examples/01_sim_pass/sim.log` | [expected_check.txt](01_sim_pass/expected_check.txt) | SUCCESS, errors=0 (`UVM_ERROR :    0` 요약 줄과 `no errors detected` 문장은 에러로 세지 않음) |
| 02 | 시뮬레이션 에러 (UVM_ERROR) | [02_sim_fail/sim.log](02_sim_fail/sim.log) | 없음 | `python sim_notify.py check --log examples/02_sim_fail/sim.log` | [expected_check.txt](02_sim_fail/expected_check.txt) | FAIL, errors=2 |
| 03a | 합성: 알려진 에러만 있음 + known 목록 | [03_syn_known_only/syn.log](03_syn_known_only/syn.log) | [known_errors.txt](known_errors.txt) | `python sim_notify.py check --log examples/03_syn_known_only/syn.log --known examples/known_errors.txt --new-only` | [expected_check_known.txt](03_syn_known_only/expected_check_known.txt) | SUCCESS, errors=2 (NEW 0, known 2) |
| 03b | 같은 로그, known 목록 없이 | [03_syn_known_only/syn.log](03_syn_known_only/syn.log) | 없음 | `python sim_notify.py check --log examples/03_syn_known_only/syn.log` | [expected_check_noknown.txt](03_syn_known_only/expected_check_noknown.txt) | FAIL, errors=2 — 목록이 없으면 무해한 에러도 실패로 봄 |
| 04 | 합성: 새 에러(NEW)가 섞임 | [04_syn_new_error/syn.log](04_syn_new_error/syn.log) | [known_errors.txt](known_errors.txt) | `python sim_notify.py check --log examples/04_syn_new_error/syn.log --known examples/known_errors.txt --new-only` | [expected_check_known.txt](04_syn_new_error/expected_check_known.txt) | FAIL, errors=3 (NEW 1 = VER-41 파일 이름 오타, known 2) |
| 04t | 04의 첫 에러 발췌 (AI에 줄 부분) | [04_syn_new_error/syn.log](04_syn_new_error/syn.log) | – | `python sim_notify.py triage --log examples/04_syn_new_error/syn.log --first 1 --context 3` | [expected_triage.txt](04_syn_new_error/expected_triage.txt) | 10번째 줄 VER-41과 앞뒤 3줄 |
| 05 | run 모드, 웹훅 없음 (알림 내용 화면 출력) | 04의 로그를 [fake_sim.py](fake_sim.py)가 툴 대신 출력, 종료 코드 0 | [known_errors.txt](known_errors.txt) | `python sim_notify.py run --name syn_demo --log examples/05_run_print_only/demo.log --known examples/known_errors.txt --new-only -- python examples/fake_sim.py examples/04_syn_new_error/syn.log 0` | [expected_run.txt](05_run_print_only/expected_run.txt) | 알림 `FAIL exit=0` — 종료 코드가 0이어도 NEW 에러가 있으면 FAIL |

명령과 기대 출력 파일의 대응은 [cases.tsv](cases.tsv)에 기계가 읽는 형태로 있습니다.

## 기대 출력과 자동 대조
```sh
python examples/verify_examples.py
#   01_check_pass      OK    exit=0 (expect 0)  01_sim_pass/expected_check.txt
#   ...
#   examples: 7 / 7 match expected output
```
- 각 명령을 실제로 실행해 출력 전체를 `expected_*.txt`와 비교합니다. 다르면 `DIFF`와 처음 다른 줄을 보여 주고 종료 코드 1.
- 05의 걸린 시간(`time=00:00:00`)은 실행마다 다르므로 `time=<t>`로 바꿔 비교합니다. 줄바꿈(CRLF/LF)도 맞춰서 비교합니다.
- 대조할 때는 `SIM_NOTIFY_*` 환경변수를 지우고 웹훅을 비워서 실행하므로, 여러분 셸에 웹훅이 설정돼 있어도 아무것도 전송되지 않습니다.
- 05를 손으로 실행하면 `examples/05_run_print_only/demo.log`가 생깁니다(무시 대상, 지워도 됨).
- 판정 규칙(`PROFILES`)을 일부러 바꾼 경우에만 `python examples/verify_examples.py --update`로 기대 출력을 다시 만들고, **diff를 사람이 확인한 뒤** 커밋합니다.

## 손으로 확인할 때 다를 수 있는 것
- Windows 콘솔(cp949)에서는 05의 ❌ 아이콘이 `?`로 보입니다. `$env:PYTHONIOENCODING="utf-8"`이면 기대 출력과 같은 아이콘이 나옵니다.
- 05의 `time=` 값.

## 내 로그로 바꿔 해 보기
1. 내 로그로 `python sim_notify.py check --log <내 로그>`를 실행해 어떤 줄이 에러로 세어지는지 봅니다.
2. 무해하다고 **직접 판단한** 에러만 `known_errors.txt` 복사본에 메시지 단위 정규식으로 추가합니다(이유를 `#` 뒤에).
3. `--known <복사본> --new-only`로 다시 `check` 합니다.
