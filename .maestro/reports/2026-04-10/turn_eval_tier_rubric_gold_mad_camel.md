# Turn_eval 파이프라인 변경 — 티어·루브릭 골드·MAD/CAMEL (2026-04-10)

**정본/연동 문서**
- `docs/TURN_EVAL_SCORE_TIER_BANDS.md` — 점수↔허용 티어
- `docs/TURN_EVAL_GOLD_RUBRICS_run_seed_s001_s005.md` — smoke JSONL 골드 루브릭·실측 표

## 1. 데이터 (`data/NEW_MT_BENCH/`)

- **`run_seed_s001_s005_all_low.jsonl`**
  - 각 `intent_gold` 항목에 **`rubric_breakdown_gold`** (R1–R4, low 티어에 맞춰 **1~2**만 사용).
  - 기존 **`tier_gold`**(전 턴 `low`)는 그대로 두며, 파이프라인이 `turn` 기준으로 평가 행에 붙임.

## 2. 코드 — `run_turn_eval_mad_optimizer.py`

- **MT 확장** (`expand_mt_records_to_eval_rows`)
  - `meta.tier_gold`를 `turn`으로 매핑해 행에 **`tier_gold`**.
  - 기존: `rubric_breakdown_gold` / `rubric_gold` → **`rubric_breakdown_gold`**.
- **실행 레코드** (`run_once`): `tier_gold`, `rubric_breakdown_gold`를 `turn_eval_runs.json`에 유지.
- **집계** `_tier_score_alignment_aggregate`
  - 구조 검증 통과 턴만, 모델 `rubric_breakdown` 각 칸에 대해 `docs/TURN_EVAL_SCORE_TIER_BANDS.md` 규칙으로 **정합/불일치**, **티어별 점수 히스토그램**, 불일치 목록(상한).
- **`structural_summary.json`**: `tier_score_alignment` 블록(위 집계).
- **Digest** (`build_turn_eval_digest_for_llm`): 티어 vs 점수 절·분포·MAD 지시(과채점/분포 논의 필수).
- **카드** (`build_summary_cards`): `tier_gold`, `tier_score_cells_aligned=k/n`.
- **`build_debate_topic`**: 데이터셋 티어가 있을 때 **점수 분포·보정** 논의 의무 문단.
- **모더레이터 / 최종 judge 프롬프트**: 티어 보정 쟁점 반영.
- **모듈 docstring**: `TURN_EVAL_MT_JSONL` 설명에 `tier_gold`·`rubric_breakdown_gold` 요약.

## 3. 코드 — `code/utils/prompt_optimizer.py`

- **TurnEvalPromptOptimizerAgent**: structural JSON의 `tier_score_alignment`, 히스토그램·불일치를 CAMEL 입력 해석에 사용하라는 한 줄 추가.

## 4. 샘플 실행 결과

- 전체 파이프라인(Turn_eval → MAD → CAMEL), smoke JSONL 20턴(구 경로):  
  **`Optimized/N4_turn_eval_20260412_223026/`**  
- 이후 실행은 **`Optimized/YYYY-MM-DD/te_HHMMSS/`** 형태로 저장됨 (`run_turn_eval_mad_optimizer.py`).
- **주의:** 셸에 **`TURN_EVAL_RESUME_FROM`** 가 남아 있으면 Turn_eval 없이 MAD+CAMEL만 실행됨. 전체 돌리기 전에  
  `Remove-Item Env:TURN_EVAL_RESUME_FROM` 등으로 제거.

## 5. 실행 예시 (PowerShell)

```powershell
Set-Location <repo>
Remove-Item Env:TURN_EVAL_RESUME_FROM -ErrorAction SilentlyContinue
$env:TURN_EVAL_MT_JSONL = "data\NEW_MT_BENCH\run_seed_s001_s005_all_low.jsonl"
$env:TURN_EVAL_SAMPLE_SIZE = "5"
$env:TURN_EVAL_PROMPT_VARIANT = "joint"
uv run python run_turn_eval_mad_optimizer.py
```

## 6. 이전에 반영된 관련 항목(동일 세션 맥락)

- `rubric_breakdown_gold` vs 모델 **`target`/`actual`** 비교: 카드·digest·`rubric_gold_vs_model`.
- **`llm_digest`** + `build_debate_topic`에 digest 블록.
- **`TURN_EVAL_RESUME_FROM`**: resume 시 `tier_gold`/`rubric_breakdown_gold`가 `turn_eval_runs.json`에 있으면 동일 로직 적용.
