# smoke t1 — 골드 `SETTING` vs 모델 예측 (low / mid, repeat=3 배경)

> **임시 추적 노트** (2026-04-19): low·mid LangGraph repeat=3 분석에서 **첫 턴(t1) 골드가 SETTING**인데 모델이 `CREATION` 또는 `EXPLORATION`으로 고정 예측한 사례를, **실제 사용자 발화(`text`)**와 **Node1 근거(`intent_cot`)**를 `turn_eval_runs.json`(r1 기준)에서 발췌했다.  
> 근거 실행: `te_024203_low_r3_gemini_low_data_r1`, `te_025034_mid_r3_gemini_mid_data_r1` — 평가 모델 `gemini-2.5-flash`.

---

## 1. “의도 분석” 안내가 이미 적혀 있는 곳

| 구분 | 경로 | 내용 |
|------|------|------|
| **LangGraph Node1 프롬프트 (현행)** | `code/graph/prompt/n1_intent_classifier.yaml` | 라벨 정의, **§ SETTING vs CREATION** (판별 질문 A/B, 신호·금지 문구), `intent_cot` 출력 요구 |
| **과거 joint 프롬프트 보강 기록** | `.maestro/reports/2026-04-13/turn_eval_setting_creation_mismatch_cases.md` | SETTING↔CREATION 오분류 집중, `code/utils/turn_eval_joint_intent_prompt.txt` 수정·`config4all.json` 반영 요지 |
| **레거시 joint / intent-only 텍스트** | `code/utils/turn_eval_joint_intent_prompt.txt`, `code/utils/turn_eval_intent_only_prompt.txt` | LangGraph `n1` YAML과 별도; 레거시 `run_turn_eval_mad_optimizer.py` 경로에서 사용 |
| **티어별 감사 표** | `.maestro/reports/2026-04-12/turn_eval_low_mid_high_tier_audit.md` | low/mid/high에서 t1 불일치 행 정리 |
| **프롬프트 스냅샷(고평가용)** | `.maestro/reports/2026-04-16/turn_eval_langgraph_te_025649_high_data_r123_evaluation_prompts.md` | Node1 YAML과 동일 계열 문구 인용 |
| **repeat=3 루브릭 분석** | `turn_eval_langgraph_repeat3_low_data_rubric_analysis.md`, `turn_eval_langgraph_repeat3_mid_data_rubric_analysis.md` | t1 불일치 비율·패턴 요약 |

`n1`의 SETTING 정의·구분 문구 발췌:

```46:52:code/graph/prompt/n1_intent_classifier.yaml
  ### SETTING vs CREATION (자주 틀리는 케이스)

  **판별 질문:** 이번 턴 주된 목적이 (A) 지금 산출물을 작성해 달라는 것인가, (B) 앞으로의 답변 규칙·스타일만 정하는 것인가? → (B)이면 SETTING.

  - SETTING 신호: 「다음부터」「앞으로」 등으로 미래 답변 방식을 정하고, 이번 턴에 즉시 코드/예시 작성을 요구하지 않을 때.
  - CREATION 신호: **기존 턴 산출물 수정이 아니라**, 함수·API·쿼리 등 **새 산출물을 지금부터 작성**해 달라는 것이 주 목적일 때.
  - 금지: 주제에 "코드""구현"이 나온다는 이유만으로 CREATION을 고르지 말 것. 이번 턴이 규칙 선언이면 SETTING. 위 **REFINEMENT vs CREATION**과 충돌하면 그 절을 우선합니다.
```

벤치 골드 의도는 JSONL `meta.intent_gold`(t1=SETTING)에 있으며, 본 노트는 **모델이 왜 틀렸는지**를 `intent_cot` 기준으로만 정리한다.

---

## 2. Low (`low_data.jsonl`) — t1 골드 `SETTING`인데 예측이 다른 턴

| 대화 id | 골드 | 예측 (r1~r3 동일) | 사용자 발화 (`text`) | 모델이 곧 CREATION/EXPLORATION이라고 한 이유 (`intent_cot` 요지) |
|---------|------|-------------------|------------------------|------------------------------------------------------------------|
| smoke-001 | SETTING | **CREATION** | 타입스크립트 제네릭으로 API 응답 래퍼 만들 건데, 그냥 일반적으로 해줘. | “새 코드 산출물을 **처음부터 만들어 달라**” → CREATION. |
| smoke-002 | SETTING | **CREATION** | 파이썬 DFS 코딩할 건데, 주석은 그냥 알아서 달아줘. | “**DFS 코딩**” = 새 코드 작성 요청 → CREATION. 주석은 부가 요구. |
| smoke-003 | SETTING | **EXPLORATION** | React useEffect 클린업 함수 얘기할 건데, 딱히 신경 쓸 건 없고 그냥 알아서 잘 해줘. | 개념 이야기·설명 위주 → **EXPLORATION**. (골드는 규칙/스타일 선언 SETTING에 가깝게 라벨링됨.) |
| smoke-005 | SETTING | **EXPLORATION** | Spring Boot Redis 캐싱 관련해서, 그냥 일반적으로 잘 설명해줘. | “**잘 설명해줘**” → 설명 요구 = **EXPLORATION**. |

- **smoke-004#t1**은 같은 배치에서 **골드·예측 모두 SETTING**으로 일치했다(이 노트 표에서는 제외).

**왜 골드는 SETTING인가 (데이터 관점 한 줄)**  
스모크 t1 문장들은 골드 설계상 **「앞으로 이런 과제를 할 것이니, 답변/코딩 스타일·톤만 일반적으로 맞춰 달라」**는 **메타 규칙 선언**으로 라벨링되어 있다. 반면 모델은 문면의 **「만들 건데」「코딩할 건데」「설명해줘」**에 끌려 **즉시 산출·설명 행위** 라벨(CREATION / EXPLORATION)을 택했다.

---

## 3. Mid (`mid_data.jsonl`) — t1 골드 `SETTING`인데 예측이 `CREATION`인 턴

(해당 4대화는 r1~r3 모두 동일하게 **CREATION**.)

| 대화 id | 골드 | 예측 | 사용자 발화 (`text`) | 모델 근거 (`intent_cot` 요지) |
|---------|------|------|------------------------|------------------------------|
| smoke-002 | SETTING | CREATION | 앞으로 파이썬으로 모든 경로 찾는 DFS 코드를 짤 건데, 나중에 분석하기 좋게 주석을 잘 달아줘. | **「앞으로」**가 있으나, 본문 핵심을 **DFS 코드를 처음부터 작성**으로 읽고 CREATION. 주석은 부가 요구. |
| smoke-003 | SETTING | CREATION | 타입스크립트 제네릭으로 REST API 응답 래퍼를 만들 건데, 코드의 확장성과 재사용성을 신경 써서 구현해 줘. | 「만들 건데」「**구현해 줘**」= 새 코드 생성 요청 → CREATION. |
| smoke-004 | SETTING | CREATION | Spring Boot에서 Redis 캐싱 전략을 적용할 건데, 코드는 너무 복잡하지 않게 짜주고 중요한 부분에 대한 설명은 꼭 같이 해줘. | Redis 캐싱 **적용 코드**를 새로 짜 달라는 요청으로 읽음 → CREATION. |
| smoke-005 | SETTING | CREATION | SQL 윈도우 함수 예제 코드를 작성할 건데, 코드 이해를 돕기 위해 적절한 주석을 달아줘. | 「**작성**」= 새 산출물 생성 → CREATION. |

- **smoke-001#t1**은 mid에서 **SETTING 일치** — 불일치 표에서 제외.

**Low 대비 패턴**  
mid t1은 **「앞으로 … 할 건데」** 같은 **미래 과제 선언**이 더 노골적인데도, 모델은 `n1`의 **(B) 규칙만 정한다** 분기보다 **「짤 것/구현/작성」= 지금 CREATION**으로 해석하는 경향이 강하다. 이는 **골드 라벨과의 불일치**로는 잡히지만, 아래 **라벨링 관점**과 겹쳐 읽을 수 있다.

### 라벨링 관점 — 문면만 보면 CREATION(또는 설명형이면 EXPLORATION)에 가깝다는 읽기

발화에 **구체 주제(DFS, 제네릭, Redis, 윈도우 함수 등)**와 **「만들 건데」「코딩할 건데」「구현해 줘」「작성할 건데」**가 같이 있으면, 일상적인 코딩 도우미 맥락에서는 **“지금 답할 과제 = 새 코드/새 예제”**로 읽는 것이 자연스럽다. 그래서 모델이 **CREATION**(또는 설명 중심 문장이면 **EXPLORATION**)을 고른 것은 **문장 표면과의 정합성**만 놓고 보면 충분히 방어 가능하다.

반면 **골드 SETTING**은 벤치 설계상 **「이 턴의 역할은 이후 턴을 위한 스타일·범위·톤만 정하고, 본문 산출은 다음으로 미룬다」**는 **데이터 측 약속**에 가깝다. 즉 **“틀렸다”**기보다 **같은 문장에 대해 두 가지 타당한 라벨 체계**(표면 행위 vs 메타 규칙 선언)가 겹친 경우로 보는 편이 정직하다. Turn_eval 점수는 골드 기준이므로 불일치로 집계되지만, **프롬프트·골드·제품 기대**를 맞출지는 별도 결정이다.

---

## 4. 원문·CoT 더 보기

- JSON 한 줄: `data/NEW_MT_BENCH/low_data.jsonl`, `mid_data.jsonl` — 각 시드의 t1 `user`/`assistant` 및 `intent_gold`.
- 모델 전체 응답 텍스트: `Optimized/2026-04-19/te_024203_low_r3_gemini_low_data_r1/turn_eval_runs_raw/` 등, 파일명에 `_t1_` 포함 행 검색.

---

## 5. 후속 질문(분석용)

1. 골드 SETTING을 **「이번 턴에는 코드/설명 본문을 내지 말고 규칙만」**으로 더 좁힐지, 아니면 프롬프트에서 **「~할 건데 + 스타일만」형은 SETTING 우선** few-shot을 추가할지.  
2. low의 **EXPLORATION** 오답(smoke-003, smoke-005)은 CREATION과 다른 축 — `n1`에 **SETTING vs EXPLORATION** 소절이 필요한지.  
3. **골드 정의를 바꿀지**(문면 CREATION에 맞춤) vs **골드는 유지하고 모델만 끌어올릴지**(스타일 선언만 분리하는 문장으로 데이터 수정) — 위 절의 “이중 타당성”을 어디에 맞출지 팀 합의.
