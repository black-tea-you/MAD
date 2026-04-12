# Turn_eval 루브릭 점수 변동성 실험 기록

같은 시드·같은 20개 샘플에 대해 **동일 프롬프트로 N회 반복 호출**했을 때 `rubric_breakdown`이 얼마나 달라지는지 추적한다.  
이후 Few-shot 추가 전후를 비교하는 용도로 사용한다.

---

## 1. 실행 방법

프로젝트 루트에서:

```powershell
$env:TURN_EVAL_SAMPLE_SEED='42'
$env:TURN_EVAL_SAMPLE_SIZE='20'
$env:TURN_EVAL_REPEAT='3'
$env:TURN_EVAL_SKIP_MAD_CAMEL='1'
uv run python run_turn_eval_mad_optimizer.py
```

| 환경변수 | 설명 |
|----------|------|
| `TURN_EVAL_SAMPLE_SEED` | `all_intents_numbered.json`에서 샘플 추출 시 고정 시드 (기본 42) |
| `TURN_EVAL_SAMPLE_SIZE` | 샘플 개수 (기본 20) |
| `TURN_EVAL_REPEAT` | 같은 샘플로 파이프라인 반복 횟수 |
| `TURN_EVAL_SKIP_MAD_CAMEL` | `1`이면 **Turn_eval 채점만** 수행 (MAD·CAMEL 미실행) |
| `GEMINI_MODEL` | 평가 모델 (실험 시 `gemini-2.5-flash`) |
| `TURN_EVAL_PREVIOUS_SUMMARY` | 선택. 비우면 프롬프트의 `##previous_turns_summary##`는 `(제공 없음)`으로 치환 |

**프롬프트 원본:** `code/utils/turn_eval_prompt.txt` → `code/utils/sync_turn_eval_to_config.py`로 `config4all.json`의 `turn_eval_prompt`에 반영.

**산출물 (반복 시):** (`batch` = `YYYYMMDD_HHMMSS`, 날짜는 `YYYY-MM-DD` 폴더)

- `Optimized/YYYY-MM-DD/te_HHMMSS` — 단일 실행  
- `Optimized/YYYY-MM-DD/te_HHMMSS_r1` … `_rN` — `TURN_EVAL_REPEAT>1` 회차별 전체 결과  
- `Optimized/YYYY-MM-DD/te_batch_HHMMSS/consistency_report.json` — 루브릭·raw 해시 등 전체 비교  
- `Optimized/YYYY-MM-DD/te_batch_HHMMSS/consistency_rubrics_only.json` — **`rubric_breakdown`만** 모아 변동성 확인용  

*(구버전: `Optimized/N4_turn_eval_<batch>`·`N4_turn_eval_batch_<batch>` — 예전 실행 폴더는 그대로 두면 됨.)*

---

## 2. 실험 배치 요약

| 배치 ID | 일시(타임스탬프) | 프롬프트 조건 | 평가 모델 | 반복 | 20개 중 3회 전부 동일 | 3회 중 어느 한 번이라도 다름 |
|---------|------------------|---------------|-----------|------|----------------------|------------------------------|
| A | `20260411_201940` | 한국어 상세 루브릭(V3 스타일), **Few-shot 없음** (공통 1~5 척도 문단 **없음**) | gemini-2.5-flash | 3 | 13 | **7** |
| B | `20260411_204950` | 배치 A와 유사 + **Few-shot 예시 A/B/C** (CREATION / DEBUGGING / FOLLOW_UP) | gemini-2.5-flash | 3 | 15 | **5** |
| C | `20260411_212547` | **Few-shot 없음** + **공통 점수 척도**(5=Excellent … 1=Very Poor, 한글 병기) + R1~R4 앵커 유지 | gemini-2.5-flash | 3 | 10 | **10** |

공통: `temperature=0`(TurnEvalRunner), Context Summary는 `(제공 없음)` unless env set.

> 배치 A 당시에는 `consistency_rubrics_only.json`이 아직 없어 `consistency_report.json`의 `per_sample_id`로 판독했다. 배치 B부터 동일 배치 폴더에 `consistency_rubrics_only.json`이 생성된다.

---

## 3. 배치 A — Few-shot 없음 (`N4_turn_eval_batch_20260411_201940`)

**전역:** `all_rubric_equal=false`, `all_raw_equal=false` (일부 샘플은 원문 응답 해시도 다름).

### 3.1 변동이 난 샘플 (7개)

아래는 **회차 순서 r1 → r2 → r3** 기준 `rubric_breakdown`이다.

| id | intent | r1 / r2 / r4 (또는 해당 키만) | 어떻게 달랐는지 |
|----|--------|-------------------------------|-----------------|
| 27 | DEBUGGING | (1,1,2), (1,1,**4**), (1,1,2) | **R4만** 2차에서 4, 1·3차는 2 |
| 36 | DEBUGGING | (3,1,2), (3,1,2), (3,1,**1**) | **R4만** 3차에서 1, 1·2차는 2 |
| 57 | EXPLORATION | (4,2), (4,2), (**3**,2) | **R1만** 3차에서 3, 1·2차는 4 |
| 58 | EXPLORATION | (1,5), (**2**,5), (1,5) | **R1만** 2차에서 2, 1·3차는 1 |
| 60 | EXPLORATION | (2,4), (2,4), (2,**3**) | **R2만** 3차에서 3, 1·2차는 4 |
| 63 | FOLLOW_UP | {R4:2}, {R4:**1**}, {R4:2} | **R4만** 2차에서 1, 1·3차는 2 |
| 115 | REFINEMENT | (5,2,1,1)×2, (**4**,**3**,1,**2**) | **3차만** R1 4↓, R2 3↑, R4 2↑ (1·2차와 전부 다름) |

### 3.2 관찰 (배치 A)

- 경계가 애매한 **EXPLORATION R1(질문 구체성)·R2**, **DEBUGGING R4(맥락 없을 때)**, **FOLLOW_UP R4**, **복합 REFINEMENT**에서 흔들림이 큼.  
- 동일 입력·온도 0에도 API/모델 측 비결정성으로 점수가 바뀔 수 있음.
- **R4만** 달랐던 케이스(27, 36, 63)는 실험 당시 Context Summary가 `(제공 없음)`이라 R4 자체가 불확실한 축이다. **프롬프트/루브릭을 크게 손보지 않고 유지해도 무방한 수준의 노이즈**로 볼 수 있다(다만 `turn_score` 등으로 R4를 직접 쓰면 영향은 남음).

---

## 4. 배치 B — Few-shot 포함 (`N4_turn_eval_batch_20260411_204950`)

**전역:** `consistency_rubrics_only.json` 기준  
`rubric_identical_across_all_runs=15`, `rubric_varied_across_runs=5`, `all_samples_identical=false`.

### 4.1 변동이 난 샘플 (5개)

| id | intent | r1, r2, r4 (또는 해당 키) — r1 → r2 → r3 | 어떻게 달랐는지 |
|----|--------|------------------------------------------|-----------------|
| 24 | DEBUGGING | (1,4,2), (1,3,1), (1,3,1) | **1차만** R2=4·R4=2; 2·3차는 R2=3·R4=1 |
| 56 | EXPLORATION | (5,3), (**4**,3), (5,3) | **R1만** 2차에서 4, 1·3차는 5 |
| 58 | EXPLORATION | (5,4), (5,**3**), (5,4) | **R2만** 2차에서 3, 1·3차는 4 |
| 109 | REFINEMENT | (1,**3**,1,2), (1,2,1,2)×2 | **R2만** 1차에서 3, 2·3차는 2 |
| 130 | SETTING | (R2:4,R3:3)×2, (R2:4,R3:**2**) | **R3만** 3차에서 2, 1·2차는 3 |

### 4.2 배치 A 대비

- 변동 샘플 수 **7 → 5**로 감소 (Few-shot이 일부 안정화에 기여했을 가능성).  
- 여전히 **DEBUGGING / EXPLORATION / REFINEMENT / SETTING**에서 국소적 변동 존재.  
- 결론만 말하면 Few-shot만으로 **완전 결정적 채점**까지는 아님.

---

## 5. 배치 C — 공통 척도 + Few-shot 없음 (`N4_turn_eval_batch_20260411_212547`)

실행 직전 `code/utils/sync_turn_eval_to_config.py`로 `turn_eval_prompt.txt`를 `config4all.json`에 반영한 뒤, 배치 A와 동일하게 `TURN_EVAL_SKIP_MAD_CAMEL=1`, `TURN_EVAL_REPEAT=3`, `TURN_EVAL_SAMPLE_SEED=42`로 수행.

**전역:** `consistency_rubrics_only.json` 기준  
`rubric_identical_across_all_runs=10`, `rubric_varied_across_runs=10`, `all_samples_identical=false`.

### 5.1 변동이 난 샘플 (10개)

| id | intent | r1 → r2 → r3 (`rubric_breakdown`) | 어떻게 달랐는지 |
|----|--------|-------------------------------------|-----------------|
| 7 | CREATION | (2,3,1), (2,3,1), (**1**,3,**2**) | **3차만** R1↓, R3↑ (1·2차와 다름) |
| 9 | CREATION | (3,**3**,**1**), (3,**4**,**2**)×2 | **1차만** R2·R3 낮음; 2·3차 동일 |
| 23 | DEBUGGING | (3,4,2)×2, (3,**2**,2) | **R2만** 3차에서 2 |
| 27 | DEBUGGING | (1,2,2), (**3**,**1**,2), (1,2,2) | **2차만** R1↑, R2↓ |
| 29 | DEBUGGING | (2,3,2), (1,2,1)×2 | **1차만** R1·R2·R4 높음 |
| 36 | DEBUGGING | (2,4,2), (2,4,**3**), (2,4,2) | **R4만** 2차에서 3 |
| 57 | EXPLORATION | (4,4), (4,**3**)×2 | **R2만** 2·3차에서 3 |
| 60 | EXPLORATION | (5,4), (**4**,4), (5,4) | **R1만** 2차에서 4 |
| 71 | FOLLOW_UP | {R4:4}, {R4:**5**}, {R4:4} | **R4만** 2차에서 5 |
| 130 | SETTING | (R2:4,R3:3)×2, (R2:4,R3:**4**) | **R3만** 3차에서 4 |

### 5.2 배치 A·B 대비

- 동일 시드·온도 0·Few-shot 없음 조건에서, 배치 A(변동 7)보다 **변동 샘플 수가 10으로 증가**했다. 공통 척도 문단만 추가한 변경이 **이번 한 번의 실행 기준**으로는 변동을 줄이지 않았고, 오히려 DEBUGGING·CREATION 등에서 **R1/R2가 함께 흔들리는** 케이스(27, 29)가 관찰됨.  
- 재현성 비교를 위해서는 **동일 프롬프트로 여러 배치를 반복**해 분포를 보는 편이 안전하다.

---

## 6. 이후 문서 갱신 방법

1. 위 **실행 방법**으로 새 배치를 돌린다.  
2. `Optimized/<실행날짜>/te_batch_<HHMMSS>/consistency_rubrics_only.json`을 연다.  
3. `summary`와 `all_runs_identical: false`인 `by_sample_id` 항목만 이 문서에 **새 절**로 추가하거나 표를 갱신한다.  
4. 프롬프트/모델/시드가 바뀌면 표 상단 **실험 배치 요약**에 행을 추가한다.

---

## 7. 관련 코드·파일

- 러너: `run_turn_eval_mad_optimizer.py` (`build_consistency_report`, `write_rubric_only_report`)  
- 프롬프트: `code/utils/turn_eval_prompt.txt`  
- 구조 검증: `code/utils/turn_eval_validator.py` (`INTENT_TO_RUBRICS`)
