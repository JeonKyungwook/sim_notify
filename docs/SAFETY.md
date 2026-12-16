# 주의사항: 권한 · 개인정보 · 실패 복구 (sim_notify)

다른 연구실에서 sim_notify를 쓰기 전에 읽어 주세요. 각 항목 끝의 **근거**는 `sim_notify.py`(v2.6)에서 그 동작을 하는 함수나 옵션입니다. 2026-12-11에 코드를 읽어 확인했습니다.
`tests/edge_cases.sh` 결과도 함께 적었습니다(Windows + Git Bash + Python 3.14에서 실행. E7만 Windows에서 돌릴 수 없음, 7절 참고).

## 1. 권한

| 항목 | 내용 | 근거 |
|---|---|---|
| 설치 | `pip install`이 필요 없습니다. Python 3.6 이상의 표준 라이브러리만 씁니다. 관리자(root) 권한도 필요 없습니다. | 파일 첫 `import` 줄. `CLAUDE.md` 규칙 6 |
| 로그 읽기 | `check`, `watch`, `triage`는 로그를 **읽기만** 합니다(`open(..., errors="replace")`). 로그를 고치거나 지우지 않습니다. | `summarize`, `cmd_check`, `cmd_watch`, `cmd_triage` |
| 로그 쓰기 (주의) | **`run` 모드만** `--log`로 준 파일을 **새로 만들어 덮어씁니다**. 실행한 명령의 출력을 그 파일에 그대로 적기 때문입니다. 이미 있는 중요한 로그 경로를 `run --log`에 넣지 마세요. 툴이 자기 로그를 따로 쓰고 있다면 `watch --log`로 감시하세요. | `cmd_run`: `open(a.log, "wb")` |
| 그 밖에 쓰는 파일 | 현재 폴더의 `pending_notify.json`(전송 실패 때만), `--runs`로 준 CSV(한 줄씩 추가), `triage --out`으로 준 파일. 그 외에는 쓰지 않습니다. | `send`, `append_run`, `cmd_triage` |
| 네트워크 | 알림을 보낼 때만 웹훅 주소로 HTTPS POST를 한 번 보냅니다(실패하면 최대 3번). 방화벽에서 ntfy.sh / hooks.slack.com / discord.com의 443 포트가 막혀 있으면 전송되지 않습니다. 그래도 판정과 이력 기록은 그대로 됩니다. | `send`, `build_request` |
| 서버에서 필요한 것 | 로그 읽기 권한, 작업 폴더 쓰기 권한, 밖으로 나가는 HTTPS. 벤더 Python에 CA 인증서가 없으면 `SSL_CERT_FILE=<CA 번들 경로>`. | `ssl_context`, `CA_CANDIDATES` |
| 인증서 검사 끄기 | `SIM_NOTIFY_INSECURE=1`은 HTTPS 인증서 검사를 끕니다. 중간에서 가로챌 수 있게 되니 마지막 수단으로만 쓰고, 다 쓰면 다시 지우세요. | `ssl_context` |

## 2. 개인정보 · 비밀값

### 2.1 웹훅 주소는 환경변수로만
- 알림 주소는 환경변수 `SIM_NOTIFY_WEBHOOK`에서만 읽습니다. 명령줄 옵션으로 받지 않으므로 `ps`나 셸 이력에 주소가 남지 않습니다. 채널은 주소로 자동 판별하며, `--channel` 또는 `SIM_NOTIFY_CHANNEL`로 바꿀 수 있습니다. **근거**: `main()`의 `os.environ.get("SIM_NOTIFY_WEBHOOK")`, `detect_channel`.
- 주소를 코드, `known_errors.txt`, 보고서, 캡처, 저장소에 쓰지 마세요. 셸 설정(`~/.cshrc` 등)에 둔다면 그 파일 권한을 본인만 읽게(`chmod 600`) 해 두세요.
- 주소가 비어 있으면 알림을 보내지 않고 **화면에만 출력**합니다. 이것은 실패가 아닙니다(종료 코드 0, `runs.csv`의 `sent=print`). **근거**: `send`의 `if not webhook`.

### 2.2 알림에 실리는 내용
알림 한 건에 들어가는 것은 아래뿐입니다. 로그 전문은 보내지 않습니다(`CLAUDE.md` 규칙 3). **근거**: `build_message`, `SEND_N=8`, `MAX_CHARS=1900`.
- 제목: `[작업이름/프로파일] SUCCESS|FAIL|DONE exit=… time=…`
- 집계: errors / NEW / known / warnings
- `--known`을 쓸 때: **NEW 에러 줄 원문 최대 3줄**(줄마다 160자까지)
- 로그 **마지막 8줄**(줄마다 160자까지)

> **v3.5부터 보내기 전에 경로를 가립니다**(HW5 피드백): 알림 본문 전체에서 `/home/<계정>` → `/home/<masked>`, `/opt/…`·`/tools/…` → `<masked>`(웹 화면 가림과 같은 규칙, 기본 켜짐). `--no-mask`로 끄고, `--mask REGEX`(또는 `SIM_NOTIFY_MASK`)로 더 가릴 것을 덧붙입니다. **근거**: `mask_text`, `PATH_MASKS`, `finish`. 경로 밖의 RTL 파일·신호 이름은 그대로 나가므로, 설계 이름이 밖으로 나가면 안 되는 과제라면 `--mask '<설계명>'`을 쓰거나 `--plain`(DONE만), 사내 Slack처럼 닫힌 채널을 쓰세요.
- (v3.5) 둘째 줄 끝에 보낸 sim_notify 판(`v3.5.0`), 저장해 둔 로그를 다시 보낼 때(`--replay`)는 제목에 `REPLAY`가 붙습니다.

### 2.3 triage 발췌(AI에 줄 내용)
- `triage`는 아무 데도 보내지 않습니다. 화면과 `--out` 파일에만 씁니다. 이 발췌를 AI에 붙여 넣을지는 사람이 정합니다. **근거**: `cmd_triage`.
- `--mask REGEX`에 맞는 부분은 `<masked>`로 바뀝니다. 권장값은 `--mask '/home/[^/]+'`(계정 디렉터리만 가림)입니다. `/home/\S+`로 하면 파일 이름까지 지워져 원인 단서가 사라집니다(D10). 설계명도 가려야 하면 `--mask '/home/[^/]+|<설계명>'`처럼 직접 덧붙이세요.

### 2.4 웹앱(https://simnotifydashboard.vercel.app, `web/index.html`)
- 로그, `runs.csv`, `known_errors.txt` 파일은 브라우저 안에서만 읽습니다(`FileReader`). 서버로 보내는 코드가 없습니다.
- 바깥으로 나가는 요청은 사용자가 입력한 ntfy 서버의 그 토픽에 보내는 **읽기 요청 두 가지**뿐입니다: 이력 `fetch(…/json?poll=1…)`(v3.5부터 재연결·탭 복귀 때 마지막 알림 이후분을 같은 방식으로 다시 요청), 실시간 `EventSource(…/sse)`.
- 토픽 이름과 known 목록은 그 브라우저의 `localStorage`에만 저장됩니다. 공용 PC에서 썼다면 브라우저 사이트 데이터를 지우세요.

### 2.5 ntfy 공개 토픽의 위험
- ntfy.sh의 토픽은 **이름이 곧 비밀번호**입니다. 이름을 아는 사람은 누구나 알림을 구독할 수 있고(작업 이름, 에러 줄, 로그 끝부분이 보임) 가짜 알림을 보낼 수도 있습니다.
- `sim-test`처럼 짐작하기 쉬운 이름은 쓰지 마세요. 무작위로 길게 만드세요:
  `python3 -c "import secrets; print('sim-' + secrets.token_urlsafe(18))"`
- 토픽이 보고서나 캡처에 노출됐다면 **새 토픽으로 바꾸고**, 폰 앱과 웹앱 구독도 새 토픽으로 옮기세요(중간 프로젝트 10/20 T1에서 그렇게 했음).
- sim_notify는 ntfy 접근 토큰(`Authorization` 헤더)을 **지원하지 않습니다**(`build_request`에 해당 코드 없음). 토큰이 꼭 필요하면 Slack/Discord 웹훅을 쓰거나 사내 ntfy 서버를 쓰세요.

### 2.6 이력 파일도 개인정보입니다
- `runs.csv`의 `log` 열에는 로그의 **절대 경로**(`os.path.abspath`)가 들어갑니다. 홈 경로와 계정명이 보일 수 있으니 공유하거나 캡처하기 전에 가리세요. **근거**: `finish`, `append_run`.
- `pending_notify.json`에는 알림 본문 전체(위 2.2 내용)가 들어 있습니다. 웹훅 주소는 들어가지 않습니다.

## 3. 실패 복구 기준

| 상황 | sim_notify가 하는 일 | 종료 코드 · 기록 | 사람이 할 일 | 근거 (edge 시험) |
|---|---|---|---|---|
| 웹훅 전송 실패(네트워크, 토픽/URL 오류, 인증서) | 3번 재시도(2초 → 4초 → 6초 대기). 그래도 안 되면 현재 폴더에 `pending_notify.json`을 쓰고 `gave up` 출력 | **2**, `runs.csv`의 `sent=failed`(판정 `status`는 따로 남음) | 오류 메시지 확인(CA 오류면 `SSL_CERT_FILE`). `pending_notify.json`의 `text`가 보내지 못한 알림입니다. **자동 재전송 명령은 없으니** 필요하면 직접 보내세요. 이 파일은 다음 실패 때 **덮어써지므로** 남길 것은 옮겨 두세요 | `send`, `finish` (E8: 3회 시도, rc=2, pending 생성, `sent=failed` 확인) |
| Ctrl+C(사용자 중단) | 알림을 보내지 않음(D7) | **130**, `--runs`를 줬다면 `status=INTERRUPTED`, `sent=no` 한 줄 | `run` 모드에서는 실행 중이던 명령도 같은 Ctrl+C를 받습니다. 로그는 중단된 시점까지만 남습니다 | `main()`의 `except KeyboardInterrupt` |
| 툴만 죽음(다른 사람이 kill, 배경 실행) | 사용자 중단과 구분하지 못하고 **FAIL 알림**을 보냄 | 툴의 종료 코드 | 알림의 마지막 8줄로 원인 확인 | README '한계', T3 시도 1 |
| 로그 없음 | `check`/`triage`: `log not found` 출력 후 판정하지 않음. `run`/`watch`: 알림의 마지막 줄에 `(log file not found)` | `check`/`triage` **2** | `--log` 경로 확인 | `cmd_check`, `cmd_triage`, `summarize` (E2, E3: rc=2, traceback 없음) |
| 빈 로그 | 완료 마커가 없으니 **FAIL**(`done_marker=no`) | `check` 0, 판정 FAIL | 툴이 시작도 못 했는지 확인 | E1: `FAIL done_marker=no` |
| 멈춤(hang) | `watch`: `--timeout`초(기본 86400 = 24시간) 안에 완료 마커가 없으면 exit=124로 **FAIL**. `--pid`를 줬는데 그 프로세스가 마커 없이 사라지면 exit=1로 FAIL | 알림 1건 | **`run` 모드에는 시간 제한이 없습니다**. 오래 걸리는 작업은 `run … -- timeout 6h dc_shell …`처럼 coreutils `timeout`으로 감싸면 124로 끝나 FAIL이 됩니다. 또는 `watch --timeout`을 쓰세요 | `cmd_watch`, 고정 세트 `vcs_hang.log` |
| known 목록 오분류(새 에러가 known으로 묻힘, 또는 무해 에러가 NEW) | 목록에 맞으면 known, 아니면 NEW. 잘못된 정규식 줄은 `bad regex` 출력 후 건너뜀. 목록 파일이 없으면 `WARNING: … every error is reported as NEW` | — | 아래 4절 절차로 고치고 `tests/eval.py`를 다시 돌리세요. 목록을 바꾼 뒤 eval을 통과하기 전까지 `WARNING: … changed since the last fixed-set eval`이 뜹니다(D9) | `load_known`, `classify`, `check_known_stamp` (E4, E5 확인) |
| `runs.csv` 손상(빈 칸, 숫자 아님, 모순) | `verify --runs runs.csv`가 줄마다 문제를 출력 | 문제가 있으면 **1**, 없으면 0 | 먼저 파일을 복사해 두고, 출력된 줄만 고치세요. 복구가 어려우면 파일 이름을 바꿔 보관하세요. 다음 실행 때 머리줄부터 새 파일이 생깁니다 | `cmd_verify`, `append_run` (E6: 문제 5건 검출) |
| 알림 정보 부족(`--plain`으로 실행) | 판정 없이 DONE | — | 결과가 필요하면 `check --log …`로 나중에 판정 | `finish`의 `plain` |

## 4. known_errors.txt를 고칠 때 (오분류 대처)

1. 고칠 에러 줄을 `check --log <로그> --known known_errors.txt --new-only`로 확인합니다(줄마다 NEW/KNOWN 표시).
2. 패턴은 **코드가 아니라 메시지 단위**로 씁니다. 예: `dft_signal_defs.*CMD-015`. 그냥 `CMD-015`라고 쓰면 다른 원인의 CMD-015까지 known으로 묻힙니다(D8).
3. 사람이 승인한 줄만 넣고, 줄 끝에 `# 이유`를 적습니다.
4. `python3 tests/eval.py`를 돌려 오판정이 0건인지 확인합니다. 그다음 `sh tests/edge_cases.sh`도 돌립니다(`CLAUDE.md` 규칙 5). 자세한 절차는 `docs/MAINTENANCE.md` 4절에 있습니다.

## 5. 남은 위험 (알고 쓰기)

- `watch` 모드는 종료 코드를 모릅니다(0으로 가정). 로그의 에러 수가 유일한 실패 신호입니다.
- 새 에러가 우연히 known 패턴에 맞으면 놓칩니다.
- 실제 로그로 검증한 것은 Design Compiler(dc)뿐입니다. vcs/xcelium은 형식을 맞춘 합성 로그로만 시험했습니다.
- 알림 본문에는 마스킹이 없습니다(2.2).

## 6. 공개 전 점검

배포 ZIP을 만들 때는 `tools/make_release.py`가 금지 패턴(홈 경로, 이메일, IP, 실제 ntfy 토픽, 웹훅 URL, 키, PDK 이름)을 자동으로 찾습니다. 본인 계정·호스트·토픽은 git에 올리지 않는 `.release_forbidden` 파일에 한 줄씩 적어 두면 함께 검사합니다. 자세한 내용은 `docs/MAINTENANCE.md`에 있습니다.

## 7. 이 문서의 확인 방법

- 2026-12-11, Windows 11 + Git Bash + Python 3.14에서 `PYTHONUTF8=1`로 `tests/edge_cases.sh`를 실행했습니다. E1~E6과 E8은 기대한 대로 동작했습니다. **E7은 실패**했습니다. 이 시험은 가짜 `dc_shell` 셸 스크립트를 실행하는데, Windows의 `CreateProcess`가 셸 스크립트를 실행하지 못해 `FileNotFoundError`가 났습니다. 환경 문제이며 코드 결함은 아닙니다. Linux에서는 2026-10-21에 통과했다는 기록이 있습니다(SKILL.md 변경 기록).
- 그 밖의 항목은 코드를 읽어 확인했습니다. Slack/Discord로 실제 보내 보는 시험은 이번에 하지 않았습니다.
