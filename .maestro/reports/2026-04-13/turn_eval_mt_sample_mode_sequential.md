# Turn_eval MT JSONL — 대화 샘플링 `sequential` 모드 추가 (2026-04-13)

## 배경

- 기본 동작(`TURN_EVAL_SAMPLE_SIZE` < JSONL 대화 줄 수)에서는 `random.sample`으로 **대화(줄)를 무작위**로 골랐다. 시드로 재현 가능하지만 **파일 앞쪽 대화를 고정**해 쓰기 어렵다.
- `TURN_EVAL_SAMPLE_SIZE=1`일 때도 **첫 줄이 아니라** 임의 한 줄이 선택됐다.
- 한 JSONL 세트(예: `smoke-001`)를 **파일 순서대로** 쓰려면, 앞에서부터 N줄만 고르는 모드가 필요했다.

## 변경 요약

| 구분 | 내용 |
|------|------|
| `run_turn_eval_mad_optimizer.py` | `TURN_EVAL_MT_SAMPLE_MODE` 지원. `sample_mt_dialogue_records()` 추가. MT JSONL 경로에서 `random` / `sequential` 분기. |
| `.env.example` | `# TURN_EVAL_MT_SAMPLE_MODE=sequential` 예시 주석. |
| `Jupyter_Colab/P_p_end.ipynb` | `MT_SAMPLE_MODE = "sequential"` 및 `env["TURN_EVAL_MT_SAMPLE_MODE"]` 설정 (1회 실행 셀·×3 반복 셀). |

## 환경변수

| 변수 | 기본값 | 설명 |
|------|--------|------|
| `TURN_EVAL_MT_SAMPLE_MODE` | `random` | MT JSONL 전용. `sequential`이면 **파일 상단부터** `min(TURN_EVAL_SAMPLE_SIZE, 대화 수)`개 대화를 **순서 유지**로 사용. `TURN_EVAL_SAMPLE_SIZE >=` 대화 수면 전체 파일 순서(기존과 동일). |

## 성능

- 샘플링 로직만 변경. **동일 샘플·동일 턴 수**면 LLM 호출 횟수·스크립트 오버헤드는 실질적으로 동일.

## 관련 코드 위치

- 모듈 docstring(Env 설명): `run_turn_eval_mad_optimizer.py` 상단.
- 함수: `sample_mt_dialogue_records`, `sample_rows` 인근.
- MT 분기: `main` 내 `TURN_EVAL_MT_JSONL` 처리 블록 (`sample_mt_dialogue_records` 호출, `run_meta_extra["mt_sample_mode"]`, 로그 `mode=`).

## 한 대화만 평가할 때

- JSONL을 **한 줄짜리**로 두거나,
- `TURN_EVAL_MT_SAMPLE_MODE=sequential` + `TURN_EVAL_SAMPLE_SIZE=1` → **파일 첫 번째 대화**만 사용.

## 단일 대화 내 턴 순서

- `expand_mt_records_to_eval_rows`는 `meta.intent_gold` 배열 순서를 따른다(데이터에 turn 1→2→3… 순으로 넣는 전제).
