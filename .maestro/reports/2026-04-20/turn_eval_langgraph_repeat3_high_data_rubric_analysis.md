# LangGraph repeat=3 — high_data 루브릭 변동 분석 (2026-04-20)

> **문서일** 2026-04-20 / **산출물 디렉터리** `Optimized/2026-04-19/…` (실행 시스템 날짜 기준).

## 출처

- 배치: `Optimized/2026-04-19/te_batch_221547_high_r3_gemini_high_data/`
- 근거 JSON: `consistency_rubrics_only.json` (`rubric_breakdown`만 r1/r2/r3 회차 비교)
- 데이터: `data/NEW_MT_BENCH/high_data.jsonl`
- 파이프라인: `run_turn_eval_langgraph.py`, `sample_seed=42`, `repeat=3`, `max_concurrent=5`, `mt_sample_mode=sequential`
- 평가 모델: `run_meta.json`의 `eval_model` = **`gemini-2.5-flash`**

## 요약 지표

| 지표 | 값 |
|------|-----|
| 비교 대상 턴 수 | 20 |
| 3회 모두 동일 (`all_runs_identical`) | **8 / 20** |
| 회차 간 차이 있음 | **12 / 20** |

> 골드 `intent` 열은 데이터 라벨이며, 실제 채점 축은 각 회차의 **`predicted_intent`**(Node1)에 맞춰진 `rubric_breakdown`이다. 의도가 회차마다 달라지면 허용 루브릭 집합 자체가 달라질 수 있다.

## 골드 `intent` vs `predicted_intent` (Node1)

- 근거: 각 회차 `te_221547_high_r3_gemini_high_data_r1/turn_eval_runs.json` 등 — 레코드 필드 `intent`(골드)와 `predicted_intent`.

| 지표 | 값 |
|------|-----|
| 3회 모두 골드와 동일 | **20 / 20** |
| 한 회차라도 골드 ≠ 예측 | **0 / 20** |
| 회차 간 `predicted_intent` 자체가 바뀐 턴 | **0 / 20** |

이번 배치에서는 **20/20 턴 모두** 3회 `predicted_intent`가 골드와 일치했고, 회차 간 의도 표기도 변하지 않았다.

## 루브릭: 동일 R키 기준 회차 간 점수 차이 ≥2

각 턴·각 `R1`–`R4` 키에 대해 r1·r2·r3 점수의 **max − min**이 **2 이상**인 경우만 기록한다.

| 샘플 id (gold intent) | 키 | 값(r1→r3) | max−min |
|------------------------|-----|------------|---------|
| S005 …#t4 (FOLLOW_UP) | **R4** | 5,3,5 | **2** |

## 회차 간 루브릭이 달랐던 턴 (12개)

| 샘플 id (gold intent) | r1 | r2 | r3 | 비고 |
|------------------------|----|----|-----|------|
| S001 …#t2 (CREATION) | R1:4,R2:4,R3:4 | R1:4,R2:4,R3:3 | R1:4,R2:4,R3:4 | 회차별 ±1 등 소폭 변동 |
| S002 …#t1 (SETTING) | R2:4,R3:4 | R2:4,R3:4 | R2:4,R3:3 | 회차별 ±1 등 소폭 변동 |
| S002 …#t2 (CREATION) | R1:3,R2:4,R3:2 | R1:4,R2:4,R3:2 | R1:4,R2:4,R3:2 | 회차별 ±1 등 소폭 변동 |
| S002 …#t4 (FOLLOW_UP) | R4:4 | R4:5 | R4:5 | 회차별 ±1 등 소폭 변동 |
| S003 …#t1 (SETTING) | R2:4,R3:3 | R2:4,R3:4 | R2:4,R3:3 | 회차별 ±1 등 소폭 변동 |
| S003 …#t2 (CREATION) | R1:5,R2:4,R3:3 | R1:4,R2:4,R3:4 | R1:4,R2:4,R3:4 | 회차별 ±1 등 소폭 변동 |
| S003 …#t3 (REFINEMENT) | R1:5,R2:4,R3:3,R4:5 | R1:4,R2:4,R3:3,R4:5 | R1:4,R2:4,R3:3,R4:5 | 회차별 ±1 등 소폭 변동 |
| S004 …#t2 (CREATION) | R1:4,R2:4,R3:2 | R1:3,R2:4,R3:3 | R1:3,R2:4,R3:3 | 회차별 ±1 등 소폭 변동 |
| S004 …#t3 (REFINEMENT) | R1:4,R2:4,R3:4,R4:5 | R1:4,R2:4,R3:4,R4:5 | R1:4,R2:4,R3:3,R4:5 | 회차별 ±1 등 소폭 변동 |
| S005 …#t2 (CREATION) | R1:4,R2:4,R3:2 | R1:4,R2:4,R3:3 | R1:4,R2:4,R3:2 | 회차별 ±1 등 소폭 변동 |
| S005 …#t3 (REFINEMENT) | R1:4,R2:4,R3:4,R4:5 | (파싱 실패/None) | R1:4,R2:4,R3:4,R4:5 | 일부 회차 `rubric_breakdown` 없음(Node2 파싱 실패) |
| S005 …#t4 (FOLLOW_UP) | R4:5 | R4:3 | R4:5 | **R4** max−min=2 (5,3,5) |

## 3회 모두 동일했던 턴 (8개)

- S001 …#t1 (SETTING)  
- S001 …#t3 (REFINEMENT)  
- S001 …#t4 (FOLLOW_UP)  
- S002 …#t3 (REFINEMENT)  
- S003 …#t4 (FOLLOW_UP)  
- S004 …#t1 (SETTING)  
- S004 …#t4 (FOLLOW_UP)  
- S005 …#t1 (SETTING)  

## 이전 배치와의 대략적 비교

| 항목 | 이전 실행 `te_batch_022247_high_r3_gemini_high_data` (리포트 2026-04-19) | 이번 실행 `te_batch_221547_high_r3_gemini_high_data` |
|------|--------------------------------------------------------------------------|------------------------------------------------------|
| 3회 루브릭 동일 | 7 / 20 | **8 / 20** |
| 회차 간 루브릭 차이 | 13 / 20 | **12 / 20** |
| 골드 의도 3회 일치 | 19 / 20 (S001 #t1만 CREATION 고정 오류) | **20 / 20** |
| Node1 회차 간 `predicted_intent` 변동 | 0 / 20 | **0 / 20** |
| 동일 R키 기준 max−min ≥ 2 | S001 #t4의 R4 등 | **S005 …#t4의 R4** (5, 3, 5) |

프롬프트(`n1`/`n2` YAML) 보강 이후 재실행이므로, **S001 #t1 SETTING**이 3회 모두 **골드와 일치**한 점이 가장 큰 차이로 읽힌다. 루브릭 완전 동일 턴 수는 소폭 증가(7→8)했고, 변동 턴은 1개 감소했다.

## 해석 (간단)

1. Node1이 **골드와 3회 모두 일치**하면, 루브릭 변동은 **Node2 앵커 적용·요약(Context) 차이**에서 주로 발생한다.
2. `rubric_breakdown`이 `None`인 회차가 있으면 consistency 표에서도 해당 키 비교가 왜곡될 수 있으므로, `turn_eval_runs_raw`와 Node2 원문을 함께 본다.
3. FOLLOW_UP(R4 단일)은 회차에 따라 3~5로 흔들리기 쉬우니, 리포트의 **≥2** 절과 병행해 읽는 것이 좋다.

## 관련 파일

- `Optimized/2026-04-19/te_221547_high_r3_gemini_high_data_r1/turn_eval_runs.json`
- `Optimized/2026-04-19/te_221547_high_r3_gemini_high_data_r2/turn_eval_runs.json`
- `Optimized/2026-04-19/te_221547_high_r3_gemini_high_data_r3/turn_eval_runs.json`
- `Optimized/2026-04-19/te_batch_221547_high_r3_gemini_high_data/consistency_report.json`
- `Optimized/2026-04-19/te_batch_221547_high_r3_gemini_high_data/consistency_rubrics_only.json`
