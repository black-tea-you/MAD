# 골드 메타(tier_gold, rubric_breakdown_gold) 파이프라인 반영 (2026-04-16)

정본 문서: [`docs/TURN_EVAL_MAD_CAMEL_PROMPTS.md`](../../../docs/TURN_EVAL_MAD_CAMEL_PROMPTS.md) **§7**

## 요약 — **§7.1 완료**

- **데이터 출처**: MT JSONL의 **`meta.tier_gold`**, **`meta.intent_gold[].rubric_breakdown_gold`** (또는 `rubric_gold`). 레거시 `expand_mt_records_to_eval_rows`와 동일한 의미.
- **LangGraph**: `run_turn_eval_langgraph.dialogue_to_graph_input`이 맵을 채운 뒤 **`_enforce_mt_gold_meta`**로 커버리지 검사(선택적 엄격 종료·선택적 로그).
- **행 저장**: `code/graph/nodes.py` `summarize_previous`가 `tier_gold`, `rubric_breakdown_gold`를 `turn_eval_runs.json` 행에 기록.
- **집계**: `run_turn_eval_mad_optimizer.apply_gold_aggregates_to_summary` → `structural_summary`에 `tier_score_alignment`, (있을 때) `rubric_gold_vs_model`. LangGraph `finalize`·`_build_merged_structural_summary`·`run_mad_camel_resume`에서 호출.
- **MAD 입력**: `build_summary_cards`, `build_turn_eval_digest_for_llm` (다이제스트 헤더에 티어/루브릭 골드 턴 수).

## 환경 변수 (LangGraph)

| 변수 | 역할 |
|------|------|
| `TURN_EVAL_LOG_GOLD_META_COVERAGE` | 1이면 대화당 `[GOLD_META] tier=R/N rubric=M/N` 출력 |
| `TURN_EVAL_STRICT_TIER_GOLD_META` | 1이면 `meta.tier_gold` 누락 시 종료 |
| `TURN_EVAL_STRICT_RUBRIC_GOLD_META` | 1이면 `rubric_breakdown_gold` 누락 시 종료 |

`tier_gold` 누락 시 **WARNING**은 설정과 무관하게 출력.

## 스크립트

- `scripts/enrich_structural_summary.py` — 저장된 `turn_eval_runs.json`으로 `structural_summary` 집계만 갱신 (API 없음).

## §7.2–7.4

- **7.2–7.4**는 레시피/확장 과제로, 이번 변경에서 기본 동작을 바꾸지 않음. 상세는 정본 §7 표 참고.
