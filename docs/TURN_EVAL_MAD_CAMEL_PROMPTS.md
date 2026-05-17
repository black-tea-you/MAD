# Turn_eval — MAD · CAMEL 시스템 프롬프트와 토론 입력

`run_turn_eval_mad_optimizer.py`가 Turn_eval 런 이후(또는 `TURN_EVAL_RESUME_FROM` 재개 시) 호출하는 **MAD(토론)**와 **CAMEL 계열 메타 옵티마이저**가, **어떤 시스템 프롬프트를 어디서 쓰는지**, **토론/최적화 유저 메시지에 무엇이 들어가는지**, 그리고 **원하는 평가 방향을 반영하려면 무엇을 조정할 수 있는지**를 정리한다.

**관련 코드**

- MAD: `run_baseline.py` — `Debate`
- Turn_eval 결선: `run_turn_eval_mad_optimizer.py` — `debate_config_turn_eval`, `build_debate_topic`, `MODERATOR_PROMPT_TURN_EVAL`, `JUDGE_PROMPT_LAST2_TURN_EVAL`
- CAMEL(Turn_eval 전용): `code/utils/prompt_optimizer.py` — `TurnEvalPromptOptimizerAgent.optimize_turn_eval_prompt`

---

## 1. 전체 흐름 (한 줄)

1. `turn_eval_runs.json` 행들 → **카드**(`build_summary_cards`) + **다이제스트**(`build_turn_eval_digest_for_llm`) + **평가용 템플릿 일부** → **`debate_topic` 문자열**로 합쳐진다.
2. **토론 에이전트**는 `config4all.json`에서 읽은 **플레이어/중재관 메타 프롬프트**(시스템) + **토론 라운드별 유저 이벤트**(주제가 `##debate_topic##`에 주입됨)로 돈다.
3. 토론이 끝나면 **CAMEL**은 별도 **메타 옵티마이저 시스템 프롬프트**(코드에 고정) + **원본 Turn_eval 템플릿 + 트랜스크립트 + 토론 결론 + structural_summary(JSON 문자열)** 를 한 번에 보낸다.

---

## 2. MAD — 시스템 프롬프트는 어디서 오나

### 2.1 `cfg_all = load_config()` — `code/utils/config4all.json`

`debate_config_turn_eval(cfg_all, topic)`이 `cfg_all`을 복사한 뒤, 아래만 Turn_eval 전용으로 **덮어쓴다**.

- `moderator_prompt` → `MODERATOR_PROMPT_TURN_EVAL` (`run_turn_eval_mad_optimizer.py` 상단 상수)
- `judge_prompt_last2` → `JUDGE_PROMPT_LAST2_TURN_EVAL`

그 외 토론에 쓰이는 키는 **설정 파일 그대로**이다(이름은 `run_baseline.Debate`가 기대하는 것과 일치해야 함).

| 역할 | 설정 키 (통상) | `Agent`에 넣는 방식 |
|------|----------------|----------------------|
| 찬성·반대 플레이어 | `player_meta_prompt` | `set_meta_prompt` — **시스템** |
| 중재·판정 에이전트 | `moderator_meta_prompt` | Moderator / Judge의 `set_meta_prompt` — **시스템** |

즉, **토론 “성격”(찬성은 ~, 반대는 ~)** 은 대부분 `config4all.json`의 위 두 메타 프롬프트로 결정된다.

### 2.2 토론 “주제”는 시스템이 아니라 **유저 메시지 쪽 템플릿**에 들어간다

`Debate.__init__` → `_init_prompt()`에서 다음 키들에 **`##debate_topic##` 전체가 치환**된다.

- `player_meta_prompt`, `moderator_meta_prompt` — 코드상 치환 대상에 포함되나, 실무적으로는 **`affirmative_prompt`, `debate_topic`이 들어간 다른 필드**가 주제를 담는다(아래 3절).
- **`affirmative_prompt`, `judge_prompt_last2`** 등도 `##debate_topic##` 치환 대상이다.

실제 라운드 1에서는:

- 찬성: `affirmative_prompt`(이미 `debate_topic` 포함)를 **첫 user 이벤트**로 `add_event` → `ask()`.

이후 라운드는 `debate_prompt` + 상대 답변 등.

**정리:** Turn_eval 점수에 대한 **구체적 사실(카드·다이제스트)** 은 **`debate_topic` 문자열**로 들어가고, 이 문자열은 주로 **유저 멀티턴의 첫/후속 메시지**를 통해 모델에 전달된다. 시스템 프롬프트는 “역할”을, 주제 텍스트는 “이번 토론의 재료”를 맡는 구조에 가깝다.

---

## 3. MAD — `debate_topic` 안에 무엇이 들어가나 (`build_debate_topic`)

`build_debate_topic(prompt_excerpt, cards, digest)` (`run_turn_eval_mad_optimizer.py`)가 만든다.

| 구성 요소 | 내용 |
|-----------|------|
| 고정 머리글 (영문) | N4 Turn_eval, R1–R4, **티어(high/mid/low) 보정 논의** 요구 등 |
| `--- Turn_eval prompt (first 1200 chars) ---` | **`turn_template`의 앞 1200자** — 레거시 한 덩어리 프롬프트(`turn_eval_prompt` / joint / intent_only / 파일)에서 온 문자열. LangGraph 재개 시 `original_prompt`가 플레이스홀더면 **의미 없는 문자열이 들어갈 수 있으므로** 비우고 `TURN_EVAL_PROMPT_VARIANT`로 config에서 읽거나, 실제 템플릿을 넣어야 함. |
| `--- Per-sample cards (compact) ---` | 턴당 **한 줄 카드**: id, gold intent, struct_ok, predicted_intent, intent_match, 에러, **본문 앞 140자**, `rubric_breakdown`, (있으면) 골드 루브릭 vs 모델, 티어 정합 요약 등 |
| `--- Structured digest ... ---` | **한국어 불릿 형태** 다이제스트: 건수 요약, 의도 불일치 목록, 루브릭 target vs actual, 티어별 점수 분포, 턴별 `rubric_breakdown` 한 줄·발화 일부 등 |

**전체 `turn_eval_runs.json` 원본 JSON을 그대로 붙이지는 않는다.** 동일 정보를 **카드 + 다이제스트로 압축**한 것이다. `scoring_cot` 전문·모델 raw 전문은 기본 경로에 **포함되지 않는다**.

`TURN_EVAL_RESUME_FROM` 재개 시, 각 행의 `raw_response_file`이 있으면 `_raw_response` 필드가 채워지지만, **다이제스트 생성 함수는 주로 `parsed`/메타를 사용**한다.

---

## 4. MAD — Turn_eval 전용으로 코드에 박힌 부분 (수정 시 여기)

`run_turn_eval_mad_optimizer.py`:

- `MODERATOR_PROMPT_TURN_EVAL` — 중재관에게 **JSON만** 내도록 한 지시, `##aff_ans##`, `##neg_ans##`, `##round##`
- `JUDGE_PROMPT_LAST2_TURN_EVAL` — 최종 판정 JSON, `##debate_topic##` 포함

토론 주제 상단의 **“Affirmative / Negative 입장 한 줄”** 도 이 파일의 `build_debate_topic` 본문에 고정되어 있다.

---

## 5. CAMEL(Turn_eval) — 시스템 프롬프트와 유저 페이로드

`TurnEvalPromptOptimizerAgent.optimize_turn_eval_prompt` (`code/utils/prompt_optimizer.py`).

### 5.1 시스템 (고정 문자열)

역할: “Turn_eval용 시스템 프롬프트를 개선하라”, R1–R4·의도 매핑·JSON 제약·FOLLOW_UP/R4 등을 언급, **`llm_digest`·티어·골드 루브릭 설명**을 읽으라고 함.

출력: JSON `reasoning` + `optimized_system_prompt` (placeholders `##intent##`, `##text##` 언급).

### 5.2 유저 메시지 (한 블록)

순서대로 포함:

1. `Target Node` — `N4_turn_eval`
2. **`Original Turn_eval System Prompt`** — 레거시 파이프라인과 동일한 `turn_template` 문자열 (MAD의 `debate_topic`에 쓴 것과 동일 출처)
3. **`Debate Transcript`** — `[Role]: content` 형식 문자열
4. **`Debate Conclusion`** — `debate_result`에서 뽑은 JSON (preference, Reason, debate_answer 등)
5. **`Structural validation summary`** — **`structural_summary` 전체를 JSON 직렬화한 문자열**  
   - 재개 시 `run_mad_camel_resume`에서 **`llm_digest` 필드를 digest 문자열로 갱신**한 뒤 저장한다.  
   - 레거시 `run_once`도 평가 직후 digest를 넣는다.

즉 CAMEL은 **토론 원문 + 구조 요약 JSON 전체(길 수 있음)** 를 함께 본다.

**모델:** `GEMINI_META_OPTIMIZER_MODEL` 등 환경변수 (`run_turn_eval_mad_optimizer.py` docstring 참고).

---

## 6. LangGraph 결과로 MAD/CAMEL만 돌릴 때 주의

- `optimized_prompt.json`의 `original_prompt`가 `"(langgraph split prompts)"`이면, **토론 주제의 “프롬프트 1200자”와 CAMEL의 “원본 시스템 프롬프트”가 실질적으로 무의미**해진다.  
  → 재개 전에 **`original_prompt`를 비우고** `TURN_EVAL_PROMPT_VARIANT`로 config 템플릿을 쓰거나, **대표 템플릿 전문**을 넣는 것이 좋다.
- LangGraph는 **노드별 YAML**로 채점하지만 MAD/CAMEL이 최적화하는 것은 **레거시 한 덩어리 `turn_eval_*_prompt` 스타일**이다. “split 프롬프트 전체 최적화”는 **별도 설계**(다이제스트 확장 또는 여러 메타 호출)가 필요하다.

---

## 7. 원하는 평가/토론 방향을 반영하려면 — 무엇을 추가·바꿀 수 있나

### 7.1 데이터·골드 메타 (평가·다이제스트에 바로 반영) — **완료 (파이프라인 적용됨)**

**데이터 출처 (평가 JSONL의 `meta`):**

| 필드 | 의미 | 파이프라인 처리 |
|------|------|-------------------|
| **`meta.intent_gold`** | 턴별 골드 의도 | ✅ `intent_match`, 다이제스트 의도 불일치 절 |
| **`meta.tier_gold`** | 턴별 high/mid/low | ✅ `tier_gold_map` → 각 행 `tier_gold` → `structural_summary.tier_score_alignment` + 다이제스트·카드 |
| **`intent_gold[].rubric_breakdown_gold`** (또는 `rubric_gold`) | 턴별 정답 R1–R4 | ✅ `rubric_gold_map` → 행 `rubric_breakdown_gold` → `rubric_gold_vs_model` + 다이제스트 target vs actual + 카드 |

**구현 요약 (반드시 이 경로로 반영):**

- LangGraph: `dialogue_to_graph_input`이 위 `meta`를 읽어 state에 넣고, `prepare_turn` → 행 저장 시 `tier_gold` / `rubric_breakdown_gold` 부착.
- `finalize_results` / 병합 `_build_merged_structural_summary`: `apply_gold_aggregates_to_summary`로 **`tier_score_alignment`**, (루브릭 골드 있을 때만) **`rubric_gold_vs_model`** 주입.
- MAD: `build_summary_cards`, `build_turn_eval_digest_for_llm`이 동일 행 필드를 사용 (다이제스트 상단에 티어/루브릭 골드 턴 개수 요약 포함).
- 레거시 `run_once` / `run_mad_camel_resume`: 동일 집계·다이제스트.

**LangGraph 전용 검증·로그 (`run_turn_eval_langgraph.py`):**

- `tier_gold`가 `intent_gold` 턴 중 일부에 빠지면 **항상 WARNING**.
- `TURN_EVAL_LOG_GOLD_META_COVERAGE=1`이면 대화마다 `[GOLD_META] … tier=R/N rubric=M/N` 한 줄 출력.
- `TURN_EVAL_STRICT_TIER_GOLD_META` / `TURN_EVAL_STRICT_RUBRIC_GOLD_META`로 **데이터셋 엄격 검사(누락 시 종료)** 가능.

**`high_data.jsonl` 등:** 티어만 있고 루브릭 정답이 없으면 `rubric_gold_vs_model`은 생략되고 **티어 정합**만 채워진다. 루브릭 골드까지 쓰려면 각 `intent_gold`에 `rubric_breakdown_gold` 추가.

**이미 저장된 런에 집계만 다시 넣기 (API 없음):**

```bash
uv run python scripts/turn_eval/enrich_structural_summary.py Optimized/YYYY-MM-DD/te_HHMMSS_tag_rN
```

### 7.2 토론 논지·포맷 (MAD) — **문서상 조정 위치만 (코드 기본값 변경 없음)**

| 목표 | 조정 위치 |
|------|-----------|
| 찬/반의 관점·어조 | `config4all.json` — `player_meta_prompt`, (필요 시) `affirmative_prompt`/`negative_prompt`/`debate_prompt` |
| 중재·판정 JSON 스키마 | `MODERATOR_PROMPT_TURN_EVAL`, `JUDGE_PROMPT_LAST2_TURN_EVAL` (`run_turn_eval_mad_optimizer.py`) |
| 토론에 “무엇을 반드시 논의할지” | `build_debate_topic` 본문(영문 블록), 또는 `debate_topic` 생성 전에 문자열 접두/접미 추가 (코드 수정) |
| 턴별로 **더 많은 필드**를 넣고 싶다 | `build_summary_cards` / `build_turn_eval_digest_for_llm`에 필드 추가 (코드 수정) — 예: `scoring_cot` 요약 길이, intent_cot 일부 |

### 7.3 메타 옵티마이저 목표 (CAMEL) — **선택 과제**

| 목표 | 조정 위치 |
|------|-----------|
| “무엇을 고쳐라” 지시 강화 | `TurnEvalPromptOptimizerAgent`의 `system_instruction` 및 `user_event` 문구 (`code/utils/prompt_optimizer.py`) |
| **LangGraph 노드별**로 따로 최적화 | 현재는 **단일 `initial_prompt` 문자열**만 출력 → YAML 3종을 각각 넣으려면 **스크립트/에이전트 분리 또는 다중 호출**이 필요 (기능 확장) |
| 레거시 템플릿만이 아니라 **현재 YAML 결합문**을 주고 싶다 | 재개 시 `original_prompt`에 수동으로 합친 텍스트를 넣거나, 생성 스크립트로 주입 |

### 7.4 완전 수동 주제 — **선택**

- `debate_topic.txt`를 만든 뒤 토론만 돌리는 공식 API는 없고, **커스텀은 `build_debate_topic` 호출 전 topic 문자열을 바꾸는 방식**(포크·스크립트)이 일반적이다.

---

## 8. 요약 표

| 단계 | 시스템 프롬프트 출처 | 유저 쪽에 실리는 핵심 |
|------|----------------------|------------------------|
| MAD 찬성·반대 | `config4all` `player_meta_prompt` | 라운드별로 주제·상대 답변 포함 (주제 본문에 카드+다이제스트+프롬프트 발췌) |
| MAD 중재·판정 | `config4all` `moderator_meta_prompt` + 라운드에서 `moderator_prompt`(Turn_eval 전용 JSON 지시) | 양측 답변, `##round##` |
| CAMEL | `TurnEvalPromptOptimizerAgent` 고정 시스템 문구 | 원본 템플릿 + 트랜스크립트 + 토론 결론 + **전체 structural_summary JSON** |

더 넓은 실행 옵션은 `run_turn_eval_mad_optimizer.py` 모듈 상단 docstring과 [`TURN_EVAL_RUN_MODES_GUIDE.md`](TURN_EVAL_RUN_MODES_GUIDE.md), [`TURN_EVAL_LANGGRAPH.md`](TURN_EVAL_LANGGRAPH.md)의 MAD/CAMEL 재개 절을 참고한다.
