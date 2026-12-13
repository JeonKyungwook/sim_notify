# 배포와 유지관리 (sim_notify)

이 문서는 버전을 올리고, 배포 ZIP을 만들고, 웹앱을 다시 배포하고, `known_errors.txt`를 고치고, 문제를 신고하는 방법을 적은 것입니다. 끝에는 공개 전에 한 개인정보 점검 결과가 있습니다.

## 1. 버전 규칙

- 형식은 `vMAJOR.MINOR`입니다(예: v2.6).
- **버전의 기준은 `sim_notify.py` 맨 위 설명문 첫 줄**(`... v2.6 (2026-10-21)`)입니다. `tools/make_release.py`도 이 값을 읽어 ZIP 이름을 정합니다.
- 같이 맞춰야 하는 곳: `README.md` 제목, `skills/sim-notify/SKILL.md` 머리의 `version:`과 '변경 기록'.
- **MINOR**를 올리는 경우: 판정 규칙(`PROFILES`), 옵션, 알림 형식이 바뀌지만 기존 명령과 `runs.csv`를 그대로 쓸 수 있을 때. 결함 수정도 여기에 들어갑니다.
- **MAJOR**를 올리는 경우: 기존 명령이나 `runs.csv` 열(`RUNS_FIELDS`)이 호환되지 않게 바뀔 때.
- `known_errors.txt`만 바뀌면 버전은 그대로 둡니다. 대신 4절 절차(eval 재실행)를 반드시 거칩니다.
- 웹앱(`web/`)은 버전을 따로 씁니다(`web/README.md`, 지금 v2.0). 판정 규칙을 바꾸면 웹앱의 같은 규칙도 함께 고쳐야 합니다(웹앱은 브라우저 안에서 같은 규칙으로 판정합니다).
- 지금 맞지 않는 곳: 커밋 a45d929 메시지에는 "midterm v2.7"이라고 되어 있지만 `sim_notify.py`, `README.md`, `SKILL.md`는 v2.6입니다. 기말 제출 전에 하나로 맞추세요(패키지 담당 작업).

## 2. 릴리스 ZIP 만들기

```sh
git status                                  # 고친 것이 있으면 먼저 커밋
python3 tools/make_release.py --list        # -> dist/sim_notify_v<X.Y>.zip
python3 tools/make_release.py --version 3.0 # 버전을 직접 줄 때
```

`make_release.py`가 하는 일:
1. 파일 목록을 `git ls-files`(git이 추적하는 파일)로 정합니다. 그래서 추적하지 않는 `runs.csv`, `pending_notify.json`, `synth_logs/`, 웹훅 파일은 처음부터 들어가지 않습니다. 추적 중인 파일이라도 아래 패턴에 맞으면 뺍니다.
   - `runs.csv`, `pending_notify.json`, `synth_logs/*`, `*.ntfy*`, `.ntfy_webhook*`, `.env`, `.release_forbidden`, `dist/*`, `*.zip`, `*.evalstamp`, `.claude/*`, `.bkit/*`, `.orca/*`
   - 계정·호스트·PDK 이름이 보이는 캡처 2장(9절). 가린 뒤 이 목록에서 지우면 다시 들어갑니다.
2. 커밋하지 않은 변경이 있으면 멈춥니다(`--allow-dirty`로 무시 가능). ZIP이 특정 커밋과 같도록 하기 위해서입니다.
3. `dist/sim_notify_vX.Y.zip`을 만듭니다. 안에는 `sim_notify_vX.Y/` 폴더가 있고, 커밋 해시·날짜·파일별 sha256을 적은 `RELEASE_INFO.txt`가 들어갑니다.
4. 만든 ZIP을 다시 열어 **금지 패턴**을 찾습니다. `<user>`, `<topic>` 같은 자리표시자는 통과합니다.
   - 홈 경로 `/home/<이름>`, Windows 사용자 폴더, 이메일, IPv4(127.0.0.1 제외), 실제 ntfy 토픽 URL, Slack/Discord 웹훅 URL, 개인키, GitHub/Slack 토큰, PDK·메모리 컴파일러 이름 패턴
   - **`.release_forbidden`**: 본인 계정명, 호스트명, 작업 폴더 이름, 토픽처럼 코드에 적을 수 없는 문자열을 한 줄에 하나씩 적는 파일입니다. `.gitignore`에 있어 커밋되지 않습니다. 결과에는 `<hidden>`으로만 나옵니다.
   - 환경변수 `SIM_NOTIFY_WEBHOOK`이 설정되어 있으면 그 값과 토픽 부분
   - 하나라도 걸리면 ZIP을 지우고 종료 코드 1로 끝납니다(`--keep`을 주면 ZIP을 남김). 이미지 같은 바이너리 파일은 글자 검사가 불완전하므로 목록을 보여 줍니다. **사람이 눈으로 확인하세요.**
5. `dist/`는 `.gitignore`에 있습니다. **ZIP은 커밋하지 않습니다.** 제출하거나 GitHub Release에 올릴 때만 씁니다.

## 3. 웹앱 배포 (GitHub → Vercel)

- 배포본: https://simnotifydashboard.vercel.app. HW5 때 웹 전용 GitHub 저장소(`index.html`, `README.md` 두 파일)를 Vercel에 Import해 배포했습니다(Framework "Other", 빌드 단계 없음).
- 다시 배포하는 순서:
  1. 이 저장소의 `web/index.html`, `web/README.md`를 고치고 커밋합니다.
  2. 로컬에서 확인합니다: `cd web && python3 -m http.server 8080` → http://localhost:8080. 브라우저 콘솔에 오류가 없는지, 예시 `runs.csv`·로그로 판정이 맞는지 봅니다.
  3. 두 파일을 웹 전용 저장소에 그대로 복사해 push합니다(또는 GitHub 웹 화면에서 업로드). Git에 연결된 Vercel 프로젝트라면 push하면 자동으로 다시 배포됩니다. 자동 배포가 되는지는 Vercel 대시보드에서 확인하세요(이번 작업에서는 확인하지 않음).
  4. 배포 주소를 열어 화면의 버전 표시와 동작을 확인합니다.
- 페이지 코드에 토픽, 계정, 로그를 넣지 않습니다. 토픽은 사용자가 입력하고 그 브라우저에만 저장됩니다(`docs/SAFETY.md` 2.4).
- push와 Vercel 설정은 저장소 주인(사용자)이 합니다.

## 4. known_errors.txt 갱신 절차

1. **후보 찾기**: 새로 나온 에러를 `python3 sim_notify.py check --log <로그> --known known_errors.txt --new-only`로 봅니다. NEW로 표시된 줄이 후보입니다.
2. **사람이 판단**: 이 에러가 이 플로우에서 구조적으로 나오고 결과에 영향이 없는지 확인합니다. 필요하면 `triage`로 원인 후보를 받아 봅니다. 하지만 **승인은 사람이** 합니다(D5, D8).
3. **패턴 쓰기**: 메시지 단위로 좁게 씁니다(예: `dft_signal_defs.*CMD-015`). 줄 끝에 `# 이유 (승인 날짜, 승인자 이니셜)`을 적습니다. 정규식이 틀리면 실행할 때 `bad regex`가 뜨고 그 줄은 무시됩니다.
4. **고정 세트에 반영**: 이 에러가 든 로그(공개 가능한 것만, 경로·계정은 가린 것)를 `tests/logs/`에 넣고, `tests/logs/expected.tsv`에 한 줄 추가합니다. 기대값(errors, NEW 개수, 첫 에러 줄)은 **사람이 grep으로 먼저 셉니다**.
5. **회귀 확인**: `python3 tests/eval.py`(오판정 0이어야 함)와 `sh tests/edge_cases.sh`를 돌립니다. eval이 0건으로 통과하면 `known_errors.txt.evalstamp`가 기록되고 `WARNING: … changed since the last fixed-set eval` 경고가 사라집니다. 단, `--known` 행 중 하나라도 로그가 없어 SKIPPED되면 evalstamp는 쓰이지 않습니다.
6. **커밋**: `known_errors.txt`, `expected.tsv`, 로그를 한 커밋에 넣습니다. 메시지에 승인한 에러 코드를 적습니다.
7. 서버에 있는 `known_errors.txt`도 같은 내용으로 바꿉니다. 웹앱에서 쓰려면 3번 화면(known 편집)에 붙여 넣습니다.

Windows에서 `tests/eval.py`를 돌릴 때: 콘솔이 cp949면 출력의 이모지 때문에 `UnicodeDecodeError`가 납니다. `PYTHONUTF8=1 python tests/eval.py`로 돌리세요(`PYTHONIOENCODING=utf-8`만으로는 subprocess 디코딩에서 여전히 실패합니다). 2026-12-11 기준이며, 코드 쪽 수정은 패키지 담당 워커가 진행 중입니다.

## 5. 문제 신고 방법

- **어디에**: 이 저장소의 GitHub Issues. 저장소는 지금 **비공개**라서 외부 사용자는 Issues를 쓸 수 없습니다. 공개하기 전까지는 사용자(관리자)에게 직접 연락하는 방법을 쓰고, 그 연락처는 제출 문서에만 적습니다. 어느 방법을 쓸지는 사용자가 정합니다.
- **신고할 때 적을 것**:
  1. sim_notify 버전(`sim_notify.py` 첫 줄), OS, `python3 --version`
  2. 실행한 명령. **웹훅 주소와 토픽은 빼고** 적습니다. 예: `SIM_NOTIFY_WEBHOOK=<hidden>`
  3. `python3 sim_notify.py check --log <로그> [--known …]` 출력 전체
  4. 기대한 결과와 실제 결과(SUCCESS/FAIL, errors 수)
  5. 필요하면 `triage --first 3 --context 5 --mask '/home/[^/]+'` 발췌. **로그 전문, RTL 소스, PDK 이름은 올리지 마세요.**
- **받은 쪽이 할 일**: 재현되는 로그(가린 것)를 고정 세트에 추가 → 고치기 → eval/edge 재실행 → 버전 올림 → SKILL.md 변경 기록 → 릴리스 ZIP.

## 6. 합성 로그 자동 보관 도구 설정 (`tools/pull_synth_logs.sh`)

PC(Git Bash)에서 서버의 `runs.csv`와 마지막 합성 `all.log`를 읽어 `synth_logs/`로 복사하는 도구입니다. 서버에서는 읽기만 합니다(ssh 1번, scp 1번). 연구실마다 다른 값은 파일에 적지 않고 환경변수로 줍니다. 하나라도 `<…>` 자리표시자 그대로면 실행하지 않고 종료 코드 64로 끝납니다.

| 변수 | 뜻 | 예(자리표시자) |
|---|---|---|
| `PULL_SSH_HOST` | ssh/scp 로그인 | `<user>@<server>` |
| `PULL_SSH_KEY` | 개인키 파일(비밀번호 없이 BatchMode) | `<ssh key path>` |
| `PULL_SSH_KNOWN` | 그 서버의 known_hosts 파일 | `<known_hosts path>` |
| `PULL_REMOTE_DIR` | 원격 홈 기준 작업 폴더(`runs.csv`가 있는 곳) | `<remote_dir>` |
| `PULL_SYN_DIR` | `PULL_REMOTE_DIR` 기준 합성 폴더(`logs/all.log`가 있는 곳) | `<design>/SYN_topo` |
| `PULL_LOCAL_DIR` | PC 쪽 보관 폴더(`index.csv`, `pull.log`도 여기) | `<local_dir>` |

- Windows 작업 스케줄러에 등록할 때는 `tools/pull_synth_logs.cmd`를 쓰되, 위 변수는 사용자 환경변수로 설정하세요(값을 파일에 적지 않기 위해서).
- 서버에 접속하지 않는 시험: `PULL_LOCAL_DIR=<시험 폴더> bash tools/pull_synth_logs.sh --runs-file <runs.csv> --log-file <all.log>` (`--dry-run`이면 `PULL_LOCAL_DIR`도 필요 없음).
- 2026-12-11 변경 전에는 원격 폴더와 PC 폴더가 스크립트 안에 직접 적혀 있었습니다. 지금 쓰는 PC 사본(저장소 밖)은 이번 변경과 관계없으니, 저장소 판으로 바꿀 때 위 변수를 먼저 설정하세요.

## 7. 정기 점검

- 새 실제 로그가 생기면 고정 세트에 넣을 가치가 있는지 봅니다(4절).
- 실행 이력은 `python3 sim_notify.py verify --runs runs.csv`로 확인합니다(문제 0건이 정상).
- 토픽이 노출되었을 수 있으면 바꿉니다(`docs/SAFETY.md` 2.5).

## 8. 이번에 실제로 돌린 검증 (2026-12-11, Windows 11 + Git Bash + Python 3.14.4)

| 명령 | 결과 |
|---|---|
| `PYTHONIOENCODING=utf-8 python tests/eval.py` | **실패**: hang 행에서 `UnicodeDecodeError: 'cp949' codec…`(알려진 Windows 문제) |
| `PYTHONUTF8=1 python tests/eval.py` (실제 DC 로그 마스킹 후) | `misjudgements: 0 / 12 run (14 skipped: log not shipped)`, 종료 코드 0. 마스킹 전후로 실제 DC 로그 4행(첫 에러 1395줄, NEW 1개 포함)이 같은 결과. `evalstamp NOT written`(SKIPPED된 `--known` 행이 있어서, 의도된 동작) |
| `PYTHONUTF8=1 sh tests/edge_cases.sh` (`python3` → Python 3.14 shim) | E1~E6, E8 기대한 대로. **E7 실패**: Windows가 가짜 `dc_shell` 셸 스크립트를 실행하지 못함(`FileNotFoundError`). 환경 문제 |
| `python3 tools/make_release.py --list` | 아래 8.1 |
| `bash tools/pull_synth_logs.sh` (변수 없음) / `--runs-file` 시험 / 가짜 `ssh`로 명령 문자열 확인 | 64로 멈추고 필요한 변수 안내 / 마스킹한 DC 로그로 `judge … check=OK`, `new=1 … ok` / 원격 명령이 `cat ~/<dir>/runs.csv; … stat -c %Y ~/<dir>/<syn>/logs/all.log; …`로 바꾸기 전과 같은 형태 |

### 8.1 make_release.py 실행 결과

깨끗한 작업 트리에서 실행했습니다(일반 패턴은 커밋 996a400, 로컬 목록은 커밋 894385e 기준).

| 조건 | 결과 |
|---|---|
| `.release_forbidden` 없이(일반 패턴 10개만) | `dist/sim_notify_v2.6.zip` 33개 파일(RELEASE_INFO.txt 포함), 168,851바이트. **0건, 종료 코드 0** (`OK - no forbidden pattern found`) |
| `.release_forbidden`에 계정명·이니셜 폴더·로컬 문서 폴더·호스트명 4줄 | 996a400: 5건(`known_errors.txt` 3행, `tools/pull_synth_logs.sh` 4줄). `pull_synth_logs.sh`를 고친 뒤 894385e: **1건, 종료 코드 1**(`known_errors.txt` 3행, 9.2의 남은 항목) |
| 빠진 파일 | 추적 중이지만 제외: 캡처 2장(9.2). `runs.csv`, `pending_notify.json`, `synth_logs/`, `.env`, 웹훅 파일은 추적되지 않아 ZIP에 없음(ZIP 목록으로 확인) |
| 사람이 볼 바이너리 | `tests/ntfy_received_2026-09-29.png`: 눈으로 확인함. 시험 알림 화면뿐이고 토픽·계정 없음 |
| 도구 자체 시험 | 일부러 심은 5건(홈 경로, ntfy 토픽 URL, PDK 이름, 이메일, 사설 IP)을 모두 찾고, `ntfy.sh/<topic>`, `/home/<user>`, 127.0.0.1은 통과시킴 |
| 이번 작업에서 더 찾은 것 | 처음 마스킹한 뒤 도구를 돌려 보니, 실제 로그의 주석 처리된 줄(76, 1361, 7184행 근처)에 **다른 28nm 공정의 라이브러리 이름**이 남아 있었습니다. `<pdk2>`/`<pdk3>`로 더 가렸습니다(커밋 8b7465f). 그 뒤 eval도 다시 0건 |

결론: 일반 패턴 기준으로는 배포해도 되는 상태입니다. 하지만 본인 문자열 기준으로는 1건이 남아 있습니다. 9.2를 정리한 뒤 다시 실행하세요. ZIP은 `dist/`에만 있고 커밋하지 않았습니다.

## 9. 공개 전 개인정보 · 기밀 점검 (2026-12-11)

점검한 범위: 작업 트리 전체(`git grep`)와 `git log -p --all` 이력. 찾은 패턴: 서버 IP, 계정명, 홈 경로, 이메일, ntfy 토픽, 웹훅 URL, 호스트명, PDK·메모리 컴파일러 이름, 연구실 설계 경로. 캡처 3장은 눈으로 확인했습니다. 이 문서에는 찾은 값을 그대로 적지 않습니다.

### 9.1 작업 트리 — 고친 것
| 파일 | 있던 것 | 조치 |
|---|---|---|
| `tests/logs/dc_real_syn_topo.log`, `tests/logs/dc_real_plus_new_error.log` | 서버 홈 경로와 공유 계정명(파일마다 수백 곳), 다른 연구원의 프로젝트 경로, PDK 표준셀 라이브러리 이름, PDK 릴리스 폴더 이름, 기술 파일 이름, 메모리 컴파일러 매크로 이름 8종, 주석 줄의 다른 28nm 공정 라이브러리 이름 | 경로 → `<path>`(확장자가 있는 파일 이름만 남김), 계정 → `<user>`, 표준셀 라이브러리 → `<stdcell>`, 기술 파일 → `<pdk>`, 릴리스 폴더 → `<pdk_rel>`, 메모리 매크로 → `<mem1>`~`<mem8>`, 다른 공정 이름 → `<pdk2>`/`<pdk3>`. 줄 수와 `Error:` 줄은 그대로라 eval 결과도 같음(커밋 2f1aeec, 8b7465f) |
| `EVIDENCE.md` 42행 | 서버 작업 폴더 경로(이니셜 폴더) | `~/<path>/`로 바꿈 |
| `tools/pull_synth_logs.sh` 10~13행 | 원격 작업 폴더(이니셜 폴더)와 설계 폴더 경로, PC 문서 경로(Windows 사용자 폴더 이름 포함) | `PULL_*` 환경변수와 자리표시자로 바꿈(6절). 동작은 같음 |
| `tools/pull_synth_logs.cmd` | Git Bash 기본 설치 경로뿐 | 바꿀 것 없음 |

### 9.2 공개 전에 정리한 것 (2026-12-13)
- 서버 터미널 캡처와 ntfy 실제 알림 캡처 2장은 저장소에서 뺐습니다(계정·호스트·PDK 이름이 보임). 원본은 작성자 PC에만 보관합니다.
- `known_errors.txt` 3행 주석의 이니셜을 지웠고, eval을 다시 돌려 오판정 0건을 확인했습니다.
- 연구 설계 이름(Filter, `filter_topk_top`, `reduce_unit` 등 모듈 이름과 작업 이름 `syn_topo_filter`)은 작성자가 공개해도 된다고 판단해 그대로 둡니다.

### 9.3 git 이력 처리 (2026-12-13)
- 개발 이력(가리기 전 로그·캡처가 든 첫 커밋 포함)은 비공개 저장소 `sim_notify-dev`에 그대로 둡니다.
- 공개 저장소 `sim_notify`는 정리된 작업 트리 하나를 첫 커밋으로 새로 만든 것입니다. 그래서 공개 저장소의 이력에는 가리기 전 자료가 없습니다.
- 다음 릴리스부터는 공개 저장소에서 바로 작업하고, push 전에 `python tools/make_release.py`로 금지 문자열 0건을 확인합니다.
