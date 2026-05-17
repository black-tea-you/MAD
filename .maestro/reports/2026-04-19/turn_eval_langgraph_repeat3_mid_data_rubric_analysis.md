# LangGraph repeat=3 — mid_data 루브릭 변동 분석 (2026-04-19)

## 출처

- 배치: `Optimized/2026-04-19/te_batch_025034_mid_r3_gemini_mid_data/`
- 근거 JSON: `consistency_rubrics_only.json` (`rubric_breakdown`만 r1/r2/r3 회차 비교)
- 데이터: `data/NEW_MT_BENCH/mid_data.jsonl` (대화 5 × 턴 4 = **20 샘플**, 시드 `smoke-001` … `smoke-005`)
- 파이프라인: `run_turn_eval_langgraph.py`, `sample_seed=42`, `repeat=3`, `max_concurrent=5`, `mt_sample_mode=sequential`, `TURN_EVAL_TEST_NAME=mid_r3_gemini`
- 평가 모델: `run_meta.json`의 `eval_model` = **`gemini-2.5-flash`**

## 요약 지표

| 지표 | 값 |
|------|-----|
| 비교 대상 턴 수 | 20 |
| 3회 모두 동일 (`all_runs_identical`) | **6 / 20** |
| 회차 간 차이 있음 | **14 / 20** |

> 골드 `intent` 열은 데이터 라벨이며, 실제 채점 축은 각 회차의 **`predicted_intent`**(Node1)에 맞춰진 `rubric_breakdown`이다. 의도가 회차마다 달라지면 허용 루브릭 집합 자체가 달라질 수 있다.

## 골드 `intent` vs `predicted_intent` (Node1)

- 근거: 각 회차 `te_025034_mid_r3_gemini_mid_data_r{1,2,3}/turn_eval_runs.json` — 레코드 필드 `intent`(골드)와 `predicted_intent`.

| 지표 | 값 |
|------|-----|
| 3회 모두 골드와 동일 | **16 / 20** |
| 한 회차라도 골드 ≠ 예측 | **4 / 20** |
| 회차 간 `predicted_intent` 자체가 바뀐 턴 | **0 / 20** |

| 샘플 (short) | 골드 | r1 | r2 | r3 |
|--------------|------|----|----|-----|
| smoke-002 #t1 | SETTING | CREATION | CREATION | CREATION |
| smoke-003 #t1 | SETTING | CREATION | CREATION | CREATION |
| smoke-004 #t1 | SETTING | CREATION | CREATION | CREATION |
| smoke-005 #t1 | SETTING | CREATION | CREATION | CREATION |

위 4턴은 **3회 모두 동일하게** 골드 `SETTING` 대신 `CREATION`으로 고정된다. **smoke-001 #t1**은 3회 모두 골드·예측 일치(`SETTING`)인 반면, 루브릭 수치는 회차 간 미세 변동만 있다(아래 **≥2** 절에는 해당 없음 — 모든 R키 max−min ≤ 1).

## 루브릭: 동일 R키 기준 회차 간 점수 차이 ≥2

각 턴·각 `R1`–`R4` 키에 대해 r1·r2·r3 점수의 **max − min**이 **2 이상**인 경우만 기록한다.

| 샘플 id (gold intent) | 키 | r1 | r2 | r3 | max−min | 비고 |
|------------------------|-----|----|----|-----|---------|------|
| smoke-004…#t4 (FOLLOW_UP) | **R4** | 5 | 3 | 5 | **2** | r2만 낮음 (high S001 #t4와 유사 패턴) |
| smoke-005…#t3 (REFINEMENT) | **R3** | 2 | 4 | 3 | **2** | r2에서 피크 |
| smoke-005…#t4 (FOLLOW_UP) | **R4** | 3 | 3 | 5 | **2** | r3만 상승 |

**그 외** — 회차 간 `rubric_breakdown`이 달랐던 턴은 **11개** 더 있으나, 모든 R키에 대해 **max−min ≤ 1**이다. (변동 턴 총 14개 중 **≥2 스팬은 위 3건·3키**뿐.)

## 회차 간 루브릭이 달랐던 턴 (14개) — 전체

아래는 동일 턴에서 r1·r2·r3의 `rubric_breakdown`이 **한 칸이라도** 달랐던 경우 전부이다.

| 샘플 id (gold intent) | r1 | r2 | r3 | 비고 |
|------------------------|----|----|-----|------|
| smoke-001…#t1 (SETTING) | R2:4,R3:3 | 동일 | R2:**5**,R3:**4** | Node1 일치; **R2·R3**만 r3에서 상승 |
| smoke-001…#t2 (CREATION) | R1:4,R2:4,R3:4 | R1:4,R2:**3**,R3:4 | R1:4,R2:4,R3:4 | **R2**만 r2에서 하락 |
| smoke-001…#t3 (REFINEMENT) | R1:4,R2:4,R3:2,R4:5 | 동일 | R1:**3**,R2:4,R3:2,R4:5 | **R1**만 r3에서 하락 |
| smoke-002…#t2 (CREATION) | R1:4,R2:3,R3:3 | 동일 | R1:4,R2:**4**,R3:3 | **R2**만 r3에서 상승 |
| smoke-002…#t3 (REFINEMENT) | R1:3,R2:4,R3:4,R4:5 | 동일 | R1:**4**,R2:4,R3:4,R4:5 | **R1**만 r3에서 상승 |
| smoke-003…#t2 (CREATION) | R1:3,R2:4,R3:2 | 동일 | R1:**4**,R2:4,R3:**3** | **R1·R3**가 r3에서 상승 |
| smoke-003…#t3 (REFINEMENT) | R1:**5**,R2:4,R3:3,R4:5 | R1:**4**,R2:4,R3:3,R4:5 | R1:4,R2:**5**,R3:**4**,R4:5 | R1·R2·R3가 회차별 교차 |
| smoke-004…#t1 (SETTING) | R1:3,R2:3,R3:3 | 동일 | R1:**4**,R2:**4**,R3:**4** | *Node1은 3회 CREATION*; r3에서 전 칸 상승 |
| smoke-004…#t2 (CREATION) | R1:**4**,R2:4,R3:2 | R1:**3**,R2:4,R3:2 | 동일 | **R1**만 r1→r2에서 하락 |
| smoke-004…#t4 (FOLLOW_UP) | R4:**5** | R4:**3** | R4:**5** | r2만 낮음; **max−min=2** |
| smoke-005…#t1 (SETTING) | R1:3,R2:4,R3:2 | R1:3,R2:**3**,R3:2 | R1:3,R2:4,R3:2 | *Node1 3회 CREATION*; **R2**만 r2에서 하락 |
| smoke-005…#t2 (CREATION) | R1:3,R2:4,R3:2 | R1:3,R2:4,R3:**3** | 동일 | **R3**만 r2에서 상승 |
| smoke-005…#t3 (REFINEMENT) | R1:4,R2:4,R3:**2**,R4:5 | R1:4,R2:**5**,R3:**4**,R4:5 | R1:4,R2:4,R3:**3**,R4:5 | **R2·R3** 요동; **R3** span=**2** |
| smoke-005…#t4 (FOLLOW_UP) | R4:3 | R4:3 | R4:**5** | r3만 상승; **max−min=2** |

## 3회 모두 동일했던 턴 (6개)

- smoke-001 #t4 (FOLLOW_UP)  
- smoke-002 #t1 (SETTING) — *골드 `SETTING` vs 예측 `CREATION`이나 루브릭 3회 동일*  
- smoke-002 #t4 (FOLLOW_UP)  
- smoke-003 #t1 (SETTING) — *의도 불일치·루브릭 동일*  
- smoke-003 #t4 (FOLLOW_UP)  
- smoke-004 #t3 (REFINEMENT)  

## 같은 날 high / low / mid 비교 (2026-04-19, 모두 gemini-2.5-flash·repeat=3)

| 항목 | high (`te_batch_022247_…`) | low (`te_batch_024203_…`) | mid (`te_batch_025034_…`) |
|------|----------------------------|---------------------------|---------------------------|
| 3회 루브릭 동일 | 7 / 20 | 12 / 20 | **6 / 20** |
| 회차 간 루브릭 차이 | 13 / 20 | 8 / 20 | **14 / 20** |
| 골드 의도 3회 일치 | 19 / 20 | 15 / 20 | **16 / 20** |
| Node1 회차 간 의도 변동 | 0 / 20 | 1 / 20 | **0 / 20** |
| 동일 R키 기준 max−min ≥ 2 | S001 #t4 `R4` (5,3,3) | smoke-003 #t2 `R3` (3,2,4) | **smoke-004 #t4 `R4`(5,3,5), smoke-005 #t3 `R3`(2,4,3), smoke-005 #t4 `R4`(3,3,5)** |

mid는 **루브릭 변동 턴 비율이 세 티어 중 가장 높음**(14/20)이고, **3회 완전 동일 턴은 가장 적음**(6/20). 의도 정합성은 high보다 나쁘고 low보다는 나은 중간대(16/20).

## 해석 (간단)

1. **temperature=0**·동일 파이프라인인데도, 티어별로 **루브릭 변동성은 mid > high > low** 순으로 크게 나타남 — mid 스모크는 턴 길이·복잡도가 low보다 길어 **증분 요약 노드** 영향이 누적될 여지가 큼.  
2. **t1 `SETTING`** 오류는 low와 같이 **4개 시드(smoke-002~005)**에서 반복되나, mid에서는 **smoke-001**만 t1에서 정답 의도를 맞춤.  
3. **FOLLOW_UP·R4**는 high의 S001 #t4와 유사하게 **smoke-004 #t4**에서 5↔3 패턴이 재현됨; 추가로 **smoke-005 #t4**도 R4에서 2점 스팬.  
4. **smoke-005 #t3**은 REFINEMENT에서 **R3**가 2·4·3으로 **2점 스팬** — raw(`turn_eval_runs_raw`)와 직전 요약 길이를 같이 보면 좋음.

## 관련 파일

- `Optimized/2026-04-19/te_025034_mid_r3_gemini_mid_data_r{1,2,3}/turn_eval_runs.json`
- `Optimized/2026-04-19/te_batch_025034_mid_r3_gemini_mid_data/consistency_report.json`
- `Optimized/2026-04-19/te_batch_025034_mid_r3_gemini_mid_data/consistency_rubrics_only.json`
