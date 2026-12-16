# sim_notify — 시뮬레이션·합성이 끝나면 판정해서 알려 주는 알리미 (v3.5)

긴 EDA 작업(VCS·Xcelium 시뮬레이션, Design Compiler 합성)이 끝나면 **로그를 규칙으로 판정**해서
휴대폰·데스크탑으로 **알림 1건**을 보냅니다. 터미널을 지켜보거나 수천 줄짜리 로그를 직접 열어
"이번에 새로 생긴 에러가 있나"를 찾지 않아도 됩니다.

- 파일 하나(`sim_notify.py`), Python 표준 라이브러리만 사용 → `pip install` 없이 연구실 서버에서 바로 실행
- 웹훅이 없어도 동작(알림 대신 화면 출력) → **서버·인터넷 없이 로컬에서 먼저 체험 가능**
- 웹 대시보드: <https://simnotifydashboard.vercel.app> (알림 실시간 구독, 실행 이력, 브라우저 안 로그 판정)

## 목차
1. [무엇을 해 주나](#1-무엇을-해-주나) · 2. [누가 쓰나](#2-누가-쓰나) · 3. [사용 조건](#3-사용-조건)
4. [5분 체험 (웹훅 없이)](#4-5분-체험-웹훅-없이) · 5. [입력 슬롯](#5-입력-슬롯) · 6. [실제 사용 (Linux 서버)](#6-실제-사용-linux-서버)
7. [결과 읽는 법](#7-결과-읽는-법) · 8. [문제 해결 FAQ](#8-문제-해결-faq) · 9. [파일 구조](#9-파일-구조) · 10. [더 읽을 문서](#10-더-읽을-문서)

---

## 1. 무엇을 해 주나

| 단계 | 하는 일 |
|---|---|
| ① 실행·감시 | `run`: 명령(`make sim`, `dc_shell -f …`)을 감싸 실행하며 출력을 로그로 저장 / `watch`: 이미 도는 작업의 로그를 감시 |
| ② 판정 | 로그를 시뮬레이터별 규칙(프로파일 `vcs`·`xcelium`·`dc`)으로 읽어 에러·경고 줄 수를 셈. **종료 코드가 0이어도 에러 줄이 있으면 FAIL** |
| ③ NEW / known 분류 | 사람이 승인한 "알고 있는 에러" 목록(`known_errors.txt`)에 맞는 줄은 known, 나머지는 NEW. `--new-only`면 NEW가 있을 때만 FAIL |
| ④ 알림 1건 | ntfy / Slack / Discord 웹훅으로 `SUCCESS/FAIL + exit 코드 + 에러 수 + 로그 마지막 8줄`만 전송 (로그 전문은 보내지 않음) |
| ⑤ 기록 | `--runs runs.csv`에 실행마다 1행(판정과 전송 성공 여부를 별도 열). `verify`로 이력 검사 |
| ⑥ (선택) 원인 후보 | `triage`: 첫 에러 앞뒤 몇 줄만 줄 번호와 함께 발췌 → AI에 붙여 원인 후보만 받기. **판정은 AI가 하지 않음** |

알림 예 (Design Compiler, 알려진 에러 2개 + 새 에러 1개):
```
❌ [syn_demo/dc] FAIL  exit=0  time=00:18:53
errors=3 (NEW=1 known=2)  warnings=2
NEW errors:
  Error: Cannot find the file './rtl/mac_unti.v'. (VER-41)
… 로그 마지막 8줄 …
```

## 2. 누가 쓰나
- 연구실 Linux 서버에서 VCS/Xcelium 시뮬레이션이나 Design Compiler 합성을 **몇십 분~몇 시간** 돌리는 대학원생
- 매번 생기는 "알고 있는 에러"(예: SAIF 없음, DFT 미사용) 때문에 로그의 에러 개수만으로는 성공/실패를 알 수 없는 사람
- 서버에 pip 설치 권한이 없거나, 서버 Python이 오래된(3.6) 환경

## 3. 사용 조건

| 항목 | 조건 |
|---|---|
| OS | Linux(연구실 서버, bash/tcsh), macOS, Windows 10/11 (PowerShell·cmd·Git Bash) |
| Python | **3.6 이상** (서버 벤더 Python 3.6, 로컬 3.12·3.14에서 확인). 표준 라이브러리만 사용 |
| 설치 | 없음. 저장소(또는 ZIP)를 받아 `sim_notify.py`를 실행 |
| 네트워크 | 체험·판정(`check`/`triage`/`verify`)은 **불필요**. 알림 전송 시 서버에서 웹훅 주소(예: `https://ntfy.sh`)로 HTTPS 나가는 연결 필요 |
| 권한 | 일반 사용자 권한. 로그는 **읽기만** 함(수정·삭제 안 함). 쓰는 파일: `--log`로 지정한 로그(run 모드), `runs.csv`, 전송 실패 시 `pending_notify.json` |
| 비밀값 | 웹훅 URL·ntfy 토픽은 **환경변수로만** 넣음. 코드·문서·캡처에 남기지 말 것 |
| 셸 스크립트 | `tests/edge_cases.sh`, `tests/dummy_sim.sh`는 POSIX 셸 전용(Linux/macOS, Windows는 Git Bash). 나머지는 OS 무관 |

> 아래 명령의 `python`은 여러분의 Python 3 실행 이름입니다. Linux 서버에서는 보통 `python3`, Windows에서는 `python` 또는 `py`.

## 4. 5분 체험 (웹훅 없이)

서버·EDA 툴·인터넷 없이, 저장소에 들어 있는 **합성 예시 로그**로 확인합니다. 모든 명령은 저장소 최상위 폴더에서 실행합니다.

ZIP으로 받았다면 먼저 풉니다. `unzip`이 없으면(예: Ubuntu·WSL 기본 설치) Python으로 풀 수 있습니다.
```sh
unzip sim_notify_v3.5.zip                         # 또는: python3 -m zipfile -e sim_notify_v3.5.zip .
                                                  # Windows: 탐색기에서 '압축 풀기' 또는 PowerShell Expand-Archive
```

```sh
cd sim_notify_v3.5                  # ZIP이면 이 이름, git clone이면 sim_notify
                                    # Windows '압축 풀기'는 sim_notify_v3.5\sim_notify_v3.5\ 처럼 한 번 더 감쌀 수 있음:
                                    # dir(Windows) / ls 로 sim_notify.py 가 보이는 폴더인지 먼저 확인
python sim_notify.py --version      # -> sim_notify 3.5.0

# ① 판정만 하기 (아무것도 보내지 않음)
python sim_notify.py check --log examples/01_sim_pass/sim.log
#   -> profile=vcs done_marker=yes errors=0 warnings=0 -> SUCCESS
python sim_notify.py check --log examples/02_sim_fail/sim.log
#   -> profile=vcs done_marker=yes errors=2 warnings=1 -> FAIL
#        ERR: L6: UVM_ERROR @ 2400: ...       (L6 = 로그의 6번째 줄)

# ② 알고 있는 에러만 있는 합성 로그: 목록 없이 / 목록과 함께
python sim_notify.py check --log examples/03_syn_known_only/syn.log
#   -> ... errors=2 warnings=2 -> FAIL
python sim_notify.py check --log examples/03_syn_known_only/syn.log --known examples/known_errors.txt --new-only
#   -> ... errors=2  new=0 known=2 warnings=2 -> SUCCESS

# ③ 새 에러가 섞인 합성 로그
python sim_notify.py check --log examples/04_syn_new_error/syn.log --known examples/known_errors.txt --new-only
#   -> ... errors=3  new=1 known=2 warnings=2 -> FAIL
#        NEW  : L10: Error: Cannot find the file './rtl/mac_unti.v'. (VER-41)

# ④ 실제 실행처럼: 가짜 툴(fake_sim.py)을 run 모드로 감싸기 -> 알림 내용이 화면에 출력됨
python sim_notify.py run --name syn_demo --log demo.log --known examples/known_errors.txt --new-only --runs runs.csv -- python examples/fake_sim.py examples/04_syn_new_error/syn.log 0
#   -> [sim_notify] SIM_NOTIFY_WEBHOOK not set -> printing only
#      ❌ **[syn_demo/dc] FAIL**  exit=0  time=00:00:00 ...
python sim_notify.py verify --runs runs.csv      # -> [verify] 1 rows, 0 problem(s)

# ⑤ 기대 출력과 자동 대조 (7개 예시 전부)
python examples/verify_examples.py               # -> examples: 7 / 7 match expected output
```

- 각 예시의 입력 로그·known 목록·명령·기대 출력은 [examples/README.md](examples/README.md) 표에 있습니다.
- Windows 콘솔(cp949)에서는 ✅/❌ 아이콘이 `?`로 보일 수 있습니다. 판정·전송에는 영향 없습니다.
- 체험 후 생긴 `demo.log`, `runs.csv`는 지워도 됩니다.

판정 규칙 회귀 시험(고정 로그 세트)도 같은 방식으로 돌릴 수 있습니다.
```sh
python tests/eval.py
#   (행별 표) ...
#   misjudgements: 0 / 12 run (14 skipped: log not shipped)
#   evalstamp NOT written: 9 --known row(s) skipped, the known list was not fully re-checked
sh tests/edge_cases.sh          # POSIX 셸 전용. Windows Git Bash에서 python3가 없으면: PY=python sh tests/edge_cases.sh
```
- **정상 결과는 `misjudgements: 0`** 입니다.
- `SKIPPED` 14행은 공개하지 않는 실제 연구실 로그 행이라 통과로 세지 않습니다(실패 아님).
- 마지막 `evalstamp NOT written …` 줄도 ZIP·공개 저장소에서는 **정상**입니다. known 목록이 걸린 실제 로그 행이 빠져 있으니 "목록 전체를 다시 검증했다"는 도장(`known_errors.txt.evalstamp`)을 찍지 않는다는 뜻입니다. 실제 로그가 모두 있는 연구실 PC에서만 `evalstamp written`이 나옵니다.

## 5. 입력 슬롯

### 명령(모드)
| 모드 | 용도 | 예 |
|---|---|---|
| `run` | 명령을 감싸 실행 → 끝나면 판정·알림 | `python3 sim_notify.py run --name npu_sim --log sim.log -- make sim` |
| `watch` | 이미 도는 작업의 로그 감시 (완료 마커·PID 종료·timeout) | `python3 sim_notify.py watch --name npu_sim --log sim.log --pid 12345` |
| `check` | 판정만 (전송 없음) | `python3 sim_notify.py check --log sim.log` |
| `triage` | 첫 에러 발췌(줄 번호 포함, 전송 없음) | `python3 sim_notify.py triage --log sim.log --first 3 --context 5` |
| `test` | 테스트 알림 1건 전송 (설정 확인) | `python3 sim_notify.py test` |
| `verify` | 실행 이력 CSV 검사 | `python3 sim_notify.py verify --runs runs.csv` |

### 옵션과 환경변수
| 슬롯 | 필수/선택 | 기본값 | 쓰는 모드 | 예 / 설명 |
|---|---|---|---|---|
| `-- <명령>` | **run 필수** | – | run | `-- make sim`, `-- dc_shell -topo -f script/dc.tcl`. `--` 뒤는 그대로 실행 |
| `--log` | check·triage·watch **필수**, run 선택 | `sim.log` (run) | 전부 | run: 출력을 저장할 새 로그 / 나머지: 읽을 로그 |
| `--name` | 선택 | `sim` | run, watch | 알림 제목에 표시 (`[npu_sim/vcs]`) |
| `--profile` | 선택 | `auto` | run, watch, check, triage | `auto`\|`vcs`\|`xcelium`\|`dc`. auto는 로그 앞부분 배너로 감지, 못 찾으면 run은 명령 이름으로 추정, 그래도 없으면 vcs |
| `--known` | 선택 | 환경변수 `SIM_NOTIFY_KNOWN` | run, watch, check | 알고 있는 에러 목록 파일 (한 줄에 정규식 1개, `#` 주석). 맞는 줄은 known |
| `--new-only` | 선택 | 꺼짐 | run, watch, check | NEW 에러가 있을 때만 FAIL (known만 있으면 SUCCESS). `--known`과 함께 사용 |
| `--runs` | 선택 | 환경변수 `SIM_NOTIFY_RUNS` | run, watch (verify는 필수) | 실행 이력 CSV. 실행마다 1행 추가 |
| `--ignore` | 선택 | 환경변수 `SIM_NOTIFY_IGNORE` | run, watch, check, triage | 정규식. 맞는 에러 줄은 **세지 않음** (known과 달리 숫자에서 빠짐). 사람이 승인한 무해 에러만 |
| `--plain` | 선택 | 꺼짐 | run, watch | 판정 없이 `DONE`만 알림 |
| `--replay` | 선택 | 꺼짐 | run, watch | (v3.5) 저장해 둔 로그를 다시 보낼 때. 알림 첫 줄에 `REPLAY`, `runs.csv`의 `source=replay` → 실제 실행 알림과 구분 |
| `--no-mask` / `--mask` | 선택 | 가림 켜짐 / 없음 (환경변수 `SIM_NOTIFY_MASK`) | run, watch | (v3.5) 알림은 **보내기 전에** `/home/<계정>`→`/home/<masked>`, `/opt/…`·`/tools/…`→`<masked>`로 가림. `--no-mask`면 그대로, `--mask`는 더 가릴 정규식 |
| `--channel` | 선택 | `auto` (환경변수 `SIM_NOTIFY_CHANNEL`) | run, watch, test | `ntfy`\|`slack`\|`discord`. auto는 웹훅 URL로 판별 |
| `--pid` | 선택 | 없음 | watch | 이 프로세스가 완료 마커 없이 사라지면 FAIL(exit=1) |
| `--interval` / `--timeout` | 선택 | 5초 / 24시간 | watch | timeout 동안 완료 마커가 없으면 hang으로 보고 FAIL(exit=124) |
| `--interactive` | 선택 | 꺼짐 | run | 기본은 명령의 stdin을 닫음(dc_shell이 프롬프트에서 멈추지 않게). 키보드 입력이 필요할 때만 사용 |
| `--first` / `--context` / `--mask` / `--out` | 선택 | 3 / 5 / 없음 / 없음 | triage | 발췌할 에러 수 / 앞뒤 줄 수 / 가릴 정규식(예: `'/home/[^/]+'`) / 저장 파일 |
| `SIM_NOTIFY_WEBHOOK` | 선택 (없으면 화면 출력) | 없음 | run, watch, test | `https://ntfy.sh/<topic>`, Slack·Discord 웹훅 URL. **코드·문서에 쓰지 말 것** |
| `SIM_NOTIFY_CHANNEL` | 선택 | `auto` | run, watch, test | `--channel`과 같음 |
| `SSL_CERT_FILE` | 선택 | 자동 탐색 | 전송 시 | 벤더 Python에 CA 인증서가 없을 때 (`/etc/pki/tls/certs/ca-bundle.crt` 등) |
| `SIM_NOTIFY_INSECURE=1` | 선택 (최후 수단) | 꺼짐 | 전송 시 | HTTPS 인증서 검증 생략 |

## 6. 실제 사용 (Linux 서버)

### 6-1. 알림 받을 곳 정하기 (ntfy 예)
1. 휴대폰에 ntfy 앱 설치(또는 브라우저에서 <https://ntfy.sh> / 웹 대시보드 0번 섹션).
2. **남이 추측하기 어려운 토픽 이름**을 정해 구독합니다. 공개 ntfy 토픽은 이름만 알면 누구나 읽고 보낼 수 있습니다.
3. 서버에 환경변수로만 넣습니다(아래). 스크립트·저장소에 쓰지 않습니다.

Slack·Discord는 각 서비스에서 Incoming Webhook URL을 만들어 같은 변수에 넣으면 채널이 자동 판별됩니다.

### 6-2. 서버에 복사하고 설정 확인
```sh
# 저장소의 sim_notify.py 와 known_errors.txt 를 서버 작업 폴더로 복사 (scp 등)
# bash
export SIM_NOTIFY_WEBHOOK="https://ntfy.sh/<topic>"
# tcsh
setenv SIM_NOTIFY_WEBHOOK "https://ntfy.sh/<topic>"
setenv SSL_CERT_FILE /etc/pki/tls/certs/ca-bundle.crt     # 벤더 Python이 인증서 오류를 낼 때만

python3 sim_notify.py --version   # -> sim_notify 3.5.0  (서버에 실제로 올라간 판 확인. 알림 두 번째 줄 끝과 runs.csv version 열에도 찍힘)
python3 sim_notify.py test        # -> [sim_notify] sent via ntfy (HTTP 200) + 휴대폰 알림 1건
```
로그인 셸 설정(`~/.cshrc`, `~/.bashrc`)에 넣으면 매번 칠 필요가 없지만, 그 파일을 다른 사람과 공유하지 마세요.

### 6-3. 시뮬레이션·합성 감싸기
```sh
# 시뮬레이션
python3 sim_notify.py run --name npu_sim --log sim.log --runs runs.csv -- make sim

# Design Compiler 합성: 알고 있는 에러 목록 + NEW만 실패로
python3 sim_notify.py run --name syn_top --profile dc --log ./logs/all.log \
    --known known_errors.txt --new-only --runs runs.csv -- dc_shell -topo -f script/dc.tcl

# 이미 돌고 있는 작업 (로그 파일과 PID를 알 때)
python3 sim_notify.py watch --name npu_sim --log sim.log --pid 12345 --runs runs.csv
```
- 오래 걸리면 `nohup … &`나 `screen`/`tmux` 안에서 실행하세요. 터미널을 닫아도 끝나면 알림이 옵니다.
- DC처럼 처음 출력이 늦게 나오는 툴은 `--profile dc`를 명시하는 것이 안전합니다.

### 6-4. known 목록 만들기
1. 처음에는 `--known` 없이 돌려 `check`로 에러 줄을 봅니다.
2. 원인을 이해하고 **무시해도 된다고 사람이 판단한** 에러만 메시지 단위 정규식으로 한 줄씩 추가하고, 옆에 이유를 `#`로 적습니다. (예: `PWR-201   # 이 플로우는 SAIF를 만들지 않음`)
3. 목록을 바꾸면 `python3 tests/eval.py`를 다시 돌립니다. 저장소의 `known_errors.txt`는 고정 세트로 검증된 뒤 `known_errors.txt.evalstamp`가 생기며, 이후 목록이 바뀌면 경고가 뜹니다.

### 6-5. (선택) 원인 후보를 AI에 묻기
```sh
python3 sim_notify.py triage --log ./logs/all.log --first 3 --context 5 --mask '/home/[^/]+' --out excerpt.txt
```
`excerpt.txt`만 AI에 붙이고 "에러별 원인 후보 1~3개 + 근거 줄 번호"만 요청합니다. 계정명·경로·RTL 신호명을 내보낼지는 사람이 `--mask`로 정합니다.

### 6-6. 웹 대시보드
<https://simnotifydashboard.vercel.app> — 같은 ntfy 토픽을 입력하면 알림을 실시간으로 받고, `runs.csv`를 올려 이력·검사를 보고,
로그를 브라우저 안에서 판정할 수 있습니다(로그는 서버로 전송되지 않음). 로컬 실행: `web/index.html`을 브라우저로 열기. 자세한 내용은 [web/README.md](web/README.md).

## 7. 결과 읽는 법

### `check` 출력
```
profile=dc done_marker=yes errors=3  new=1 known=2 warnings=2 -> FAIL
  NEW  : L10: Error: Cannot find the file './rtl/mac_unti.v'. (VER-41)
  KNOWN: L16: Error: Cannot open SAIF file '../sim/npu_top.saif'. (PWR-201)
```
| 항목 | 뜻 |
|---|---|
| `profile` | 적용된 규칙 세트 (vcs / xcelium / dc) |
| `done_marker` | 로그에 정상 완료 표시(`$finish`, `--- UVM Report Summary ---`, `Thank you...` 등)가 있는가. **없으면 FAIL** (중간에 죽었을 수 있음). v3.5부터 로그 **전체**에서 찾음(완료 뒤에 후처리 출력이 20줄 넘게 붙어도 인식, 그때는 `note: done marker at L…` 줄로 알려 줌) |
| `errors` / `warnings` | 에러·경고 줄 수. UVM 요약 줄(`UVM_ERROR :    0`)·`no error` 문장은 세지 않음 |
| `new` / `known` | `--known`을 줬을 때 목록 밖 / 목록 안 에러 수 |
| `-> SUCCESS/FAIL` | 기본: 에러 0 + 완료 마커 → SUCCESS. `--new-only`: NEW 0 + 완료 마커 → SUCCESS |
| `UNCLASSIFIED:` | (v3.5) UVM 요약의 `UVM_ERROR`+`UVM_FATAL` 수가 실제로 찾은 UVM 에러 줄 수와 다름. 남는 수는 **미분류 에러**로 NEW에 더하고, 수가 다르면 known 목록과 상관없이 FAIL (에러가 다른 파일로 빠졌거나 로그가 잘렸을 수 있음) |
| `ERR:` / `NEW  :` / `KNOWN:` | 센 에러 줄 (목록 미사용 / NEW / known) |
| `L10:` | 그 에러가 로그의 몇 번째 줄인지(1부터). 웹 대시보드의 `L10:`과 같음. 앞뒤 문맥은 `triage`로 봄 |

### `triage` 출력
```
# triage excerpt: syn.log profile=dc errors=3, showing first 1 (context +/-3)
--- error at line 10 ---
     7   analyze -format verilog { ./rtl/mac_unti.v ./rtl/npu_top.v }
    10>> Error: Cannot find the file './rtl/mac_unti.v'. (VER-41)
```
`errors=3`은 로그 전체의 에러 줄 수, `showing first 1`은 그중 발췌한 개수입니다(`--first`). `>>`가 에러 줄입니다.

### `run` / `watch` 알림
`[이름/프로파일] SUCCESS|FAIL|DONE  exit=<종료코드>  time=<걸린 시간>` (+ `REPLAY`) + `errors=… (NEW=… known=…)  v3.5.0`(보낸 sim_notify 판) + NEW 에러 최대 3줄 + 로그 마지막 8줄. 경로는 보내기 전에 가립니다.
run 모드 판정은 **종료 코드 + 에러 줄**로 합니다(종료 코드 0이어도 에러 줄이 있으면 FAIL). watch 모드는 종료 코드를 알 수 없어 0으로 가정합니다.
특수 종료 코드: `124` = watch timeout(hang), `127` = 명령을 찾을 수 없음, `1` = watch 중 PID가 완료 마커 없이 종료.

### 터미널 메시지와 파일
| 보이는 것 | 뜻 |
|---|---|
| `[sim_notify] SIM_NOTIFY_WEBHOOK not set -> printing only` | 웹훅 미설정 → 알림 내용을 화면에만 출력 (실패 아님) |
| `[sim_notify] sent via ntfy (HTTP 200)` | 전송 성공 |
| `send failed … (1/3)` → `gave up -> pending_notify.json` | 3회 재시도 후 실패. 알림 내용이 `pending_notify.json`에 남고 종료 코드 2 |
| `WARNING: known list not found` | `--known` 경로 오타 → 모든 에러가 NEW로 보고됨 |
| `WARNING: … changed since the last fixed-set eval` | known 목록이 바뀐 뒤 `tests/eval.py`를 안 돌림 |
| `runs.csv` | 실행마다 1행. `status`(판정)와 `sent`(yes / print / failed / no)는 별개. v3.5부터 새로 만든 파일에는 `version`(쓴 sim_notify 판)과 `source`(live / replay) 열이 붙음(이전 파일은 원래 열 그대로) |
| `verify` 문제 줄 | `line 6 (syn_top): status='PASS' not one of …` 처럼 **몇 번째 줄·어느 칸·어떤 값**인지 표시. 검사: 빈 칸, new+known=errors, 판정·전송값 종류, 개수 음수, exit 정수, 시간 HH:MM:SS, 시각 형식, 프로파일 |
| Ctrl+C | 알림 없음, `runs.csv`에 `INTERRUPTED`, exit 130, sent=no |

### 종료 코드 (스크립트에서 쓸 때)
| 모드 | 0 | 그 외 |
|---|---|---|
| check / triage | 판정·발췌를 출력함 (**SUCCESS/FAIL은 출력 텍스트로 구분**) | 2 = 로그 없음 |
| run / watch / test | 알림 전송 성공 또는 화면 출력 | 2 = 전송 실패(pending 남김), 130 = Ctrl+C |
| verify | 문제 0 | 1 = 문제 있음 / 파일 없음 |

## 8. 문제 해결 FAQ

**Q. `python3`를 찾을 수 없다고 나와요 (Windows).** `python` 또는 `py`로 실행하세요. Microsoft Store 안내 창이 뜨면 그 `python3`는 가짜 실행 파일입니다.

**Q. Windows에서 ✅ 대신 `?`가 보여요.** cp949 콘솔이 이모지를 못 보여 주는 것입니다(v3.0부터는 죽지 않고 `?`로 바꿔 출력). 판정·전송 내용은 같습니다. UTF-8로 보고 싶으면 PowerShell에서 `$env:PYTHONIOENCODING="utf-8"`.

**Q. 출력이 너무 길어요.** `check … | head -20`처럼 앞부분만 봐도 됩니다(v3.1부터 `head`가 파이프를 닫아도 traceback 없이 조용히 끝남). 특정 에러의 앞뒤 줄은 `triage`로 봅니다.

**Q. `SyntaxError`가 나요.** Python 2로 실행된 것입니다. `python3 --version`이 3.6 이상인지 확인하세요.

**Q. 알림이 안 와요.** ① `python3 sim_notify.py test`로 먼저 확인 ② `printing only`가 보이면 `SIM_NOTIFY_WEBHOOK`이 현재 셸에 없음(`echo $SIM_NOTIFY_WEBHOOK`, tcsh는 `setenv` 사용) ③ `CERTIFICATE_VERIFY_FAILED`면 `SSL_CERT_FILE`을 서버의 CA 번들로 지정 ④ 서버 방화벽이 외부 HTTPS를 막으면 전송 불가 → `pending_notify.json` 확인.

**Q. 툴은 성공했다는데 FAIL이에요.** `check`로 어떤 줄을 에러로 셌는지 보세요. 매번 나오는 무해한 에러라면 사람이 판단해 `known_errors.txt`에 추가하고 `--known … --new-only`로 실행합니다. 종료 코드 0이어도 에러 줄이 있으면 FAIL인 것은 의도된 규칙입니다(DC는 RTL 파일 이름이 틀려도 exit 0으로 끝남).

**Q. 끝났는데 `done_marker=no`로 FAIL이에요.** 로그 어디에도 완료 표시가 없습니다(v3.4까지는 마지막 20줄만 봤음). 툴이 중간에 죽었거나, 다른 시뮬레이터 형식이면 `--profile`을 맞게 지정하세요. 프로파일 규칙은 `sim_notify.py`의 `PROFILES`에 있습니다.

**Q. dc_shell이 끝나지 않고 멈춰 있어요.** run 모드는 기본으로 stdin을 닫아 스크립트 끝에서 종료되게 합니다. `--interactive`를 줬다면 빼세요. 스크립트 마지막에 `exit`가 있는지도 확인하세요.

**Q. `could not start command …`가 나와요.** `--` 뒤 명령 이름이 틀렸거나 PATH에 없습니다. exit=127로 FAIL 알림이 갑니다.

**Q. 서버 터미널에서 한글이 깨져요.** 서버 터미널이 EUC-KR일 수 있습니다. `sim_notify.py`는 ASCII만 쓰므로 동작에는 문제가 없습니다.

**Q. 로그를 바꾸거나 지우나요?** 아니요. 읽기만 합니다. run 모드에서 `--log`로 지정한 파일은 **새로 만들어 덮어쓰므로** 기존 로그 이름을 주지 마세요.

## 9. 파일 구조
```
sim_notify.py              본체 (단일 파일, stdlib, Python 3.6+, ASCII 소스)
known_errors.txt           연구실 DC 플로우용 known 목록 (사람 승인, 메시지 단위 정규식)
README.md                  이 문서
CHANGELOG.md               버전 이력
CLAUDE.md                  프로젝트 규칙 (AI 작업 지침)
skills/sim-notify/SKILL.md 판정 규칙·절차·사람이 정한 결정 (Claude Skill)
examples/                  공개용 합성 예시: 입력 로그, known 목록, 명령, 기대 출력, verify_examples.py
tests/eval.py              고정 로그 세트 회귀 시험 (오판정 0이 완료 기준)
tests/logs/                고정 세트 로그 + expected.tsv
tests/edge_cases.sh        엣지 케이스 8건 (POSIX 셸)
tests/dummy_sim.sh, fake_webhook.py   더미 시뮬레이션, 로컬 가짜 웹훅 서버
tools/                     합성 로그 자동 보관 스크립트 (연구실 PC용)
web/                       웹 대시보드 (정적 단일 페이지)
docs/                      AI 사용 기록, 안전·복구 기준, 유지관리, 외부 사용자 테스트
```

## 10. 더 읽을 문서
- [examples/README.md](examples/README.md) — 예시 입력·기대 출력 표
- [skills/sim-notify/SKILL.md](skills/sim-notify/SKILL.md) — 판정 규칙, 절차, 사람이 정한 결정(D1~D10), 알려진 한계
- [CHANGELOG.md](CHANGELOG.md) — 버전 이력
- [docs/AI_USAGE.md](docs/AI_USAGE.md) — AI 사용과 출처 기록
- [docs/SAFETY.md](docs/SAFETY.md) — 권한·개인정보·실패 복구 기준
- [docs/MAINTENANCE.md](docs/MAINTENANCE.md) — 배포와 유지관리
- [docs/user_test/](docs/user_test/) — 외부 사용자 테스트 기록과 반영 내역
- [web/README.md](web/README.md) — 웹 대시보드

## 알려진 한계
- 프로파일은 vcs / xcelium / dc 세 가지. 실제 로그로 검증한 것은 Design Compiler뿐이고 VCS·Xcelium은 형식을 맞춘 합성 로그로 검증했습니다.
- known 분류는 사람이 만든 목록에 의존합니다. 새 에러가 우연히 known 패턴에 맞으면 놓칩니다.
- watch 모드는 종료 코드를 알 수 없어 0으로 가정합니다(로그 에러 수가 유일한 실패 신호).
- 툴만 SIGINT를 받으면(알리미는 못 받으면) 사용자 중단이 아니라 FAIL로 알립니다.

## 라이선스
sim_notify 자체(코드, 문서, 합성 예시 로그)는 [MIT 라이선스](LICENSE)입니다. 자유롭게 쓰고 고쳐서 배포해도 되며, 저작권 표시만 남겨 주세요.
Design Compiler, VCS, Xcelium 같은 EDA 툴은 각 회사의 상용 제품이고 이 패키지에 들어 있지 않습니다. 쓰려면 소속 기관의 라이선스가 필요합니다.
