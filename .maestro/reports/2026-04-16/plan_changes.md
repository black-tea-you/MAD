# 계획 변경 요약 (2026-04-16)

## 반영된 계획

- LangGraph 기반 Turn_eval 마이그레이션 계획(의도 분류 노드 → 루브릭 노드 → 증분 요약 노드, state 관리, 대화 단위 반복)을 코드로 반영함.
- 동시 실행: `TURN_EVAL_MAX_CONCURRENT`(최대 5)로 `repeat`×`대화` 조합 태스크를 병렬 처리.

## 계획과의 차이·후속

- **MAD/CAMEL**: 계획상 "그래프 밖 후속"으로 두었으며, 현재 `run_turn_eval_langgraph.py`는 Turn_eval 산출물 저장만 수행. MAD/CAMEL은 레거시 스크립트의 `TURN_EVAL_RESUME_FROM` 경로로 이어가는 방식이 자연스러움(별도 실행).
