# LangGraph Turn_eval — State 및 노드별 입출력

[`TURN_EVAL_LANGGRAPH.md`](TURN_EVAL_LANGGRAPH.md)에서 다루는 파이프라인의 **상태 스키마**, **노드가 읽고 쓰는 필드**, **산출물(JSON)에 무엇이 들어가는지**를 정리합니다.

---

## 1. 요약본은 평가 결과(JSON)에 같이 들어가나?

**현재 구현에서는 아니오.**

| 항목 | `turn_eval_runs.json` / `turn_eval_runs_raw/*.txt` |
|------|---------------------------------------------------|
| **Node2 루브릭** | 각 턴 행의 `_raw_response`(저장 시 제외되고 raw 파일로 분리)에 **루브릭 LLM 원문**만 포함됩니다. |
| **Node1 의도** | `parsed` 안의 `predicted_intent`, `intent_cot` 등으로 합쳐져 있거나, 구조 검증 결과에 반영됩니다. |
| **Node3 증분 요약** | **별도 필드로 저장되지 않습니다.** 요약 문자열은 **그래프 state의 `previous_summary`에만** 유지되며, 다음 턴 Node1·Node2 입력으로만 사용됩니다. |

즉, 디스크에 남는 것은 **“이 턴을 평가할 때 썼던 맥락 요약”의 스냅샷**이 아니라, **의도/루브릭에 대한 모델 출력과 검증 결과**입니다. 요약 품질을 기록에 남기려면 코드에서 `completed_turns` 행에 예: `context_summary_before_eval`, `incremental_summary_after_turn` 같은 필드를 추가하는 식의 확장이 필요합니다.

---

## 2. State 전체 스키마 (`TurnEvalState`)

정의 파일: [`code/graph/state.py`](../code/graph/state.py)

| 분류 | 필드 | 설명 |
|------|------|------|
| 입력(초기) | `conversation_id`, `conversations`, `intent_gold_list`, `tier_gold_map`, `rubric_gold_map` | MT JSONL 한 줄에서 온 고정 컨텍스트 |
| 루프 | `current_turn_idx`, `turns_total` | 몇 번째 평가 턴인지(0 기반) |
| 스크래치 | `current_turn_number`, `current_human_index`, `current_text`, `current_gold_intent`, `current_tier_gold`, `current_rubric_gold` | `prepare_turn`이 채움 |
| Node1 | `predicted_intent`, `intent_cot` | |
| Node2 | `eval_result` | `ok`, `parsed`, `validation_error`, `_raw_response` 등 |
| 맥락 | `previous_summary` | 증분 요약 문자열(다음 턴 질문에 넣는 Context Summary) |
| 누적 | `completed_turns` | **Reducer:** 노드가 반환한 리스트를 **기존 뒤에 이어 붙임** |
| 설정 | `eval_model`, `sleep_time`, `repeat_index`, `batch_id`, `run_tag` | |

**Reducer:** `completed_turns`만 `Annotated[..., _append_list]` — 나머지 키는 **마지막 업데이트가 덮어씀**(일반 merge).

---

## 3. 노드별 — State에서 무엇을 읽고 무엇을 쓰나

### `prepare_turn`

| 읽기 | 쓰기 |
|------|------|
| `current_turn_idx`, `intent_gold_list`, `conversations`, `conversation_id`, `tier_gold_map`, `rubric_gold_map` | `current_turn_number`, `current_human_index`, `current_text`, `current_gold_intent`, `current_tier_gold`, `current_rubric_gold` |

LLM 호출 없음.

---

### `classify_intent` (Node1)

| 읽기 | 쓰기 |
|------|------|
| `current_text`, `previous_summary`, `current_gold_intent`(검증·로그용), `eval_model`, `sleep_time` | `predicted_intent`, `intent_cot` |

의도 전용 프롬프트에 **`##previous_turns_summary##`**, **`##text##`** 주입.  
골드 라벨은 프롬프트에 넣지 않고, 검증기에서 `intent_match` 계산에만 사용.

---

### `evaluate_turn` (Node2)

| 읽기 | 쓰기 |
|------|------|
| `predicted_intent`, `current_text`, `previous_summary`, `eval_model`, `sleep_time` | `eval_result` (전체 교체) |

루브릭 프롬프트에 **`##intent##`**(Node1 결과), **`##text##`**, **`##previous_turns_summary##`** 주입.  
`_raw_response`는 **루브릭 호출 응답**만 해당.

---

### `summarize_previous` (Node3)

| 읽기 | 쓰기 |
|------|------|
| `conversations`, `current_human_index`, `current_turn_idx`, `turns_total`, `eval_result`(행 조립), 기타 `current_*`, `conversation_id` | `previous_summary`, `current_turn_idx`, `completed_turns`(행 **1개** append) |

동작 순서(개념):

1. 지금까지 평가한 턴에 대해 **`completed_turns`에 넣을 `record` 딕셔너리**를 만든다(의도·루브릭·골드 등).
2. **마지막 평가 턴이 아니면** LLM으로 `##prev_summary##` + `##latest_turn##`(직전 사용자·어시스턴트 발화 일부)을 합쳐 **`previous_summary` 갱신**.
3. 마지막 턴이면 요약 LLM은 호출하지 않고(다음 턴 없음), `previous_summary`는 그대로 둔다.

`record`에는 **요약 텍스트 필드가 없음**(위 1절 참고).

---

### `finalize_results`

| 읽기 | 쓰기 |
|------|------|
| `completed_turns` 전체 | `eval_result`에 **구조 요약 통계**(`structural_summary` 형태) |

LLM 없음. 그래프 종료 직전 한 번 실행.

---

## 4. 흐름도 (한 대화 · N턴)

```mermaid
flowchart LR
  subgraph turnLoop [턴마다 반복]
    P[prepare_turn]
    N1[classify_intent]
    N2[evaluate_turn]
    N3[summarize_previous]
    P --> N1 --> N2 --> N3
    N3 -->|next turn| P
  end
  turnLoop --> F[finalize]
```

- **`previous_summary`**: 턴이 진행될수록 갱신(마지막 턴 직후는 갱신 LLM 생략 가능).
- **`completed_turns`**: 턴마다 1행 추가.

---

## 5. 관련 코드

| 파일 | 내용 |
|------|------|
| [`code/graph/state.py`](../code/graph/state.py) | `TurnEvalState`, `completed_turns` reducer |
| [`code/graph/nodes.py`](../code/graph/nodes.py) | 노드 함수 본문 |
| [`code/graph/graph_builder.py`](../code/graph/graph_builder.py) | 엣지·조건부 라우팅 |
