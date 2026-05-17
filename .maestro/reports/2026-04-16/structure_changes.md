# 구조 변경 요약 (2026-04-16)

## 새 디렉터리·파일

```
code/graph/
  __init__.py
  state.py           # TurnEvalState
  prompts.py         # INTENT_CLASSIFY / RUBRIC_EVAL / SUMMARY 프롬프트
  nodes.py           # 그래프 노드 함수
  graph_builder.py   # build_turn_eval_graph()
  batch_runner.py    # run_batch_sync()

run_turn_eval_langgraph.py   # 루트 엔트리 (MT JSONL + LangGraph)

code/graph/prompt/            # 노드별 YAML (n1_intent_classifier 등) — prompts.py가 로드

scripts/enrich_structural_summary.py  # structural_summary 집계만 재생성 (골드 메타 백필)
```

## 골드 메타 (MAD/CAMEL 다이제스트)

- `meta.tier_gold` / `intent_gold[].rubric_breakdown_gold` → `turn_eval_runs.json` → `structural_summary` 집계 필드. 요약: `.maestro/reports/2026-04-16/turn_eval_gold_meta_pipeline.md`

## 출력 레이아웃

- 레거시와 동일: `Optimized/YYYY-MM-DD/te_HHMMSS(_tag)(_rN)/`
- 반복 비교 배치: `Optimized/YYYY-MM-DD/te_batch_HHMMSS(_tag)/`

## 그래프 흐름 (고수준)

```
prepare_turn → classify_intent → evaluate_turn → summarize_previous
                                                      ↓
                                            (more turns? → prepare_turn | finalize)
```

## 문서

- 사용자·온보딩용 상세: [`docs/TURN_EVAL_LANGGRAPH.md`](../../../docs/TURN_EVAL_LANGGRAPH.md)
