# Turn_eval — LangGraph 파이프라인

MT JSONL 멀티턴 벤치에 대해 **의도 분류 → 루브릭 채점 → 증분 대화 요약**을 LangGraph로 나누어 실행하고, **대화×repeat** 단위로 최대 5개까지 동시에 돌릴 수 있는 엔트리포인트입니다.  
레거시 단일 스크립트 호출(`run_turn_eval_mad_optimizer.py`의 joint 모드)과 병행할 수 있으며, 출력 디렉터리 규칙은 동일합니다.

**State·노드별 입출력·요약이 JSON에 남는지 여부**는 **[`TURN_EVAL_LANGGRAPH_STATE.md`](TURN_EVAL_LANGGRAPH_STATE.md)** 를 참고하세요.

---

## 전제

- 프로젝트 루트에서 실행: `uv run python run_turn_eval_langgraph.py`
- **필수**: `TURN_EVAL_MT_JSONL` — MT 벤치 JSONL 경로 (`meta.intent_gold` 기준으로 턴 루프)
- `.env`에 API 키 등 설정 (`LLM_PROVIDER`, `GEMINI_API_KEY` 등) — [`docs/COLAB_DRIVE_QWEN_TURN_EVAL_GEMINI_MAD.md`](COLAB_DRIVE_QWEN_TURN_EVAL_GEMINI_MAD.md) 참고

---

## 아키텍처 (한 줄 요약)

| 구성 | 경로 | 역할 |
|------|------|------|
| State | `code/graph/state.py` | `TurnEvalState` — 대화 ID, 턴 인덱스, 요약, `completed_turns` 누적 등 |
| 프롬프트 | `code/graph/prompt/n*.yaml` (+ `prompts.py` 로더) | 노드별 YAML (`n1_intent_classifier` 등) |
| 노드 | `code/graph/nodes.py` | prepare / 의도 / 루브릭 / 요약 / finalize |
| 그래프 | `code/graph/graph_builder.py` | `build_turn_eval_graph()` → `CompiledStateGraph` |
| 배치 | `code/graph/batch_runner.py` | `run_batch_sync` — asyncio + semaphore + executor |
| 엔트리 | `run_turn_eval_langgraph.py` | 샘플링·태스크 생성·저장·consistency 리포트 |

그래프 흐름:

```text
prepare_turn → classify_intent → evaluate_turn → summarize_previous
                                                        ↓
                                              (다음 턴 있음 → prepare_turn | finalize → END)
```

---

## 환경 변수

| 변수 | 기본 | 설명 |
|------|------|------|
| `TURN_EVAL_MT_JSONL` | (없으면 종료) | MT JSONL 파일 경로 |
| `GEMINI_MODEL` | `run_baseline` 기본 | 평가·요약에 쓰는 모델명 |
| `TURN_EVAL_SAMPLE_SEED` | `42` | 대화 샘플 시드 |
| `TURN_EVAL_SAMPLE_SIZE` | `20` | 샘플링할 **대화** 개수 |
| `TURN_EVAL_MT_SAMPLE_MODE` | `random` | `random` \| `sequential` |
| `TURN_EVAL_REPEAT` | `1` | 대화마다 전체 그래프를 몇 번 반복할지 (consistency 실험용) |
| `TURN_EVAL_MAX_CONCURRENT` | `5` | 동시에 돌릴 그래프 수 상한 (**최대 5**) |
| `TURN_EVAL_TEST_NAME` | 빈 문자열 | 출력 폴더 태그에 포함 |
| `TURN_EVAL_SKIP_MAD_CAMEL` | `0` | meta에만 기록; LangGraph 스크립트는 MAD/CAMEL을 **실행하지 않음** (아래 참고) |
| `GEMINI_META_OPTIMIZER_MODEL` | `gemini-2.5-pro` | `run_meta.json` 등 메타 필드용 |

> 레거시의 `TURN_EVAL_MT_MSG_MAX_CHARS`는 LangGraph 경로에서 이전 맥락 구축에 쓰이지 않음 — 증분 **LLM 요약**을 사용합니다.

---

## 실행 예시 (PowerShell)

```powershell
$env:TURN_EVAL_MT_JSONL = "data/NEW_MT_BENCH/high_data.jsonl"
$env:TURN_EVAL_SAMPLE_SIZE = "5"
$env:TURN_EVAL_MT_SAMPLE_MODE = "sequential"
uv run python run_turn_eval_langgraph.py
```

동시 실행 + repeat (예: 변동성 비교):

```powershell
$env:TURN_EVAL_MT_JSONL = "data/NEW_MT_BENCH/high_data.jsonl"
$env:TURN_EVAL_SAMPLE_SIZE = "5"
$env:TURN_EVAL_REPEAT = "3"
$env:TURN_EVAL_MAX_CONCURRENT = "5"
uv run python run_turn_eval_langgraph.py
```

---

## 출력

- 단일 repeat: `Optimized/YYYY-MM-DD/te_HHMMSS(_tag)/`
- repeat > 1: `.../te_HHMMSS(_tag)_r1`, `_r2`, …  
  각 폴더 안에 해당 repeat 구간의 **모든 대화** 턴이 `turn_eval_runs.json` 등으로 **병합**되어 저장됨.
- repeat > 1: `Optimized/YYYY-MM-DD/te_batch_HHMMSS(_tag)/` — `consistency_report.json`, `consistency_rubrics_only.json`, `batch_meta.json`

주요 파일 의미는 [`docs/TURN_EVAL_RUN_MODES_GUIDE.md`](TURN_EVAL_RUN_MODES_GUIDE.md)의 출력 설명과 동일한 패턴입니다.

---

## 레거시 `run_turn_eval_mad_optimizer.py`와의 차이

| 항목 | 레거시 (joint 등) | LangGraph |
|------|-------------------|-----------|
| 입력 | MT JSONL 또는 merged JSON | **MT JSONL만** (`TURN_EVAL_MT_JSONL` 필수) |
| 턴당 LLM | 보통 1회 (joint) | 의도 1 + 루브릭 1 + (첫 턴 제외) 요약 1 |
| 이전 맥락 | 문자열 트렁케이트 요약 | 증분 LLM 요약 |
| 동시 실행 | 순차 repeat | `repeat`×`대화` 태스크 병렬 (최대 5) |
| MAD/CAMEL | 옵션으로 동일 스크립트 내 실행 | **이 스크립트에서는 미실행** |

### MAD / CAMEL 후속

LangGraph 실행이 끝난 디렉터리(예: `Optimized/.../te_*`)에 `turn_eval_runs.json`, `structural_summary.json`이 있으면, 레거시와 같이 **`TURN_EVAL_RESUME_FROM`**을 그 경로로 설정해 `run_turn_eval_mad_optimizer.py`만 다시 실행하면 MAD+CAMEL만 이어서 돌릴 수 있습니다.

---

## 검증·변동성 문서와의 연결

- 반복 실행 시 루브릭/Raw 비교: [`.maestro/reports/2026-04-13/turn_eval_high_strict_rules_repeat3_consistency.md`](../.maestro/reports/2026-04-13/turn_eval_high_strict_rules_repeat3_consistency.md)
- 티어·점수 밴드: [`docs/TURN_EVAL_SCORE_TIER_BANDS.md`](TURN_EVAL_SCORE_TIER_BANDS.md)
