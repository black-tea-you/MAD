# LangGraph repeat=3 — low_data 루브릭 변동 분석 (2026-04-19)

## 출처

- 배치: `Optimized/2026-04-19/te_batch_024203_low_r3_gemini_low_data/`
- 근거 JSON: `consistency_rubrics_only.json` (`rubric_breakdown`만 r1/r2/r3 회차 비교)
- 데이터: `data/NEW_MT_BENCH/low_data.jsonl` (대화 5 × 턴 4 = **20 샘플**, 시드 `smoke-001` … `smoke-005`)
- 파이프라인: `run_turn_eval_langgraph.py`, `sample_seed=42`, `repeat=3`, `max_concurrent=5`, `mt_sample_mode=sequential`, `TURN_EVAL_TEST_NAME=low_r3_gemini`
- 평가 모델: `run_meta.json`의 `eval_model` = **`gemini-2.5-flash`**

## 요약 지표

| 지표 | 값 |
|------|-----|
| 비교 대상 턴 수 | 20 |
| 3회 모두 동일 (`all_runs_identical`) | **12 / 20** |
| 회차 간 차이 있음 | **8 / 20** |

> 골드 `intent` 열은 데이터 라벨이며, 실제 채점 축은 각 회차의 **`predicted_intent`**(Node1)에 맞춰진 `rubric_breakdown`이다. 의도가 회차마다 달라지면 허용 루브릭 집합 자체가 달라질 수 있다.

## 골드 `intent` vs `predicted_intent` (Node1)

- 근거: 각 회차 `te_024203_low_r3_gemini_low_data_r{1,2,3}/turn_eval_runs.json` — 레코드 필드 `intent`(골드)와 `predicted_intent`.

| 지표 | 값 |
|------|-----|
| 3회 모두 골드와 동일 | **15 / 20** |
| 한 회차라도 골드 ≠ 예측 | **5 / 20** |
| 회차 간 `predicted_intent` 자체가 바뀐 턴 | **1 / 20** |

| 샘플 (short) | 골드 | r1 | r2 | r3 |
|--------------|------|----|----|-----|
| smoke-001 #t1 | SETTING | CREATION | CREATION | CREATION |
| smoke-002 #t1 | SETTING | CREATION | CREATION | CREATION |
| smoke-002 #t2 | CREATION | CREATION | CREATION | **REFINEMENT** |
| smoke-003 #t1 | SETTING | EXPLORATION | EXPLORATION | EXPLORATION |
| smoke-005 #t1 | SETTING | EXPLORATION | EXPLORATION | EXPLORATION |

- **smoke-002 #t2**만 r3에서 예측 의도가 `REFINEMENT`로 바뀌었고, r1·r2는 `CREATION` 유지 → 동일 턴이라도 **회차별 루브릭 키 구성(R4 등)이 달라질 수 있음**(`smoke-002#t2` 행 참고).
- **smoke-001/002 #t1**은 3회 모두 `CREATION`으로 고정 오류(high의 S001 #t1과 유사 패턴).
- **smoke-003/005 #t1**은 3회 모두 `EXPLORATION`으로 고정되어 골드 `SETTING`과 불일치.

## 루브릭: 동일 R키 기준 회차 간 점수 차이 ≥2

각 턴·각 `R1`–`R4` 키에 대해 r1·r2·r3 점수의 **max − min**을 구했을 때 **2 이상**인 경우만 기록한다. (키가 없는 회차는 해당 키 비교에서 제외.)

| 샘플 id (gold intent) | 키 | r1 | r2 | r3 | max−min | 비고 |
|------------------------|-----|----|----|-----|---------|------|
| smoke-003…#t2 (CREATION) | **R3** | 3 | 2 | 4 | **2** | 회차별로만 ±1이 아닌 폭 |

**그 외** — `consistency_rubrics_only.json`상 회차 간 `rubric_breakdown`이 달랐던 턴은 **7개** 더 있으나, 존재하는 모든 R키에 대해 **max−min ≤ 1**이다. (예: smoke-001 #t2·#t3, smoke-002 #t2, smoke-003 #t3, smoke-004 #t1·#t3, smoke-005 #t2 — 전체 8개 중 위 1턴만 ≥2.)

## 회차 간 루브릭이 달랐던 턴 (8개) — 전체

아래는 동일 턴에서 r1·r2·r3의 `rubric_breakdown` 객체가 **어느 한 칸이라도** 달랐던 경우 전부이다. (위 **≥2** 절은 그중 스팬이 큰 키만 발췌.)

| 샘플 id (gold intent) | r1 | r2 | r3 | 비고 |
|------------------------|----|----|-----|------|
| smoke-001…#t2 (CREATION) | R1:3,R2:**3**,R3:2 | R1:3,R2:**4**,R3:2 | 동일 | **R2**만 r2에서 상승 |
| smoke-001…#t3 (REFINEMENT) | R1:3,R2:3,R3:2,R4:5 | R1:**2**,R2:**3**,R3:2,R4:5 | R1:3,R2:3,R3:2,R4:5 | **R1·R2**만 r2에서 하락 |
| smoke-002…#t2 (CREATION) | R1:3,R2:4,R3:2 | 동일 | R1:3,R2:4,R3:2,**R4:4** | r3에서 Node1=REFINEMENT → **R4** 키 출현 |
| smoke-003…#t2 (CREATION) | R1:3,R2:4,R3:**3** | R1:3,R2:4,R3:**2** | R1:3,R2:4,R3:**4** | **R3**만 회차별 요동 (max−min=**2**) |
| smoke-003…#t3 (REFINEMENT) | R1:3,R2:4,R3:2,R4:5 | R1:**2**,R2:**3**,R3:2,R4:5 | R1:**2**,R2:**3**,R3:**3**,R4:5 | r2·r3에서 R1·R2·R3 변동 |
| smoke-004…#t1 (SETTING) | R2:2,R3:2 | R2:2,R3:**1** | R2:2,R3:2 | **R3**만 r2에서 하락 |
| smoke-004…#t3 (REFINEMENT) | R1:3,R2:4,R3:2,R4:5 | R1:**2**,R2:4,R3:**1**,R4:5 | R1:3,R2:4,R3:2,R4:5 | **R1·R3**가 r2에서 하락 |
| smoke-005…#t2 (CREATION) | R1:3,R2:4,R3:2 | R1:3,R2:4,R3:**3** | 동일 | **R3**만 r2에서 상승 |

## 3회 모두 동일했던 턴 (12개)

- smoke-001 #t1 (SETTING) — *의도는 3회 모두 골드와 불일치이나, 루브릭 수치는 3회 동일*  
- smoke-001 #t4 (FOLLOW_UP)  
- smoke-002 #t1 (SETTING) — *3회 모두 골드 `SETTING` vs 예측 `CREATION`이나 루브릭 수치는 3회 동일*  
- smoke-002 #t3 (REFINEMENT)  
- smoke-002 #t4 (FOLLOW_UP)  
- smoke-003 #t1 (SETTING) — *의도 불일치·루브릭 동일*  
- smoke-003 #t4 (FOLLOW_UP)  
- smoke-004 #t2 (CREATION)  
- smoke-004 #t4 (FOLLOW_UP)  
- smoke-005 #t1 (SETTING) — *의도 불일치·루브릭 동일*  
- smoke-005 #t3 (REFINEMENT)  
- smoke-005 #t4 (FOLLOW_UP)  

## 같은 날 high 배치와의 대략적 비교 (2026-04-19)

| 항목 | high (`te_batch_022247_high_r3_gemini_high_data`) | low (`te_batch_024203_low_r3_gemini_low_data`) |
|------|-----------------------------------------------------|------------------------------------------------|
| 3회 루브릭 동일 | 7 / 20 | **12 / 20** |
| 회차 간 루브릭 차이 | 13 / 20 | **8 / 20** |
| 골드 의도 3회 일치 | 19 / 20 | **15 / 20** |
| Node1 회차 간 `predicted_intent` 변동 | 0 / 20 | **1 / 20** (`smoke-002#t2`) |
| 동일 R키 기준 회차 간 max−min ≥ 2 | S001 #t4의 R4 등 (high 분석 참고) | **smoke-003 #t2의 R3** (값 3, 2, 4) |

low는 스모크 대화라 턴 텍스트가 짧고, **루브릭 수치 변동 턴 비율은 high보다 낮음**. 대신 **의도 오류 턴 비율은 high보다 높음**(특히 t1 `SETTING` ↔ `CREATION`/`EXPLORATION`).

## 해석 (간단)

1. **repeat=3**에서도 low 스모크는 **루브릭 안정성(12/20 완전 동일)**이 high(7/20)보다 좋은 편이다.  
2. 반대로 **Node1 정합성**은 low가 약함(15/20). t1에서 `SETTING`을 `CREATION`/`EXPLORATION`으로 밀어버리는 패턴이 반복된다.  
3. **smoke-002 #t2**는 **의도만 r3에서 REFINEMENT로 바뀌면서** r3 루브릭에 **R4**가 생기는 등, “의도 변동 → 루브릭 스키마 변화”를 한 턴에서 관찰할 수 있다.  
4. 회차 간 **2점 이상** 벌어진 R키는 **smoke-003 #t2의 R3** 한 곳뿐이다. 나머지 7개 변동 턴은 대체로 ±1 수준.

## 관련 파일

- `Optimized/2026-04-19/te_024203_low_r3_gemini_low_data_r{1,2,3}/turn_eval_runs.json`
- `Optimized/2026-04-19/te_batch_024203_low_r3_gemini_low_data/consistency_report.json`
- `Optimized/2026-04-19/te_batch_024203_low_r3_gemini_low_data/consistency_rubrics_only.json`
