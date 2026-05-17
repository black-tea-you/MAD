# high / mid / low — repeat=3 루브릭 평균 점수 비교 (2026-04-19 배치)

## 목적

세 티어(`high_data`, `mid_data`, `low_data`)에 대해 **동일하게 repeat=3** 돌린 LangGraph Turn_eval 산출물에서, **턴 단위 루브릭 점수를 r1·r2·r3 평균**낸 뒤 **티어 간 차이**를 본다.  
**골드 의도 ≠ 예측 의도**가 **어느 한 티어에서라도** 한 번이라도 나오면, 그 슬롯은 **메인 비교에서 제외**하고 **별도 절**에서만 점수를 적는다.

---

## 전제·정렬

| 항목 | 내용 |
|------|------|
| 데이터 | `data/NEW_MT_BENCH/high_data.jsonl`, `mid_data.jsonl`, `low_data.jsonl` — 각 **5줄(대화)** × **턴 4** = 20슬롯 |
| 정렬 키 | JSONL **줄 순서 대화 인덱스** `di ∈ {0,…,4}` × `intent_gold` **턴 번호** `tn ∈ {1,…,4}` |
| 골드 의도 | 동일 `(di, tn)`에 대해 세 파일의 `intent_gold[].intent`를 비교했을 때 **전부 일치**함(불일치 0건). |
| repeat | 각 티어 `te_*_r1` … `r3`의 `turn_eval_runs.json` |
| 행 매칭 | `source`의 `mt_jsonl:<seed_id>`와 `id`의 `#tN`으로 `(di, tn)` 복원 |

## 점수 정의 (스칼라)

- 각 repeat·각 행의 `rubric_breakdown`(또는 `parsed.rubric_breakdown`)에 대해, **존재하는 숫자 값들의 산술평균**을 스칼라로 둔다 (R키 개수는 의도 템플릿에 따라 다름).
- **슬롯·티어별 점수** = 해당 티어에서 그 슬롯의 **r1, r2, r3 스칼라의 평균**.

> Node2는 **예측 의도**에 맞춘 루브릭만 채우므로, 의도가 틀린 턴의 점수는 “골드 축”이 아니라 **모델이 고른 의도 축**에서의 점수다.

---

## 1) 메인 비교 — **세 티어 모두** 3회 전부 `predicted_intent == gold`

**포함 슬롯 수:** 14 / 20  

**전체 평균 (14슬롯의 슬롯평균을 다시 평균):**

| 티어 | 평균 |
|------|-----:|
| high | **4.262** |
| mid | **4.048** |
| low | **3.125** |

**티어 간 차 (high − mid, high − low, mid − low):**

| 비교 | 차이 |
|------|-----:|
| high − mid | **+0.214** |
| high − low | **+1.137** |
| mid − low | **+0.923** |

→ **의도가 전부 맞은 구간만** 보면, high ≥ mid ≥ low 순이고, **low와의 격차가 가장 크다**.

### 슬롯별 표 (strict 14개)

| di | tn | gold | mean_high | mean_mid | mean_low |
|---:|---:|------|----------:|---------:|---------:|
| 0 | 2 | CREATION | 4.222 | 3.889 | 2.889 |
| 0 | 3 | REFINEMENT | 4.167 | 3.667 | 3.167 |
| 0 | 4 | FOLLOW_UP | 5.000 | 5.000 | 3.000 |
| 1 | 3 | REFINEMENT | 4.333 | 4.083 | 3.500 |
| 1 | 4 | FOLLOW_UP | 5.000 | 5.000 | 3.000 |
| 2 | 2 | CREATION | 3.778 | 3.222 | 3.333 |
| 2 | 3 | REFINEMENT | 4.250 | 4.250 | 3.250 |
| 2 | 4 | FOLLOW_UP | 3.667 | 5.000 | 3.000 |
| 3 | 2 | CREATION | 3.556 | 3.111 | 2.667 |
| 3 | 3 | REFINEMENT | 4.417 | 4.250 | 3.333 |
| 3 | 4 | FOLLOW_UP | 5.000 | 4.333 | 3.000 |
| 4 | 2 | CREATION | 3.111 | 3.111 | 3.111 |
| 4 | 3 | REFINEMENT | 4.167 | 4.083 | 3.500 |
| 4 | 4 | FOLLOW_UP | 5.000 | 3.667 | 3.000 |

---

## 2) 별도 — **어느 티어에서든** repeat 중 `predicted_intent ≠ gold` 가 있던 슬롯

**슬롯 수:** 6 / 20  

골드는 티어 간 동일하지만, **예측이 골드와 어긋난 턴**만 모았다. 아래 **mean_*** 는 그래도 **r1–r3 루브릭 스칼라 평균**(예측 의도 축 기준).

| di | tn | gold | high preds (r1→r3) | mid preds | low preds | mean_h | mean_m | mean_l |
|---:|---:|------|---------------------|-----------|-----------|-------:|-------:|-------:|
| 0 | 1 | SETTING | SETTING×3 | SETTING×3 | CREATION×3 | 3.500 | 3.833 | 2.667 |
| 1 | 1 | SETTING | SETTING×3 | CREATION×3 | CREATION×3 | 3.667 | 2.667 | 2.667 |
| 1 | 2 | CREATION | CREATION×3 | CREATION×3 | CREATION, CREATION, **REFINEMENT** | 3.444 | 3.444 | 3.083 |
| 2 | 1 | SETTING | CREATION×3 | CREATION×3 | EXPLORATION×3 | 2.778 | 3.000 | 3.000 |
| 3 | 1 | SETTING | SETTING×3 | CREATION×3 | SETTING×3 | 3.500 | 3.333 | 1.833 |
| 4 | 1 | SETTING | SETTING×3 | CREATION×3 | EXPLORATION×3 | 3.167 | 2.889 | 3.000 |

**이 6슬롯만의 티어 전체 평균 (슬롯 평균의 평균):** high ≈ **3.343**, mid ≈ **3.194**, low ≈ **2.708**.

---

## 3) 참고 — 전체 20슬롯 (strict + mismatch 합친 평균)

| 티어 | 평균 |
|------|-----:|
| high | 3.986 |
| mid | 3.792 |
| low | 3.000 |

---

## 산출물 경로·재현

- 배치: `Optimized/2026-04-19/te_batch_022247_high_r3_gemini_high_data` 등 (INDEX 참고).
- 동일 로직 재실행: `uv run python scripts/tier_rubric_mean_compare_high_mid_low.py` (콘솔에 strict/mismatch 개수·grand mean 요약).

---

## 해석 메모

- **골드 의도가 티어마다 다르다**는 경우는 이번 세 JSONL 조합에서는 **없었다**. 요청하신 “따로 빼기”는 **예측 ≠ 골드** 슬롯 분리로 처리했다.
- strict 구간에서 **high > mid > low**는, 동일 골드·동일 의도 일치 조건에서 **루브릭 숫자만** 본 것이므로, 티어(대화 난이도·길이)와 모델 채점 경향을 함께 해석하면 된다.
