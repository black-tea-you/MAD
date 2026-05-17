# 코드 변경 요약 (2026-04-16)

## LangGraph Turn_eval 파이프라인

### 신규

- **`code/graph/`** — Turn_eval을 LangGraph `StateGraph`로 오케스트레이션.
  - `state.py` — `TurnEvalState` (TypedDict, `completed_turns`는 reducer로 누적).
  - `prompts.py` — 노드별 짧은 시스템·유저 프롬프트 (의도 분류 / 루브릭 / 증분 요약).
  - `nodes.py` — `prepare_turn` → 의도 분류 → 루브릭 → 요약 → 루프 → `finalize`.
  - `graph_builder.py` — 그래프 정의·컴파일.
  - `batch_runner.py` — `asyncio` + `Semaphore` + `ThreadPoolExecutor`로 최대 동시 실행(기본 최대 5).

- **`run_turn_eval_langgraph.py`** — MT JSONL 전용 엔트리포인트.
  - `TURN_EVAL_MT_JSONL` 필수.
  - `repeat`×`대화` 수만큼 그래프 태스크를 만들어 병렬 실행 후, repeat별로 `Optimized/.../te_*_rN`에 병합 저장.
  - `repeat > 1`이면 `te_batch_*`에 `consistency_report.json` 등 (레거시와 동일한 비교 목적).

### 의존성

- **`pyproject.toml`** — `langgraph` (및 전이 의존: `langchain-core` 등) 추가.

### 레거시

- **`run_turn_eval_mad_optimizer.py`** — `apply_gold_aggregates_to_summary`, MAD 다이제스트/카드용 골드 집계 재사용; `run_mad_camel_resume` 등에서 호출 통일.
- **`code/utils/agent.py`**, **`turn_eval_validator.py`** — LangGraph 노드에서 재사용 (기본 변경 없음).

### 동작 차이 (요약)

- LangGraph 경로는 턴당 LLM 호출이 **의도 분류 + 루브릭 + (마지막 턴 제외) 증분 요약**으로 늘어남.
- 현재 구현에서는 스크립트 내에서 **MAD/CAMEL을 실행하지 않음** — 산출물에 placeholder만 두고, 후속은 `TURN_EVAL_RESUME_FROM`으로 레거시 `run_turn_eval_mad_optimizer.py`의 resume 경로를 사용하면 됨.

### 골드 메타 파이프라인 (tier / rubric_breakdown_gold)

- **데이터**: MT JSONL `meta.tier_gold`, `intent_gold[].rubric_breakdown_gold` → LangGraph state 및 `turn_eval_runs.json` 행 → `structural_summary`의 `tier_score_alignment` / `rubric_gold_vs_model` → MAD **카드·다이제스트** (`build_summary_cards`, `build_turn_eval_digest_for_llm`). 상세는 `docs/TURN_EVAL_MAD_CAMEL_PROMPTS.md` §7 및 `.maestro/reports/2026-04-16/turn_eval_gold_meta_pipeline.md`.
- **`run_turn_eval_langgraph.py`**: `dialogue_to_graph_input` 후반에 **`_enforce_mt_gold_meta`** (티어 누띙 WARNING, `TURN_EVAL_STRICT_*`, `TURN_EVAL_LOG_GOLD_META_COVERAGE`).
- **`code/graph/nodes.py`** `finalize`, **`run_turn_eval_langgraph._build_merged_structural_summary`**: `apply_gold_aggregates_to_summary`.
- **`scripts/enrich_structural_summary.py`**: 기존 산출 폴더에 집계만 재주입 (API 없음).
