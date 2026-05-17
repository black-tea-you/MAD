# 구조 변경 요약 (2026-04-19)



## 레포지토리 디렉터리·모듈



- **소스**: `run_baseline.py` — Gemini 기본 모델 폴백 문자열만 변경(`code_changes.md`).

- **패키지 구조**: 변경 없음.



## 산출물 레이아웃 (실험 아티팩트)



- 규칙 동일: `Optimized/YYYY-MM-DD/te_HHMMSS_<tag>_rN/`, `te_batch_HHMMSS_<tag>/`.

- **당일 배치 3종** (모두 repeat=3, `gemini-2.5-flash`):

  - `te_batch_022247_high_r3_gemini_high_data`

  - `te_batch_024203_low_r3_gemini_low_data`

  - `te_batch_025034_mid_r3_gemini_mid_data`



## `.maestro/reports/2026-04-19/` 문서 트리



```

.maestro/reports/2026-04-19/

  INDEX_turn_eval_2026-04-19.md          # 세션 목차

  code_changes.md

  plan_changes.md

  structure_changes.md                   # (현재 파일)

  turn_eval_langgraph_repeat3_rubric_analysis.md

  turn_eval_langgraph_repeat3_low_data_rubric_analysis.md

  turn_eval_langgraph_repeat3_mid_data_rubric_analysis.md

  turn_eval_smoke_t1_setting_mismatch_low_mid_intent_trace.md

  turn_eval_tier_high_mid_low_rubric_mean_compare.md

```



## 그 외 문서



- 실행 방법: `docs/TURN_EVAL_LANGGRAPH.md`, `docs/TURN_EVAL_RUN_MODES_GUIDE.md` (변경 없음).

## 재현 스크립트

- `scripts/tier_rubric_mean_compare_high_mid_low.py` — high/mid/low repeat=3 루브릭 스칼라 슬롯 평균 요약(콘솔).

