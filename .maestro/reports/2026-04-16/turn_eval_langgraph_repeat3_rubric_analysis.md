# LangGraph repeat=3 — high_data 루브릭 변동 분석 (2026-04-16)

## 출처

- 배치: `Optimized/2026-04-16/te_batch_025649_high_data/`
- 근거 JSON: `consistency_rubrics_only.json` (`rubric_breakdown`만 r1/r2/r3 회차 비교)
- 데이터: `data/NEW_MT_BENCH/high_data.jsonl` (대화 5 × 턴 4 = **20 샘플**)
- 파이프라인: `run_turn_eval_langgraph.py`, `sample_seed=42`, `repeat=3`, `max_concurrent=5`

## 요약 지표

| 지표 | 값 |
|------|-----|
| 비교 대상 턴 수 | 20 |
| 3회 모두 동일 (`all_runs_identical`) | **9 / 20** |
| 회차 간 차이 있음 | **11 / 20** |

> 골드 `intent` 열은 데이터 라벨이며, 실제 채점 축은 각 회차의 **`predicted_intent`**(Node1)에 맞춰진 `rubric_breakdown`이다. 의도가 회차마다 달라지면 허용 루브릭 집합 자체가 달라질 수 있다.

## 골드 `intent` vs `predicted_intent` (Node1)

- 근거: 각 회차 `te_025649_high_data_r{1,2,3}/turn_eval_runs.json` — 레코드 필드 `intent`(골드)와 `predicted_intent`.

| 지표 | 값 |
|------|-----|
| 3회 모두 골드와 동일 | **18 / 20** |
| 한 회차라도 골드 ≠ 예측 | **2 / 20** |

| 샘플 (short) | 골드 | r1 | r2 | r3 |
|--------------|------|----|----|-----|
| S004 #t3 | REFINEMENT | CREATION | CREATION | REFINEMENT |
| S005 #t3 | REFINEMENT | REFINEMENT | CREATION | CREATION |

전체 id: `S004#r0019::gold_standard::strict_rules#t3`, `S005#r0015::gold_standard::strict_rules#t3`.  
위 두 턴은 **회차 간 `predicted_intent` 자체도 불안정**(CREATION ↔ REFINEMENT)하며, 아래 **S004/S005 #t3** 루브릭 변동과 같은 구간이다.

## 회차 간 루브릭이 달랐던 턴 (11개)

| 샘플 id (gold intent) | r1 | r2 | r3 | 비고 |
|------------------------|----|----|-----|------|
| S001…#t2 (CREATION) | R1:**3**,R2:4,R3:4 | R1:**4**,R2:4,R3:4 | R1:**1**,R2:4,R3:4 | **R1**가 3→4→1 로 큰 폭 |
| S001…#t4 (FOLLOW_UP) | R4:**5** | R4:**3** | R4:**3** | r1만 높음 |
| S002…#t1 (SETTING) | R2:4,R3:**2** | R2:4,R3:**3** | R2:4,R3:**2** | **R3**만 r2에서 1점 상승 |
| S002…#t2 (CREATION) | R1:**4**,R2:4,R3:3 | 동일 | R1:**3**,… | r3만 R1 변동 |
| S002…#t3 (REFINEMENT) | R1:**4**,… | R1:**3**,… | 동일 | r1·r2만 R1 차이 |
| S003…#t1 (SETTING) | R2:**4**,R3:2 | 동일 | R2:**3**,R3:2 | r3만 R2 한 단계 |
| S003…#t2 (CREATION) | R2:**5** (R1 5) | R2:**4** | R2:**5** | **R2**만 r2에서 하락 |
| S003…#t3 (REFINEMENT) | R2:**5**,R3:**2** | R2:**4**,R3:**2** | R2:**5**,R3:**3** | R2·R3가 회차별로 요동 |
| S004…#t2 (CREATION) | R1:3,R2:4,R3:**4** | R3:**3** | R1:**4**,R2:**3**,R3:4 | 여러 칸 동시 변동 |
| S004…#t3 (REFINEMENT) | R1:5,R2:5,R3:5 (R4 키 없음*) | R1:**1**,R2:4,R3:4 (R4 없음*) | R1:3,R2:4,R3:5,R4:5 | r1은 전부 고점, r2는 **R1=1** 등 극단; 키 구성도 회차별 상이 가능 |

\* 파싱 통과한 객체 기준. REFINEMENT는 보통 R1–R4이나, 회차에 따라 모델이 R4를 생략한 채 통과한 경우가 있음.

| S005…#t3 (REFINEMENT) | R1:5,R2:4,R3:4,R4:5 | R1:**3**,R2:4,R3:4 (R4 없음) | R1:**4**,R2:4,R3:4 (R4 없음) | R1·키 개수가 회차마다 다름; 변동 큼 |

## 3회 모두 동일했던 턴 (9개)

- S001 #t1, #t3  
- S002 #t4  
- S003 #t4  
- S004 #t1, #t4  
- S005 #t1, #t2, #t4  

## 해석 (간단)

1. **temperature=0**에도 API·프롬프트 분리(의도→루브릭→증분 요약) 구조에서 **요약/의도 노이즈가 루브릭으로 전파**될 수 있음.  
2. **CREATION·REFINEMENT** 턴에서 **R1**(또는 전체 패턴) 변동이 두드러짐.  
3. **FOLLOW_UP**(R4만)은 샘플 적지만 **S001 #t4**에서 5 vs 3 차이.  
4. **S004 #t3**·**S005 #t3**는 위 표와 같이 **의도(Node1) 예측이 골드·회차마다 어긋난 구간**이며, 회차별 점수대·키 구성까지 들쭉날쭉함 → raw(`turn_eval_runs_raw`)를 따로 보는 것이 좋음.

## 관련 파일

- `Optimized/2026-04-16/te_025649_high_data_r{1,2,3}/turn_eval_runs.json`
- `te_batch_025649_high_data/consistency_report.json` (raw 해시 등)
