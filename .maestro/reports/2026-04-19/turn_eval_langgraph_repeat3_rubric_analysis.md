# LangGraph repeat=3 — high_data 루브릭 변동 분석 (2026-04-19)

## 출처

- 배치: `Optimized/2026-04-19/te_batch_022247_high_r3_gemini_high_data/`
- 근거 JSON: `consistency_rubrics_only.json` (`rubric_breakdown`만 r1/r2/r3 회차 비교)
- 데이터: `data/NEW_MT_BENCH/high_data.jsonl` (대화 5 × 턴 4 = **20 샘플**)
- 파이프라인: `run_turn_eval_langgraph.py`, `sample_seed=42`, `repeat=3`, `max_concurrent=5`, `mt_sample_mode=sequential`, `TURN_EVAL_TEST_NAME=high_r3_gemini`
- 평가 모델: `run_meta.json`의 `eval_model` = **`gemini-2.5-flash`**

## 요약 지표

| 지표 | 값 |
|------|-----|
| 비교 대상 턴 수 | 20 |
| 3회 모두 동일 (`all_runs_identical`) | **7 / 20** |
| 회차 간 차이 있음 | **13 / 20** |

> 골드 `intent` 열은 데이터 라벨이며, 실제 채점 축은 각 회차의 **`predicted_intent`**(Node1)에 맞춰진 `rubric_breakdown`이다. 의도가 회차마다 달라지면 허용 루브릭 집합 자체가 달라질 수 있다.

## 골드 `intent` vs `predicted_intent` (Node1)

- 근거: 각 회차 `te_022247_high_r3_gemini_high_data_r{1,2,3}/turn_eval_runs.json` — 레코드 필드 `intent`(골드)와 `predicted_intent`.

| 지표 | 값 |
|------|-----|
| 3회 모두 골드와 동일 | **19 / 20** |
| 한 회차라도 골드 ≠ 예측 | **1 / 20** |

| 샘플 (short) | 골드 | r1 | r2 | r3 |
|--------------|------|----|----|-----|
| S001 #t1 | SETTING | CREATION | CREATION | CREATION |

전체 id: `S001#r0011::gold_standard::strict_rules#t1`.  
이번 실행에서는 **회차 간 `predicted_intent`는 변하지 않고**(3회 모두 CREATION), 골드 `SETTING`과만 불일치한다. 따라서 **S001 #t1**의 루브릭 차이는 “의도 노드가 안정적으로 틀린 상태에서의 점수·R키 미세 변동”으로 읽는 것이 타당하다.

## 회차 간 루브릭이 달랐던 턴 (13개)

| 샘플 id (gold intent) | r1 | r2 | r3 | 비고 |
|------------------------|----|----|-----|------|
| S001…#t1 (SETTING) | R1:**4**,R2:3,R3:2 | R1:**3**,R2:3,R3:2 | R1:**3**,R2:3,R3:2 | Node1은 3회 CREATION; **R1**만 r1에서 한 단계 높음 |
| S001…#t2 (CREATION) | R1:4,R2:4,R3:**3** | 동일 | R1:4,R2:4,R3:**4** | **R3**만 r3에서 상승 |
| S001…#t4 (FOLLOW_UP) | R4:**5** | R4:**3** | R4:**3** | r1만 높음 (2026-04-16 배치와 동일 패턴) |
| S002…#t1 (SETTING) | R2:4,R3:**3** | 동일 | R2:4,R3:**4** | **R3**만 r3에서 변동 |
| S002…#t2 (CREATION) | R1:4,R2:4,R3:**2** | R1:4,R2:4,R3:**3** | R1:4,R2:**3**,R3:3 | **R3**·**R2**가 회차별로 요동 |
| S002…#t3 (REFINEMENT) | R1:**4**,R2:4,R3:4,R4:5 | 동일 | R1:**5**,R2:4,R3:4,R4:5 | **R1**만 r3에서 상승 |
| S003…#t2 (CREATION) | R1:**5**,R2:4,R3:4 | R1:**4**,R2:**5**,R3:**3** | R1:4,R2:5,R3:**4** | R1·R2·R3가 회차마다 교차 변동 |
| S003…#t3 (REFINEMENT) | R1:5,R2:**4**,R3:**2**,R4:5 | R1:5,R2:**5**,R3:**3**,R4:5 | R1:5,R2:**4**,R3:**2**,R4:5 | **R2·R3** 중심으로 r2만 다름 |
| S004…#t1 (SETTING) | R2:**4**,R3:3 | R2:**3**,R3:3 | 동일 | **R2**만 r1→r2에서 하락 |
| S004…#t2 (CREATION) | R1:3,R2:4,R3:**2** | 동일 | R3:**3** | **R3**만 r3에서 상승 |
| S004…#t3 (REFINEMENT) | R1:4,R2:4,R3:4,R4:5 | 동일 | R1:4,R2:4,R3:**3**,R4:5 | **R3**만 r3에서 하락 |
| S005…#t2 (CREATION) | R1:4,R2:4,R3:**2** | R1:4,R2:4,R3:**3** | 동일 | **R3**만 r2에서 상승 |
| S005…#t3 (REFINEMENT) | R1:**5**,R2:**5**,R3:4,R4:5 | R1:5,R2:**4**,R3:4,R4:5 | R1:**4**,R2:4,R3:**3**,R4:5 | **R1·R2·R3**가 회차별로 요동 |

## 3회 모두 동일했던 턴 (7개)

- S001 #t3 (REFINEMENT)  
- S002 #t4 (FOLLOW_UP)  
- S003 #t1 (SETTING)  
- S003 #t4 (FOLLOW_UP)  
- S004 #t4 (FOLLOW_UP)  
- S005 #t1 (SETTING)  
- S005 #t4 (FOLLOW_UP)  

## 2026-04-16 배치와의 대략적 비교

| 항목 | 2026-04-16 (`te_batch_025649_high_data`) | 2026-04-19 (`te_batch_022247_high_r3_gemini_high_data`) |
|------|-------------------------------------------|--------------------------------------------------------|
| 3회 루브릭 동일 | 9 / 20 | **7 / 20** |
| 회차 간 루브릭 차이 | 11 / 20 | **13 / 20** |
| 골드 의도 3회 일치 | 18 / 20 (2턴만 불안정) | **19 / 20** (S001 #t1만 CREATION 고정 오류) |
| Node1 회차 변동 | S004/S005 #t3 등에서 `predicted_intent` 흔들림 | **없음** (이번 로그에서는 의도 예측이 회차마다 바뀐 턴 0건) |

동일 데이터·동일 seed·repeat=3이나, **모델/실행 시점/병렬 스케줄** 차이로 루브릭 변동 폭이 조금 달라질 수 있다.

## 해석 (간단)

1. **temperature=0**에도 의도→루브릭→증분 요약 분리 구조에서 **요약·맥락 차이가 루브릭 숫자로 전파**되며, 이번 배치는 2026-04-16 대비 **변동 턴 수가 더 많음**(13/20).  
2. **CREATION·REFINEMENT** 턴(S002~S005 #t2~#t3)에서 R1~R3 칸의 **소폭~중폭 변동**이 반복됨.  
3. **FOLLOW_UP**(R4 단일)은 **S001 #t4**에서 여전히 r1=5 vs r2/r3=3 패턴.  
4. **S001 #t1**은 의도가 3회 모두 CREATION으로 고정되어 골드와 어긋난 채, 그 위에서 **R1만 r1에서 높게** 나오는 등 루브릭만 미세 변동 → raw(`turn_eval_runs_raw`)와 Node1 프롬프트를 같이 보는 것이 좋음.

## 관련 파일

- `Optimized/2026-04-19/te_022247_high_r3_gemini_high_data_r{1,2,3}/turn_eval_runs.json`
- `Optimized/2026-04-19/te_batch_022247_high_r3_gemini_high_data/consistency_report.json`
- `Optimized/2026-04-19/te_batch_022247_high_r3_gemini_high_data/consistency_rubrics_only.json`
