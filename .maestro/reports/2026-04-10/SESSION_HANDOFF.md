# 다음 대화 세션 온보딩 (2026-04-10 기준)

새 채팅에서 Turn_eval / MT 벤치 / MAD·CAMEL을 이어갈 때 **먼저 볼 파일**과 **할 일** 요약.

## 1. 꼭 읽으면 좋은 파일

| 파일 | 이유 |
|------|------|
| `run_turn_eval_mad_optimizer.py` (모듈 상단 docstring) | 환경변수, MT JSONL, 출력 경로 `Optimized/YYYY-MM-DD/te_*`, `TURN_EVAL_RESUME_FROM` |
| `data/NEW_MT_BENCH/run_seed_s001_s005_all_low.jsonl` | smoke 다중턴 + `intent_gold`, `tier_gold`, `rubric_breakdown_gold` 예시 |
| `code/utils/turn_eval_joint_intent_prompt.txt` | joint Turn_eval 시스템 프롬프트 원본 |
| `code/utils/sync_turn_eval_to_config.py` | txt → `config4all.json` 반영 (프롬프트 수정 후) |
| `docs/TURN_EVAL_SCORE_TIER_BANDS.md` | 점수↔티어 정합 규칙 (파이프라인 `tier_score_alignment`와 동일) |
| `docs/TURN_EVAL_GOLD_RUBRICS_run_seed_s001_s005.md` | smoke 골드 루브릭·실측 표 |

## 2. 세션에서 한 작업 요약 (.maestro)

| 보고서 | 내용 |
|--------|------|
| `.maestro/reports/2026-04-10/turn_eval_tier_rubric_gold_mad_camel.md` | 티어·루브릭 골드, digest/MAD/CAMEL, 실행 예시 |
| `.maestro/reports/2026-04-10/optimized_output_layout_te_paths.md` | `te_*` 날짜별 폴더 구조 |

## 3. 실행 시 주의

- PowerShell에 **`TURN_EVAL_RESUME_FROM`** 가 남아 있으면 Turn_eval 없이 MAD+CAMEL만 돈다. 전체 파이프라인 전에 `Remove-Item Env:TURN_EVAL_RESUME_FROM`.
- 의존성: `uv run python ...` 권장 (plain `python`은 `backoff` 등 누락 가능).

## 4. 다음에 할 만한 일 (선택)

- 새 실행은 `Optimized/YYYY-MM-DD/te_HHMMSS/`에 쌓임. **구** `N4_turn_eval_*` 폴더를 날짜별로 정리·아카이브할지 결정.
- `optimized_prompt.json`을 `sync_turn_eval_to_config.py`로 다시 넣어 배포할지 검토.
- `preset_grid_3_strict_senior_alllow_goldref.jsonl` 등 다른 MT 파일에도 `rubric_breakdown_gold`를 채울지 결정.
