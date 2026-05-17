# 코드 변경 요약 (2026-04-19)

## Gemini 기본 평가 모델 고정

- **`run_baseline.py`** — `LLM_PROVIDER=gemini`이고 환경변수 `GEMINI_MODEL`이 비어 있을 때의 기본값을 `gemini-2.0-flash`에서 **`gemini-2.5-flash`**로 변경함.
- **영향**: `run_turn_eval_langgraph.py`의 `eval_model = os.getenv("GEMINI_MODEL", MODEL_NAME)` 등, `run_baseline`에서 `MODEL_NAME`을 가져오는 모든 경로에서 동일한 폴백이 적용됨.
- **주의**: `.env`에 `GEMINI_MODEL`이 명시되어 있으면 기존과 같이 해당 값이 우선함.

## 실행만 수행 (코드 diff 없음)

- **`run_turn_eval_langgraph.py`** — 동일 조건으로 **`high_data.jsonl`**, **`low_data.jsonl`**, **`mid_data.jsonl`** 각각 repeat=3 평가 실행. 산출·분석 목차는 **`INDEX_turn_eval_2026-04-19.md`**, 계획 요약은 `plan_changes.md`.
