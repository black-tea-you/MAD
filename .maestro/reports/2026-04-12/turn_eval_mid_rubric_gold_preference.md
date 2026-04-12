# Turn_eval mid 벤치: 루브릭 골드 설계 선호 (2026-04-12)

## 결정

- **`tier_gold`가 mid인 데이터**에 대해, 골드 루브릭(`rubric_breakdown_gold`)을 **티어 정합용으로 2~4점만 쓰도록 미리 맞추는 작업**은 **당분간 하지 않는다.**
- 우선 **Turn_eval 실행이 끝난 뒤** `turn_eval_runs.json`의 모델 `rubric_breakdown`과 **수동으로 점수·발화를 비교**하는 흐름을 택한다.
- 티어↔점수 밴드 정합(`docs/TURN_EVAL_SCORE_TIER_BANDS.md`)은 **오프라인 검증·추후 골드 확정** 단계에서 다시 쓰면 된다.

## 맥락

- `run_mid_gold5_medium_fewshot.jsonl` 실험에서 골드를 mid 밴드에 맞춰 넣었으나, **벤치 의도와 달리 “골드를 밴드에 맞추는 것”이 선행**된 느낌이 있어 보류.
- JSONL 쪽은 **`rubric_breakdown_gold` 없이** 두거나, 나중에 **발화 기준으로 1~5를 자유롭게** 정한 뒤 비교표를 만드는 쪽이 낫다.

## 관련 산출물

- Turn_eval만: `Optimized/2026-04-12/te_231353/` (이후 `TURN_EVAL_RESUME_FROM`으로 MAD·CAMEL 연결 가능)
- 파이프라인: `run_turn_eval_mad_optimizer.py` (`TURN_EVAL_SKIP_MAD_CAMEL`, `TURN_EVAL_RESUME_FROM`)
