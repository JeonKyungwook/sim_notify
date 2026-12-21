# 외부 사용자 테스트 키트 — 시작 문서

기말 요구사항 3번 **"외부 사용자 3명 이상의 테스트 결과와 이를 반영한 수정 기록"** 을 만들기 위한 키트.
(막힌 곳 · 한 질문 · 예상과 다른 결과 기록 → 수정 → 같은 작업 재수행으로 개선 확인)

| 파일 | 용도 | 언제 쓰나 |
|---|---|---|
| `PROTOCOL.md` | 대상·진행 방식·진행자 규칙·1차→수정→2차 흐름·개인정보 | 시작 전 1회 정독 |
| `TASKS.md` | 과제 카드 T1~T6 (Part A 사용자용 / Part B 진행자용 성공 기준) | 테스트 중 |
| `OBSERVATION_SHEET.md` | 사용자×회차별 관찰 기록지 | 테스트 중 |
| `results_template.csv` | 과제당 1행 결과표 (보고서 집계용) | 테스트 직후 |
| `SURVEY.md` | 설문 (Google Form에 붙여 넣기) | 테스트 끝 5분 |
| `CHANGES_LOG.md` | 피드백 ID → 원인 → 수정(커밋) → 재테스트 | 수정·재테스트 |
| `RECRUIT_MESSAGE.md` | 카톡·메일 부탁 메시지 | 모집 |
| (저장소 밖) 테스터별 블록 폴더 `U1`~`U4` | 테스터마다 다른 실제 DC 합성 로그(가림 처리) + `TASK.txt` + `known_errors_start.txt`. **T3·T4는 이 로그로 한다.** 정답지는 진행자만 본다 | 테스터마다 자기 폴더만 전달 |
| `samples/usertest_dc_new_error.log` | **합성** DC 로그 (공개용 예비 로그: 블록 폴더를 줄 수 없을 때나 연습용) | 필요할 때만 |

### 예비 로그 `samples/usertest_dc_new_error.log` 기대 결과 (테스터별 블록 로그의 기대 결과는 진행자용 정답지에 있음) (2026-12-11, `sim_notify.py` a45d929로 확인)
| 조건 | 판정 | errors | NEW | known |
|---|---|---|---|---|
| known 목록 없이 `check` | FAIL | 5 | - | - |
| 기본 `known_errors.txt` + `--new-only` (T3) | FAIL | 5 | 2 (VER-41, UPF-401) | 3 |
| known에 `UPF-401` 추가 후 (T4) | FAIL | 5 | 1 (VER-41) | 4 |

이 파일은 `tests/eval.py` 고정 세트에 들어 있지 않다. 판정 규칙이나 기본 known 목록이 바뀌면 위 값을 다시 확인한다:
```
python3 sim_notify.py check --log docs/user_test/samples/usertest_dc_new_error.log --known known_errors.txt --new-only
```
(Windows 콘솔에서 출력 인코딩 오류가 나면 Git Bash에서 `PYTHONIOENCODING=utf-8` 을 붙여 실행.)
