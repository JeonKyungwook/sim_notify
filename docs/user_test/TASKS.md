# 사용자 과제 카드 (TASKS)

- **앞부분(Part A)** 만 사용자에게 준다. **Part B(진행자용 성공 기준·기대 결과)** 는 주지 않는다.
- 버튼·탭 이름은 웹 v3.1 수정본(`JeonKyungwook/final-web` 74f3219), CLI 출력은 v3.1.0(`JeonKyungwook/final-pkg` 04ac41d) 기준이다.
  v3.0과 다른 점: 첫 화면 버튼이 `xcelium_fail.log`를 연다, known 목록 [파일에서 불러오기(.txt)] 버튼, 에러 목록 필터, `check` 줄 번호(`L664:`), ZIP 폴더 `sim_notify_v3.1/`.
  **테스트 전날 배포된 웹과 Release가 v3.1인지 확인한다.** 아니면 아래 '주의 관찰'의 v3.0 항목을 따른다.
- ZIP 주소: https://github.com/JeonKyungwook/sim_notify/releases/download/v3.1/sim_notify_v3.1.zip
- **T3·T4는 테스터마다 다른 로그**를 쓴다. 테스터에게는 자기 폴더 `usertest_blocks\U<n>\` **하나만** 준다
  (`<block>_synth.log`, `TASK.txt`, `known_errors_start.txt`). `_moderator_answers\` 와 `_raw_private\` 는 **절대 주지 않는다**
  (`_raw_private` 는 가리지 않은 원본 로그 — 서버 경로·계정·PDK 이름이 들어 있음).
- 순서: T1 → T2 → T3 → T4 → T5 (→ T6 선택). 30분 안에 T1~T4가 핵심이고, T5·T6는 시간이 남거나 해당 사용자에게만.

---

## Part A — 사용자용 카드

> 시작 전에: 이 도구는 연구실 서버에서 시뮬레이션·합성(VCS / Xcelium / Design Compiler) 작업이 끝나면
> 로그를 판정해 휴대폰 등으로 알려 주는 도구입니다. 아래 과제를 **문서와 화면만 보고** 해 주세요.
> 생각나는 것을 소리 내어 말해 주세요.

### T1. 이 도구가 무엇인지 설명하기 (목표 2분)
웹사이트 첫 화면을 **30초 동안** 본 뒤, 화면을 보지 않고 답해 주세요.
1. 이 도구는 무엇을 해 주나요? (한두 문장)
2. 입력으로 무엇을 넣나요?
3. 결과로 무엇을 받나요?

### T2. 웹에서 예시 로그를 판정하고 기대 결과와 비교하기 (목표 5분)
1. 첫 화면의 [예시로 바로 써보기 →] 버튼을 눌러 **`xcelium_fail.log` (Xcelium 시뮬 실패)** 예시를 열어 주세요.
   ([로그 판정 체험] 탭의 같은 이름 예시 카드를 눌러도 됩니다.)
2. 화면에 나온 **판정(SUCCESS/FAIL)** 과 **에러 개수**를 적어 주세요.
3. 문서(README 또는 웹사이트 안내)에 적힌 이 예시의 **기대 결과**를 찾아, 화면 결과와 같은지 말해 주세요.

### T3. 합성 로그를 판정하고 NEW 에러 찾기 (목표 6분)
받은 폴더의 `<block>_synth.log`(실제 합성 로그를 가린 것) 를 웹 [로그 판정 체험] 탭의 '또는 내 로그 올리기' 상자에 올려 판정해 주세요(CLI도 가능).
1. 판정 결과, 전체 에러 수, **NEW** 개수, **known** 개수를 적어 주세요.
2. NEW 에러가 있으면 **근본 원인이라고 생각하는 줄(줄 번호와 메시지)** 을 말해 주세요. 없으면 "NEW 없음"이라고 말해 주세요.
3. "NEW"와 "known"이 각각 무슨 뜻이라고 이해했는지 한 문장으로 말해 주세요.

### T4. 무해 에러를 known 목록에 추가하고 결과 변화 확인하기 (목표 6분)
> 진행자 (v3.2, 1차 관찰 F08): 같은 PC·브라우저로 여러 명을 받을 때는 **사용자가 바뀔 때마다** [known_errors 편집] → [기본값으로] → [이 브라우저에 저장]을 먼저 눌러 둔다. 앞사람이 저장한 목록이 남으면 T3 값이 달라진다.
1. 같은 폴더의 `known_errors_start.txt` 를 [known_errors 편집] 탭의 [파일에서 불러오기(.txt)] 버튼으로 불러와(또는 내용 전체를 입력칸에 붙여넣어) 시작 목록으로 바꾸고, T3 로그의 판정을 다시 보세요.
2. 에러 줄 중 **무해하다고 판단되는 에러 한 종류**를 골라, 그것만 known이 되도록 목록에 **한 줄** 추가해 주세요.
   (v3.4, 3차 관찰 F12) **NEW 를 0 으로 만드는 과제가 아닙니다.** 진짜 문제가 있는 로그는 추가 뒤에도 FAIL 이 맞습니다.
3. 판정이 어떻게 바뀌었는지(NEW/known 개수, 최종 판정) 적어 주세요.
4. 추가한 목록을 서버에서 쓰려면 어떻게 가져가야 하는지 말해 주세요.

### T5. README를 보고 내 PC에서 CLI로 예시 실행하기 (웹훅 없이, 목표 8분)
1. 저장소(또는 ZIP)를 받아 README만 보고 **Python으로 예시 로그 하나를 판정**해 주세요.
2. 이어서 README의 예시대로 **가짜 시뮬레이션을 실행하면서 알림 메시지를 화면에 출력**하고, 실행 이력 파일(`runs.csv`)이 생기는지 확인해 주세요.
3. 웹훅 주소를 넣지 않았을 때 무슨 일이 일어나는지 말해 주세요.

### T6 (선택: 리눅스 서버 경험자). 서버에서 ntfy로 알림 받기 (목표 8분)
1. 휴대폰 또는 PC에 ntfy 앱/웹을 열고, **본인이 정한 임시 토픽**을 구독해 주세요(남이 추측하기 어려운 이름).
2. README의 '실제 사용' 안내대로 서버(또는 리눅스/WSL)에서 환경변수를 설정하고 **테스트 알림 1건**을 보내 받아 주세요.
3. (가능하면) 웹사이트의 **실시간 알림** 기능에서 같은 토픽을 구독해 알림이 보이는지 확인해 주세요.
4. 끝나면 그 임시 토픽은 더 쓰지 마세요.

---

## Part B — 진행자용 성공 기준 (사용자에게 보여 주지 않음)

공통 판정: **성공** = 도움 없이 성공 기준 충족 / **도움 필요** = 힌트를 받고 충족 / **실패** = 충족 못 함 또는 시간 2배 초과 후 중단.
T2 기대값은 `final` 브랜치 웹 예시 manifest(CLI 출력), T3·T4 기대값은 `usertest_blocks\_moderator_answers\U<n>_ANSWER.txt`(CLI와 웹 judge.js가 4개 로그 모두 일치, 2026-12-13)에서 옮겼다. 웹 결과가 이 값과 다르면 **예상과 다른 결과**로 기록한다.

### T1 성공 기준
- 아래 3가지 중 **2가지 이상**을 스스로 말함:
  ① 시뮬·합성이 **끝나면 알림**을 보낸다 ② 로그를 **규칙으로 판정**(성공/실패, 에러 수)한다 ③ 이미 아는 에러(known)와 **새 에러(NEW)를 구분**한다.
- 입력 = 로그 파일(또는 실행 명령), 결과 = 판정 + 알림/화면 표시 를 대체로 맞힘.
- 기록할 것: 사용자가 쓴 **표현 그대로**(보고서에서 "첫 화면이 전달하는 것" 근거로 씀), 30초 안에 눈에 들어온 섹션.

### T2 성공 기준
- [Xcelium 시뮬 실패] 카드 판정: **FAIL · errors 5 · NEW 5 · known 0** (profile = xcelium 자동 감지), '기대 결과와 비교' 표 모두 ✔.
  CLI 대조값: `profile=xcelium done_marker=yes errors=5 warnings=0 -> FAIL`.
- 기대 결과 위치를 찾아냄: 카드의 '기대:' 줄 / 결과 아래 '기대 결과와 비교' 표 / README 4절.
- 주의 관찰:
  - v3.1은 첫 화면 [예시로 바로 써보기 →]가 `xcelium_fail.log`를 연다(V07 수정). 배포본이 아직 v3.0이면 `fail.log`(FAIL 2/2/0)가 열리므로, 그 숫자를 보고하면 **예상과 다른 결과**로 기록하고 버전을 메모.
  - "errors 5인데 *E 에러는 2줄뿐"이라고 물을 수 있음: `Simulation FAILED` 1줄 + `$finish(1)` 2줄도 에러로 센다(V08).

### T3 성공 기준 (기본 known 목록, `--new-only` 켠 상태)
| 테스터 | 로그 | 기대 판정 | errors / NEW / known | 정답 줄 |
|---|---|---|---|---|
| U1 | `filter_synth.log` | **SUCCESS** | 11 / 0 / 11 | NEW 없음 — 11개 모두 known (PWR-201×2, CMD-015, CTL model, UIT-453×5, No model×2) |
| U2 | `armpal_dec_synth.log` | FAIL | 158 / 155 / 3 | **L664 VER-41** `Unable to open file ... armpal_dec_lane.v` (나머지 154개는 연쇄) |
| U3 | `grc_dec_synth.log` | FAIL | 16 / 7 / 9 | **L974 CMD-036** (원인은 바로 위 L973 경고 UID-95 `clk_in` 포트 없음 — 둘 다 정답) |
| U4 | `grc_enc_synth.log` | FAIL | 164 / 161 / 3 | **L665 VER-294** `grc_enc_lane.v:101: Syntax error ... 'endmodule'` (나머지 연쇄) |
- U1은 known만 있으므로 `--new-only`를 끄면 FAIL이 된다 — 테스터가 체크를 건드렸는지 확인.
- U2·U4는 NEW가 150개 이상: **첫 NEW 줄을 근본 원인으로 고르면 성공**. 연쇄 에러 하나(예: LBR-0, UID-4)를 고르면 '예상과 다른 이해'로 메모.
- CLI로 할 때 v3.1 `check` 는 에러마다 `NEW  : L664: ...` 처럼 줄 번호를 붙인다(V09 수정). `triage` 머리줄은 `errors=<전체>, showing first <n>` 이다. 전체 수와 보여 준 수를 헷갈리는지 관찰.
- NEW/known 뜻: "사람이 미리 승인한 무해 에러 목록에 있으면 known, 없으면 NEW" 에 가까우면 성공. "known = 덜 심각" 처럼 **심각도로 오해**하면 메모.
- 주의 관찰: exit 0(합성 툴은 끝까지 돌았음)인데 FAIL인 것을 이상하게 여기는지.

### T4 성공 기준 (`known_errors_start.txt` 에서 시작 → 한 줄 추가)
| 테스터 | 시작 목록에서 빠진 규칙 | 시작(붙여넣은 직후) | 추가할 줄 (정답) | 추가 후 |
|---|---|---|---|---|
| U1 | PWR-201 | FAIL · 11 / NEW 2 / known 9 (L1383, L1464 PWR-201) | `PWR-201` | **SUCCESS** · 11 / 0 / 11 |
| U2 | `dft_signal_defs.*CMD-015` | FAIL · 158 / 156 / 2 | `dft_signal_defs.*CMD-015` (L1953) | FAIL · 158 / 155 / 3 |
| U3 | `CTL model attached` | FAIL · 16 / 8 / 8 (L6544) | `CTL model attached` | FAIL · 16 / 7 / 9 |
| U4 | `UIT-453` | FAIL · 164 / 163 / 1 | `UIT-453` (L1991, L2006) | FAIL · 164 / 161 / 3 |
- 성공 = 위 '추가할 줄'과 같은 에러만 known이 되는 줄을 추가하고, 결과가 '추가 후' 값과 같음. 추가 후 값은 T3 결과와 같다.
- U2~U4: "여전히 FAIL인 이유 = 근본 원인(VER-41 / clk_in / VER-294) 에러가 NEW로 남아서"를 말하면 완전 성공.
- ✗ `Error` / `.*` / `CMD-015`(파일 이름 없이) 처럼 넓은 패턴은 **실패**(진짜 NEW까지 숨김). 근본 원인 줄을 known으로 넣으면 **잘못된 결론**(심각도 높음).
- 서버 반영 방법: 목록을 [known_errors.txt 내려받기]로 받아 서버의 `known_errors.txt` 교체, `--known known_errors.txt` 로 사용(+ `tests/eval.py` 재검사는 가산 메모).
- 주의 관찰:
  - [파일에서 불러오기(.txt)] 버튼(v3.1, V04 수정)을 찾는지, 붙여넣기로 하는지. v3.0 배포본이면 버튼이 없어 붙여넣기에서 막히는지.
  - 무해 줄을 어떻게 찾는지: v3.1 에러 목록의 전체/NEW만/KNOWN만 필터와 코드별 개수 칩을 쓰는지, 스크롤하는지(U2 L1953은 158줄 중 133번째, U4 L1991은 164줄 중 144번째, V05).
  - 저장 안 해도 바로 재판정된다는 것을 아는지(저장 = 이 브라우저 localStorage).

### T5 성공 기준
- Python 3.6+ 확인 후 예시 판정 1건 성공 (README 4절): `python sim_notify.py check --log examples/02_sim_fail/sim.log` → `profile=vcs done_marker=yes errors=2 warnings=1 -> FAIL` 과 `ERR: L6: UVM_ERROR ...`, `ERR: L7: UVM_ERROR ...` 두 줄.
- 가짜 작업 실행 + 알림 출력 (README 4절 ④, bash 불필요):
  `python sim_notify.py run --name syn_demo --log demo.log --known examples/known_errors.txt --new-only --runs runs.csv -- python examples/fake_sim.py examples/04_syn_new_error/syn.log 0`
  → `[sim_notify] SIM_NOTIFY_WEBHOOK not set -> printing only` + `[syn_demo/dc] FAIL exit=0 ...`(NEW: VER-41), `runs.csv` 1행.
  `python sim_notify.py verify --runs runs.csv` → `[verify] 1 rows, 0 problem(s)`.
- 웹훅이 없으면 "보내지 않고 화면에만 출력한다"를 말함.
- **알려진 함정(관찰만, 도와주지 말 것)** — 2026-12-13 가상 시연에서 실제로 나온 것:
  - ZIP(`sim_notify_v3.1.zip`)은 `sim_notify_v3.1/` 로 풀린다. v3.1 README는 `cd sim_notify_v3.1` 로 적혀 있다(V03 수정). `cd sim_notify` 를 치고 막히면 메모.
  - Windows의 `python3` 은 Microsoft Store 대체 실행 파일이라 아무것도 안 하고 끝남 → `python` 을 써야 함(V12, 웹 다운로드 탭은 v3.1에서 PC=`python` 으로 안내).
  - WSL에 `unzip` 이 없을 수 있음 → v3.1 README의 `python3 -m zipfile -e sim_notify_v3.1.zip .` (V13). `tests/eval.py` 의 `evalstamp NOT written ...` 줄은 정상이며 v3.1 README에 설명됨(V14).
  - Windows PowerShell에서 ✅/❌ 가 `?` 로 보일 수 있으나 판정에는 영향 없음(cp949 오류는 v3.0에서 해결).

### T6 성공 기준 (선택)
- 사용자 기기에서 테스트 알림 1건 수신(`python3 sim_notify.py test` 후 `[sim_notify] sent via ntfy (HTTP 200)`).
- 토픽 이름을 **진행자에게 말하거나 화면 공유에 노출하지 않음**(노출되면 캡처에서 가리고, 테스트 후 그 토픽 폐기 안내).
- 웹 [실시간 알림] 탭(ntfy 서버 칸 + 토픽 칸 + [구독])에서 같은 알림이 보이면 가산 메모.
- 주의 관찰: 벤더 Python의 CA 인증서 문제(`SSL_CERT_FILE`), tcsh의 `setenv` vs bash의 `export` 차이에서 막히는지.

### 과제별 측정 항목 요약
| 과제 | 목표 시간 | 핵심 측정 | 1차→2차 비교 지표 |
|---|---|---|---|
| T1 | 2분 | 3요소 중 몇 개 말했나 | 맞힌 요소 수 |
| T2 | 5분 | 판정·에러 수 일치, 기대 결과 찾았나 | 성공 여부, 시간 |
| T3 | 6분 | 판정·개수가 ANSWER와 같은가, 근본 원인 줄을 짚었나, NEW/known 이해 | 성공 여부, 오해 여부 |
| T4 | 6분 | 시작 목록 붙여넣기, 추가한 한 줄의 범위, 결과 해석 | 성공 여부, 패턴 범위 |
| T5 | 8분 | 설치~실행까지 막힌 곳 | 성공 여부, 막힘 횟수, 시간 |
| T6 | 8분 | 수신 여부, 토픽 보안 | 성공 여부 |
