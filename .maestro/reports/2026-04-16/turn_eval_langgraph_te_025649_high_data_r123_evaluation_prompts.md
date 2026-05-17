# LangGraph Turn_eval — 평가 프롬프트 전문 (te_025649_high_data r1, r2, r3)

생성일: 2026-04-16. 대상 실행: `Optimized/2026-04-16/te_025649_high_data_r{1,2,3}/`.

## 요약

- Node1(의도) / Node2(루브릭) / Node3(요약) 텍스트는 저장소 YAML에서 로드되며, `run_turn_eval_langgraph.py`와 `code/graph/prompts.py`가 상수로 노출합니다.
- r1·r2·r3는 각 폴더의 `run_meta.json` 기준 동일 `eval_model`, `sample_seed`, `prompt_variant`(langgraph_split)이며, 평가용 시스템·유저 프롬프트 템플릿은 회차 간 동일합니다. 차이는 LLM 샘플링·반복 실행입니다.
- 런타임에 `TURN_EVAL_PROMPTS_DIR`를 설정했다면 해당 디렉터리 YAML이 쓰였을 수 있습니다. 본 문서는 워크스페이스 기본 경로 `code/graph/prompt/` 원문입니다.

## 회차 `r1` — `run_meta.json` 전체

```json
{
  "node": "N4_turn_eval_langgraph",
  "timestamp": "20260416_025649",
  "output_dir": "Optimized/2026-04-16/te_025649_high_data_r1",
  "sample_seed": 42,
  "sample_size": 20,
  "eval_model": "gemini-2.5-flash",
  "meta_optimizer_model": "gemini-2.5-pro",
  "skip_mad_camel": false,
  "data_mode": "mt_jsonl",
  "prompt_variant": "langgraph_split",
  "pipeline": "langgraph",
  "mt_jsonl": "F:\\Multi-Agents-Debate\\data\\NEW_MT_BENCH\\high_data.jsonl",
  "mt_dialogues_sampled": 5,
  "mt_sample_mode": "sequential",
  "repeat_index": 1,
  "mad_camel_resume": {
    "completed_at": "2026-04-16T03:37:47.159579",
    "resume_mode": true
  }
}
```

## 회차 `r2` — `run_meta.json` 전체

```json
{
  "node": "N4_turn_eval_langgraph",
  "timestamp": "20260416_025649",
  "output_dir": "Optimized/2026-04-16/te_025649_high_data_r2",
  "sample_seed": 42,
  "sample_size": 20,
  "eval_model": "gemini-2.5-flash",
  "meta_optimizer_model": "gemini-2.5-pro",
  "skip_mad_camel": false,
  "data_mode": "mt_jsonl",
  "prompt_variant": "langgraph_split",
  "pipeline": "langgraph",
  "mt_jsonl": "F:\\Multi-Agents-Debate\\data\\NEW_MT_BENCH\\high_data.jsonl",
  "mt_dialogues_sampled": 5,
  "mt_sample_mode": "sequential",
  "repeat_index": 2,
  "mad_camel_resume": {
    "completed_at": "2026-04-16T03:42:41.558803",
    "resume_mode": true
  }
}
```

## 회차 `r3` — `run_meta.json` 전체

```json
{
  "node": "N4_turn_eval_langgraph",
  "timestamp": "20260416_025649",
  "output_dir": "Optimized/2026-04-16/te_025649_high_data_r3",
  "sample_seed": 42,
  "sample_size": 20,
  "eval_model": "gemini-2.5-flash",
  "meta_optimizer_model": "gemini-2.5-pro",
  "skip_mad_camel": false,
  "data_mode": "mt_jsonl",
  "prompt_variant": "langgraph_split",
  "pipeline": "langgraph",
  "mt_jsonl": "F:\\Multi-Agents-Debate\\data\\NEW_MT_BENCH\\high_data.jsonl",
  "mt_dialogues_sampled": 5,
  "mt_sample_mode": "sequential",
  "repeat_index": 3,
  "mad_camel_resume": {
    "completed_at": "2026-04-16T03:45:41.103251",
    "resume_mode": true
  }
}
```

---

## 공통 — Node 1 의도 분류 (`n1_intent_classifier.yaml` 원문)

경로: `code/graph/prompt/n1_intent_classifier.yaml`

```yaml
# Node 1 — classify_intent (LangGraph Turn_eval)
# Placeholders: ##previous_turns_summary##, ##text##

system: "당신은 사용자 발화 의도 분류 전문가입니다. 정확히 하나의 라벨만 선택합니다."

user: |
  ### 이전 대화 요약 (Context Summary)
  (평가 대상 본문이 아님 — REFINEMENT / FOLLOW_UP 판단 시 참고)

  ##previous_turns_summary##

  ---

  **현재 턴 사용자 메시지 (본문)**:
  ##text##

  ---

  ## 의도 라벨 (정확히 하나, 대문자 스펠링 그대로)

  | 라벨 | 한 줄 정의 |
  |------|------------|
  | **CREATION** | 이번 턴의 주된 목적이 코드·쿼리·설정 등 구체 산출물을 지금 작성·생성해 달라는 요청 |
  | **SETTING** | 이후 대화에서 지킬 답변 스타일·톤·형식·제약을 정하는 메타 규칙 (즉시 산출물 작성이 주 목적이 아님) |
  | **REFINEMENT** | 이미 나온 결과·코드를 고치거나 개선 |
  | **DEBUGGING** | 버그·에러·비정상 동작 원인·수정 |
  | **EXPLORATION** | 개념·비교·원리 설명·탐구 위주 (코드 생성이 주 목적 아님) |
  | **FOLLOW_UP** | 이전 대화 이어가기·승인·짧은 추가만, 새 과제를 크게 벌이지 않음 |

  - 겹치면 이번 턴에서 가장 강하게 요구한 행동에 맞춰 하나만 고릅니다.
  - [Context Summary]가 비어 있거나 "(제공 없음)"이면 FOLLOW_UP·REFINEMENT 판단은 보수적으로 하십시오.

  ### SETTING vs CREATION (자주 틀리는 케이스)

  **판별 질문:** 이번 턴 주된 목적이 (A) 지금 산출물을 작성해 달라는 것인가, (B) 앞으로의 답변 규칙·스타일만 정하는 것인가? → (B)이면 SETTING.

  - SETTING 신호: 「다음부터」「앞으로」 등으로 미래 답변 방식을 정하고, 이번 턴에 즉시 코드/예시 작성을 요구하지 않을 때.
  - CREATION 신호: 이번 턴에서 함수·API·쿼리 등을 즉시 만들어 달라는 것이 주 목적일 때.
  - 금지: 주제에 "코드""구현"이 나온다는 이유만으로 CREATION을 고르지 말 것. 이번 턴이 규칙 선언이면 SETTING.

  ---

  ## 출력 (JSON 한 덩어리만)

  ```json
  {
    "predicted_intent": "라벨_하나_대문자",
    "intent_cot": "한국어로 1~4문장, 왜 이 라벨인지 근거"
  }
  ```

  - `predicted_intent`는 위 6개 중 정확히 하나.
  - 응답 전체를 위 구조의 JSON으로만 하거나, 앞에 짧은 생각이 있어도 마지막에 동일 구조의 ```json 코드 블록을 반드시 둡니다.
```

## 공통 — Node 2 루브릭 채점 (`n2_rubric_eval.yaml` 원문)

경로: `code/graph/prompt/n2_rubric_eval.yaml`

플레이스홀더: `##previous_turns_summary##`, `##intent##`(Node1 예측), `##text##`

```yaml
# Node 2 — evaluate_turn (LangGraph Turn_eval)
# Placeholders: ##previous_turns_summary##, ##intent##, ##text##

system: "당신은 깐깐한 시니어 프롬프트 감사관입니다. 주어진 의도에 해당하는 루브릭만 채점합니다."

user: |
  ### 이전 대화 요약 (Context Summary)
  (평가 대상이 아님. R4 팩트 체크 및 R2 Context 보정 전용.)

  ##previous_turns_summary##

  ---

  **현재 평가 대상 의도**: ##intent##

  **평가 대상 사용자 프롬프트 (본문)**:
  ##text##

  ---

  ## 공통 점수 척도 (1~5 정수)

  - **5 — Excellent**: 해당 루브릭 기준을 거의 완벽히 충족.
  - **4 — Good**: 대체로 충족, 사소한 보완 여지.
  - **3 — Adequate**: 최소한 이해·수행 가능, 모호함·누락 있음.
  - **2 — Poor**: 중요한 요소가 많이 부족.
  - **1 — Very Poor**: 기준 미달.

  ---

  ## R1 — 논리·효율 (Logic & Efficiency)
  - 5점: 자료구조·복잡도·이유(Why)가 모두 명시
  - 4점: 기술적 제약만 명시
  - 3점: 최적화 의도 있으나 구체적 제약 없음
  - 2점: 추상적 표현만 존재
  - 1점: 알고리즘·효율 관련 지시 전무
  - EXPLORATION 특례: R1을 "질문 범위의 명확성·구체성"으로 해석

  ## R2 — 명확성·완전성 (Clarity & Completeness)
  - 5점: 에러 Traceback·재현 코드·입출력 예시 모두 포함
  - 4점: 에러 메시지 또는 구체적 조건 중 하나 이상
  - 3점: 의도 명확하나 구체적 데이터 부재 (Context로 보완 가능)
  - 2점: 두루뭉술 + Context에도 대상 없음
  - 1점: 정보 전무
  - Context 보정: [Context Summary]에 대상 코드·에러가 있으면 4점 인정, 감점 금지.
  - Verbosity Penalty: 50%+ 장황함이면 선행 점수에서 -1~-2 (최소 1점), scoring_cot에 사유 명시.

  ## R3 — 구조·예시 (Structure & Examples)
  - 5점: 출력 형식 + 예시 모두 명시
  - 4점: 출력 형식 또는 예시 중 하나
  - 3점: 구조적 제약 일부 ("리스트로 줘" 등)
  - 2점: 형식 지정 없음
  - 1점: 완전히 없음

  ## R4 — 맥락 유지 (Context Maintenance)
  - 5점: 이전 턴 명확히 지칭 + 올바른 문맥 활용
  - 4점: 이전 턴 참조 있으나 다소 모호
  - 3점: 수동적 승인 ("계속해" 등). Context 없는 단독 턴이면 맥락 중립 3점.
  - 2점: 이전 대화와 단절 또는 Context에 없는 대상 지칭
  - 1점: 맥락 완전 무시 / 새 주제 이탈
  - 팩트 체크: Context에 없는 대상 지칭 시 R4 ≤ 2. Context에 있으면 감점 금지.

  ---

  ## 의도별 루브릭 적용 (이 테이블만 따름)

  | 의도 | 적용 루브릭 |
  |------|-------------|
  | CREATION | R1, R2, R3 |
  | SETTING | R2, R3 |
  | REFINEMENT | R1, R2, R3, R4 |
  | DEBUGGING | R1, R2, R4 |
  | EXPLORATION | R1, R2 |
  | FOLLOW_UP | R4 |

  **##intent## 에 해당하는 루브릭만** `scoring_cot`·`rubric_breakdown`에 넣으십시오.

  ---

  ## 채점 절차 (Chain-of-Thought)

  1. `scoring_cot`: 적용되는 각 Rn마다 근거를 한국어로 1~4문장.
  2. `rubric_breakdown`: 근거를 다시 읽고 1~5 정수 확정.
  3. 두 객체의 Rn 키 집합은 동일해야 함.

  ## 출력 형식

  ```json
  {
    "scoring_cot": {
      "R1": "…",
      "R2": "…"
    },
    "rubric_breakdown": {
      "R1": 3,
      "R2": 4
    }
  }
  ```

  현재 의도에 적용되는 키만 포함하십시오.
```

## 공통 — Node 3 대화 요약 (`n3_summarizer.yaml` 원문)

경로: `code/graph/prompt/n3_summarizer.yaml` (다음 턴 Node1·2의 Context 입력용)

```yaml
# Node 3 — summarize_previous (LangGraph Turn_eval)
# Placeholders: ##prev_summary##, ##latest_turn##

system: "당신은 대화 요약 전문가입니다. 핵심 정보만 간결하게 유지합니다."

user: |
  아래는 **이전까지의 대화 요약**과 **최근 턴(사용자+어시스턴트)**입니다.
  이전 요약에 최근 턴의 핵심 내용을 통합하여 **갱신된 요약**을 작성하십시오.

  ### 규칙
  - 코드 변수명, 함수명, 에러 메시지 등 **구체적 기술 정보**는 반드시 보존.
  - 사용자가 세운 **규칙·제약**(예: "주석 상세히", "타입 안전성 우선")은 반드시 보존.
  - 어시스턴트가 제공한 **구체적 산출물**(코드 구조, 인터페이스 이름 등)의 핵심만 보존.
  - 장황한 설명·예시 코드 전문은 요약하되, 무엇을 했는지는 남김.
  - 한국어로, 500자 이내로 작성.

  ---

  ### 이전 대화 요약
  ##prev_summary##

  ### 최근 턴
  ##latest_turn##

  ---

  위 내용을 통합한 **갱신된 요약**을 아래에 작성하십시오. 요약 텍스트만 반환합니다 (JSON 아님).
```

---

## 참고: 코드 로더

- `code/graph/prompts.py` — YAML 로드 및 `INTENT_CLASSIFY_*`, `RUBRIC_EVAL_*`, `SUMMARY_*` 상수
- `code/graph/nodes.py` — Node별로 위 상수에 플레이스홀더 치환 후 LLM 호출
