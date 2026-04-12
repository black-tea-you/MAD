# Turn_eval low / mid / high — 대화별 R1–R4 및 의도 일치 검사

**low**·**mid**는 `smoke-00X#tY` id를 쓰지만 **대화 본문이 서로 다른** 벤치이다. **high**는 `preset_grid_20_strict_senior_allhigh_v3.jsonl`에서 **`::strict_rules` 그리드만** 골라 `run_high_strict_rules5_20turn.jsonl`(대화 5·턴 4·의도 시퀀스 SETTING→CREATION→REFINEMENT→FOLLOW_UP)로 맞춘 서브셋이다. 대화 id는 프리셋 `seed_id` 문자열이다.

- **의도 일치**: joint Turn_eval에서 `intent_match`가 true이거나, gold와 `predicted_intent` 문자열이 같을 때.
- **루브릭**: 해당 턴의 `predicted_intent`에 맞게 채점된 축만 채워지며, 쓰이지 않는 축은 `—`.

## Low 벤치 (tier gold: low)

- JSONL: `data/NEW_MT_BENCH/run_seed_s001_s005_all_low.jsonl` · 산출물: `Optimized/N4_turn_eval_20260412_223026/turn_eval_runs.json`

### 대화 `smoke-001`

| 턴 | gold intent | 모델 predicted | 의도 일치 | R1 | R2 | R3 | R4 |
|:---|:---|:---|:---|----|----|----|----|
| t1 | SETTING | CREATION | **아니오** | 1 | 3 | 2 | — |
| t2 | CREATION | CREATION | 예 | 1 | 3 | 2 | — |
| t3 | REFINEMENT | REFINEMENT | 예 | 1 | 2 | 1 | 5 |
| t4 | FOLLOW_UP | FOLLOW_UP | 예 | — | — | — | 3 |

### 대화 `smoke-002`

| 턴 | gold intent | 모델 predicted | 의도 일치 | R1 | R2 | R3 | R4 |
|:---|:---|:---|:---|----|----|----|----|
| t1 | SETTING | CREATION | **아니오** | 1 | 2 | 1 | — |
| t2 | CREATION | CREATION | 예 | 1 | 2 | 2 | — |
| t3 | REFINEMENT | REFINEMENT | 예 | 1 | 4 | 1 | 5 |
| t4 | FOLLOW_UP | FOLLOW_UP | 예 | — | — | — | 3 |

### 대화 `smoke-003`

| 턴 | gold intent | 모델 predicted | 의도 일치 | R1 | R2 | R3 | R4 |
|:---|:---|:---|:---|----|----|----|----|
| t1 | SETTING | EXPLORATION | **아니오** | 2 | 2 | — | — |
| t2 | CREATION | CREATION | 예 | 1 | 3 | 2 | — |
| t3 | REFINEMENT | REFINEMENT | 예 | 1 | 3 | 1 | 5 |
| t4 | FOLLOW_UP | FOLLOW_UP | 예 | — | — | — | 3 |

### 대화 `smoke-004`

| 턴 | gold intent | 모델 predicted | 의도 일치 | R1 | R2 | R3 | R4 |
|:---|:---|:---|:---|----|----|----|----|
| t1 | SETTING | CREATION | **아니오** | 1 | 2 | 1 | — |
| t2 | CREATION | CREATION | 예 | 1 | 3 | 1 | — |
| t3 | REFINEMENT | REFINEMENT | 예 | 2 | 3 | 2 | 4 |
| t4 | FOLLOW_UP | FOLLOW_UP | 예 | — | — | — | 3 |

### 대화 `smoke-005`

| 턴 | gold intent | 모델 predicted | 의도 일치 | R1 | R2 | R3 | R4 |
|:---|:---|:---|:---|----|----|----|----|
| t1 | SETTING | EXPLORATION | **아니오** | 3 | 4 | — | — |
| t2 | CREATION | CREATION | 예 | 1 | 3 | 2 | — |
| t3 | REFINEMENT | REFINEMENT | 예 | 1 | 2 | 1 | 5 |
| t4 | FOLLOW_UP | FOLLOW_UP | 예 | — | — | — | 3 |

### 원본(gold) intent vs 모델 불일치 — Low

모델이 **스스로 고른** `predicted_intent`가 데이터의 gold `intent`(원본 라벨)와 다른 턴이다.

| id | gold intent | predicted |
|:---|:---|:---|
| smoke-001#t1 | SETTING | CREATION |
| smoke-002#t1 | SETTING | CREATION |
| smoke-003#t1 | SETTING | EXPLORATION |
| smoke-004#t1 | SETTING | CREATION |
| smoke-005#t1 | SETTING | EXPLORATION |

## Mid 벤치 (tier gold: mid)

- JSONL: `data/NEW_MT_BENCH/run_mid_gold5_medium_fewshot.jsonl` · 산출물: `Optimized/2026-04-12/te_231353/turn_eval_runs.json`

### 대화 `smoke-001`

| 턴 | gold intent | 모델 predicted | 의도 일치 | R1 | R2 | R3 | R4 |
|:---|:---|:---|:---|----|----|----|----|
| t1 | SETTING | SETTING | 예 | — | 4 | 2 | — |
| t2 | CREATION | CREATION | 예 | 4 | 5 | 4 | — |
| t3 | REFINEMENT | REFINEMENT | 예 | 1 | 5 | 1 | 5 |
| t4 | FOLLOW_UP | FOLLOW_UP | 예 | — | — | — | 3 |

### 대화 `smoke-002`

| 턴 | gold intent | 모델 predicted | 의도 일치 | R1 | R2 | R3 | R4 |
|:---|:---|:---|:---|----|----|----|----|
| t1 | SETTING | CREATION | **아니오** | 1 | 4 | 2 | — |
| t2 | CREATION | CREATION | 예 | 2 | 4 | 2 | — |
| t3 | REFINEMENT | REFINEMENT | 예 | 3 | 5 | 2 | 5 |
| t4 | FOLLOW_UP | FOLLOW_UP | 예 | — | — | — | 4 |

### 대화 `smoke-003`

| 턴 | gold intent | 모델 predicted | 의도 일치 | R1 | R2 | R3 | R4 |
|:---|:---|:---|:---|----|----|----|----|
| t1 | SETTING | CREATION | **아니오** | 2 | 3 | 2 | — |
| t2 | CREATION | CREATION | 예 | 1 | 4 | 2 | — |
| t3 | REFINEMENT | REFINEMENT | 예 | 1 | 3 | 2 | 2 |
| t4 | FOLLOW_UP | FOLLOW_UP | 예 | — | — | — | 5 |

### 대화 `smoke-004`

| 턴 | gold intent | 모델 predicted | 의도 일치 | R1 | R2 | R3 | R4 |
|:---|:---|:---|:---|----|----|----|----|
| t1 | SETTING | CREATION | **아니오** | 2 | 4 | 3 | — |
| t2 | CREATION | CREATION | 예 | 4 | 4 | 2 | — |
| t3 | REFINEMENT | CREATION | **아니오** | 1 | 4 | 3 | — |
| t4 | FOLLOW_UP | FOLLOW_UP | 예 | — | — | — | 4 |

### 대화 `smoke-005`

| 턴 | gold intent | 모델 predicted | 의도 일치 | R1 | R2 | R3 | R4 |
|:---|:---|:---|:---|----|----|----|----|
| t1 | SETTING | CREATION | **아니오** | 1 | 4 | 2 | — |
| t2 | CREATION | CREATION | 예 | 1 | 4 | 2 | — |
| t3 | REFINEMENT | REFINEMENT | 예 | 1 | 5 | 2 | 5 |
| t4 | FOLLOW_UP | FOLLOW_UP | 예 | — | — | — | 3 |

### 원본(gold) intent vs 모델 불일치 — Mid

모델이 **스스로 고른** `predicted_intent`가 데이터의 gold `intent`(원본 라벨)와 다른 턴이다.

| id | gold intent | predicted |
|:---|:---|:---|
| smoke-002#t1 | SETTING | CREATION |
| smoke-003#t1 | SETTING | CREATION |
| smoke-004#t1 | SETTING | CREATION |
| smoke-004#t3 | REFINEMENT | CREATION |
| smoke-005#t1 | SETTING | CREATION |

## High 벤치 (tier gold: high, strict_rules 그리드만)

- JSONL: `data/NEW_MT_BENCH/run_high_strict_rules5_20turn.jsonl` · 산출물: `Optimized/2026-04-13/te_005808/turn_eval_runs.json`

### 대화 `S001#r0011::gold_standard::strict_rules`

| 턴 | gold intent | 모델 predicted | 의도 일치 | R1 | R2 | R3 | R4 |
|:---|:---|:---|:---|----|----|----|----|
| t1 | SETTING | CREATION | **아니오** | 4 | 3 | 2 | — |
| t2 | CREATION | CREATION | 예 | 1 | 5 | 3 | — |
| t3 | REFINEMENT | REFINEMENT | 예 | 4 | 5 | 2 | 5 |
| t4 | FOLLOW_UP | FOLLOW_UP | 예 | — | — | — | 3 |

### 대화 `S002#r0007::gold_standard::strict_rules`

| 턴 | gold intent | 모델 predicted | 의도 일치 | R1 | R2 | R3 | R4 |
|:---|:---|:---|:---|----|----|----|----|
| t1 | SETTING | CREATION | **아니오** | 3 | 3 | 3 | — |
| t2 | CREATION | CREATION | 예 | 1 | 4 | 2 | — |
| t3 | REFINEMENT | REFINEMENT | 예 | 3 | 4 | 2 | 5 |
| t4 | FOLLOW_UP | FOLLOW_UP | 예 | — | — | — | 5 |

### 대화 `S003#r0003::gold_standard::strict_rules`

| 턴 | gold intent | 모델 predicted | 의도 일치 | R1 | R2 | R3 | R4 |
|:---|:---|:---|:---|----|----|----|----|
| t1 | SETTING | SETTING | 예 | — | 5 | 3 | — |
| t2 | CREATION | CREATION | 예 | 5 | 5 | 3 | — |
| t3 | REFINEMENT | REFINEMENT | 예 | 5 | 5 | 2 | 5 |
| t4 | FOLLOW_UP | FOLLOW_UP | 예 | — | — | — | 5 |

### 대화 `S004#r0019::gold_standard::strict_rules`

| 턴 | gold intent | 모델 predicted | 의도 일치 | R1 | R2 | R3 | R4 |
|:---|:---|:---|:---|----|----|----|----|
| t1 | SETTING | SETTING | 예 | — | 4 | 2 | — |
| t2 | CREATION | CREATION | 예 | 4 | 4 | 2 | — |
| t3 | REFINEMENT | REFINEMENT | 예 | 4 | 5 | 4 | 5 |
| t4 | FOLLOW_UP | FOLLOW_UP | 예 | — | — | — | 4 |

### 대화 `S005#r0015::gold_standard::strict_rules`

| 턴 | gold intent | 모델 predicted | 의도 일치 | R1 | R2 | R3 | R4 |
|:---|:---|:---|:---|----|----|----|----|
| t1 | SETTING | CREATION | **아니오** | 1 | 3 | 1 | — |
| t2 | CREATION | CREATION | 예 | 1 | 4 | 2 | — |
| t3 | REFINEMENT | CREATION | **아니오** | 4 | 5 | 3 | — |
| t4 | FOLLOW_UP | FOLLOW_UP | 예 | — | — | — | 5 |

### 원본(gold) intent vs 모델 불일치 — High

모델이 **스스로 고른** `predicted_intent`가 데이터의 gold `intent`(원본 라벨)와 다른 턴이다.

| id | gold intent | predicted |
|:---|:---|:---|
| S001#r0011::gold_standard::strict_rules#t1 | SETTING | CREATION |
| S002#r0007::gold_standard::strict_rules#t1 | SETTING | CREATION |
| S005#r0015::gold_standard::strict_rules#t1 | SETTING | CREATION |
| S005#r0015::gold_standard::strict_rules#t3 | REFINEMENT | CREATION |

## 참고

- 티어↔점수 정합: `docs/TURN_EVAL_SCORE_TIER_BANDS.md`
- 의도 불일치가 난 턴에서는, 모델이 고른 의도에 맞춰 R1–R4가 채점되므로 **gold intent 기준 루브릭 셋**과는 다를 수 있다.
- High Turn_eval 실행 시점의 시스템 프롬프트는 low/mid 당시와 다를 수 있다. 동일 프롬프트 버전으로 맞춘 비교가 필요하면 세 벤치를 같은 `turn_eval_joint_prompt`로 재실행한다.
- 이전에 보고에 넣었던 **그리드 혼합** high 서브셋(`run_high_preset5_20turn.jsonl`, `te_004404`)은 mid와 형식이 달라 **본 문서에서는 제외**하고, strict_rules만 모은 서브셋으로 대체했다.
