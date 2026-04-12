# Turn_eval 산출물 경로 변경 — 날짜 폴더 + 짧은 이름 (`te_*`)

**정본 코드:** `run_turn_eval_mad_optimizer.py`

## 새 규칙

- 단일 실행: `Optimized/YYYY-MM-DD/te_HHMMSS/`
- `TURN_EVAL_REPEAT>1`: `te_HHMMSS_r1` … `te_HHMMSS_rN`
- 반복 배치 요약: `Optimized/YYYY-MM-DD/te_batch_HHMMSS/` (`consistency_report.json`, `consistency_rubrics_only.json`, `batch_meta.json`)
- **`te`** = turn eval (구 `N4_turn_eval_<stamp>` 대체)

## 메타

- `run_meta.json`: `timestamp` = 전체 `YYYYMMDD_HHMMSS`, `output_dir` = 상대 경로 문자열 추가
- `TURN_EVAL_RESUME_FROM`: 새 경로 또는 **레거시** `Optimized/N4_turn_eval_*` 폴더 모두 허용

## 문서 반영

- `docs/TURN_EVAL_VARIABILITY.md` — 산출물 경로 절 갱신 + 레거시 안내
- `.maestro/reports/2026-04-10/turn_eval_tier_rubric_gold_mad_camel.md` — 새 경로 패턴 한 줄

## 레포에 남아 있는 구 폴더

- `Optimized/N4_turn_eval_*` 등은 **자동 이전 없음**. 필요 시 수동으로 날짜 폴더 아래로 정리 가능.
