# Turn_eval 세션 인덱스 (2026-04-19)

LangGraph `run_turn_eval_langgraph.py`, `repeat=3`, `gemini-2.5-flash`, `NEW_MT_BENCH` high / low / mid 및 분석·의도 추적 문서를 한곳에 모은 목차이다. 상세 계획 요약은 `plan_changes.md`를 본다.

---

## 1. `Optimized/2026-04-19/` 실행 산출

| 티어 | JSONL | 태그 (`TURN_EVAL_TEST_NAME`) | repeat 폴더 prefix | 배치 폴더 |
|------|--------|------------------------------|--------------------|-----------|
| high | `high_data.jsonl` | `high_r3_gemini` | `te_022247_high_r3_gemini_high_data_r{1,2,3}` | `te_batch_022247_high_r3_gemini_high_data` |
| low | `low_data.jsonl` | `low_r3_gemini` | `te_024203_low_r3_gemini_low_data_r{1,2,3}` | `te_batch_024203_low_r3_gemini_low_data` |
| mid | `mid_data.jsonl` | `mid_r3_gemini` | `te_025034_mid_r3_gemini_mid_data_r{1,2,3}` | `te_batch_025034_mid_r3_gemini_mid_data` |

각 배치 폴더: `consistency_report.json`, `consistency_rubrics_only.json`, `batch_meta.json`.

---

## 2. `.maestro/reports/2026-04-19/` 분석·추적 문서

| 파일 | 내용 |
|------|------|
| `turn_eval_langgraph_repeat3_rubric_analysis.md` | high repeat=3 루브릭·의도 요약, 2026-04-16 배치와 비교 |
| `turn_eval_langgraph_repeat3_low_data_rubric_analysis.md` | low — **≥2 스팬** 절 + **전체** 변동 턴 표, high와 비교 |
| `turn_eval_langgraph_repeat3_mid_data_rubric_analysis.md` | mid — 동일 구조, high/low와 비교 |
| `turn_eval_smoke_t1_setting_mismatch_low_mid_intent_trace.md` | smoke t1 골드 `SETTING` vs 모델 `CREATION`/`EXPLORATION` — 사용자 `text`·`intent_cot` 발췌, 관련 프롬프트·과거 리포트 경로, **라벨링 관점(문면은 CREATION에 가깝다는 읽기)** |
| `turn_eval_tier_high_mid_low_rubric_mean_compare.md` | high/mid/low repeat=3 **루브릭 스칼라 평균**·티어 차; **예측≠골드** 슬롯은 별도 표 |

데일리 분할: `code_changes.md`, `plan_changes.md`, `structure_changes.md`.

---

## 3. 코드 레포 변경 (요약)

- `run_baseline.py`: Gemini 기본 모델 폴백 `gemini-2.5-flash` (`code_changes.md`).

---

## 4. 의도 프롬프트·과거 메모 (참고만)

- `code/graph/prompt/n1_intent_classifier.yaml` — Node1 SETTING vs CREATION 등.
- `.maestro/reports/2026-04-13/turn_eval_setting_creation_mismatch_cases.md`, `2026-04-12/turn_eval_low_mid_high_tier_audit.md`.
