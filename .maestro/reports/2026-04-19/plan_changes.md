# 계획 변경 요약 (2026-04-19)



## 목차



- 당일 Turn_eval 산출·분석 문서 **한눈에**: **`INDEX_turn_eval_2026-04-19.md`**



## 반영·완료된 작업



### LangGraph Turn_eval (repeat=3, Gemini, sequential, 대화 5×턴 4)



| 티어 | 태그 | 배치 폴더 (`Optimized/2026-04-19/`) |

|------|------|--------------------------------------|

| high | `high_r3_gemini` | `te_batch_022247_high_r3_gemini_high_data` |

| low | `low_r3_gemini` | `te_batch_024203_low_r3_gemini_low_data` |

| mid | `mid_r3_gemini` | `te_batch_025034_mid_r3_gemini_mid_data` |



- **평가 모델**: `gemini-2.5-flash` — 레포 폴백은 `run_baseline.py`에서 `gemini-2.5-flash`로 고정(`code_changes.md`).



### `.maestro/reports/2026-04-19/` 문서



- **루브릭 repeat 분석**: `turn_eval_langgraph_repeat3_rubric_analysis.md`(high), `turn_eval_langgraph_repeat3_low_data_rubric_analysis.md`, `turn_eval_langgraph_repeat3_mid_data_rubric_analysis.md` — 티어별 요약, low/mid는 **동일 R키 max−min ≥ 2** 절 + **전체** 변동 표 병기.

- **의도 추적**: `turn_eval_smoke_t1_setting_mismatch_low_mid_intent_trace.md` — smoke t1 골드 `SETTING` vs 예측 불일치의 사용자 발화·`intent_cot`, 관련 프롬프트 경로; **문면 해석은 CREATION에 가깝다는 라벨링 관점** 정리.

- **티어 간 루브릭 평균**: `turn_eval_tier_high_mid_low_rubric_mean_compare.md` — repeat=3 스칼라 평균·티어 차; **예측≠골드** 슬롯은 별도 표. 재현: `uv run python scripts/tier_rubric_mean_compare_high_mid_low.py`.



## 관찰·후속 검토 후보



- **반복 일관성** — 각 `te_batch_*`의 `consistency_report.json`, `consistency_rubrics_only.json`.

- **high** — `S001#r0011#t1` 골드 `SETTING` vs 예측 `CREATION` 고정.

- **low/mid smoke t1** — 골드 `SETTING` vs 모델 `CREATION`/`EXPLORATION`; 벤치 **메타 규칙 선언** 라벨 vs **문면 행위(코딩·구현·설명)** 라벨 이중 타당성 — 골드 수정 vs 프롬프트 보강 vs 평가 지표 분리 중 합의.

- **mid** — 루브릭 변동 턴 비율이 high/low 대비 가장 큼(`turn_eval_langgraph_repeat3_mid_data_rubric_analysis.md`).



## 출력 경로 (참고)



- high: `te_022247_high_r3_gemini_high_data_r{1,2,3}`, `te_batch_022247_high_r3_gemini_high_data`

- low: `te_024203_low_r3_gemini_low_data_r{1,2,3}`, `te_batch_024203_low_r3_gemini_low_data`

- mid: `te_025034_mid_r3_gemini_mid_data_r{1,2,3}`, `te_batch_025034_mid_r3_gemini_mid_data`

