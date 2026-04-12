# High `strict_rules` Turn_eval 3회 반복 — 루브릭·의도 안정성 (2026-04-13)

## 목적

동일 입력(대화 5 × 턴 4 = **20 Turn_eval 행**)에 대해 **같은 설정으로 3회** 연속 실행했을 때,

- `rubric_breakdown`이 회차마다 **완전히 동일**한지  
- `predicted_intent`가 **완전히 동일**한지  

를 확인한다. (총 모델 호출 60회, Turn_eval만.)

## 조건

| 항목 | 값 |
|------|-----|
| 데이터 | `data/NEW_MT_BENCH/run_high_strict_rules5_20turn.jsonl` |
| 반복 | `TURN_EVAL_REPEAT=3` |
| 샘플 시드 | `TURN_EVAL_SAMPLE_SEED=42` (대화 5개·순서 동일) |
| 프롬프트 | `TURN_EVAL_PROMPT_VARIANT=joint` (`config4all.json`의 joint 시스템 프롬프트) |
| MAD/CAMEL | `TURN_EVAL_SKIP_MAD_CAMEL=1` |
| 평가 모델 | `gemini-2.5-flash` (스크립트 기본) |
| Turn_eval 온도 | 코드상 `temperature=0` (`run_turn_eval_mad_optimizer.py`의 `TurnEvalRunner`) |

## 산출물 (batch_id `20260413_010913`)

| 경로 | 설명 |
|------|------|
| `Optimized/2026-04-13/te_010913_r1` | 1회차 폴더 |
| `Optimized/2026-04-13/te_010913_r2` | 2회차 폴더 |
| `Optimized/2026-04-13/te_010913_r3` | 3회차 폴더 |
| `Optimized/2026-04-13/te_batch_010913/consistency_report.json` | 루브릭·raw 해시 등 전체 비교 |
| `Optimized/2026-04-13/te_batch_010913/consistency_rubrics_only.json` | `rubric_breakdown`만 턴별 요약 |
| `Optimized/2026-04-13/te_batch_010913/batch_meta.json` | 배치 메타 |

## 요약 결과

| 지표 | 결과 |
|------|------|
| `all_rubric_equal` (20턴 전부 3회 동일) | **아니오** |
| `rubric_identical_across_all_runs` | **14 / 20** |
| `rubric_varied_across_runs` | **6 / 20** |
| `all_raw_equal` | **아니오** |
| `predicted_intent` 3회 전부 동일 | **아니오** (19/20 동일) |

### `predicted_intent` 불일치 (1턴만)

| id | r1 | r2 | r3 |
|----|----|----|-----|
| `S002#r0007::gold_standard::strict_rules#t1` | CREATION | **SETTING** | CREATION |

골드 intent는 `SETTING`이다. 2회차만 모델이 `SETTING`으로 맞췄고, 1·3회차는 `CREATION`이었다.

### `rubric_breakdown`이 3회 중 어느 한 번이라도 달랐던 턴 (6개)

표의 **gold intent**는 데이터 라벨이며, 실제 채점 축은 각 회차의 **`predicted_intent`**에 맞게 결정된다.

| id | gold intent | 비고 (개략) |
|----|-------------|-------------|
| `S001#r0011::...#t1` | SETTING | R3: 2,2,**1** |
| `S001#r0011::...#t2` | CREATION | R3: **3**,2,2 |
| `S002#r0007::...#t1` | SETTING | r2에서 **R2·R3만**(SETTING 축) vs r1·r3는 R1·R2·R3(CREATION 축); 의도 표와 연동 |
| `S002#r0007::...#t3` | REFINEMENT | R1: **3**,1,1 |
| `S003#r0003::...#t1` | SETTING | R2: 4,**5**,5 |
| `S005#r0015::...#t3` | REFINEMENT | R3: 3,**2**,3 |

상세 점수 배열은 `consistency_rubrics_only.json`의 `by_sample_id`를 보면 된다.

## 해석

- **temperature=0**이어도, 사용 API·모델 쪽 요인으로 **완전 결정론 재현은 보장되지 않았다.**
- 특히 **SETTING vs CREATION** 경계 턴에서는 의도가 바뀌면 허용 루브릭 집합 자체가 달라져, 같은 사용자 문장이라도 **점수표 형태가 회차마다 달라질 수 있다.**
- 반복 안정성을 지표로 쓸 경우, 본 실험처럼 `TURN_EVAL_REPEAT` + `te_batch_*` 산출물을 고정 절차로 두는 것이 좋다.

## 관련 문서·데이터

- 티어 감사 표(단일 실행 high 포함): `.maestro/reports/2026-04-12/turn_eval_low_mid_high_tier_audit.md`
- 파이프라인: `run_turn_eval_mad_optimizer.py` (docstring의 `TURN_EVAL_REPEAT` 설명)
