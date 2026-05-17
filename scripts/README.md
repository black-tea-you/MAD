# Scripts

유틸리티 스크립트 모음. **실행 엔트리포인트**(`run_*.py`)는 저장소 루트에 두고, 보조·분석·데이터 처리만 `scripts/` 아래에 둡니다.

## 레이아웃

```text
scripts/
├── README.md
├── turn_eval/          # Turn_eval / LangGraph 산출물 분석·백필
│   ├── enrich_structural_summary.py
│   ├── tier_rubric_mean_compare_high_mid_low.py
│   ├── write_langgraph_repeat3_rubric_report.py
│   └── gen_tier_dialogue_audit.py
└── data/
    ├── dataset_download.py
    └── dataset_conversation/   # data/dataset_conversation/*.json 읽기/쓰기
        ├── merge_intent_datasets.py
        ├── convert_json.py
        └── remove_fields.py
```

## Turn_eval (`scripts/turn_eval/`)

| 스크립트 | 용도 |
|----------|------|
| `enrich_structural_summary.py` | `turn_eval_runs.json` → `structural_summary.json` 골드 집계 백필 (API 없음) |
| `tier_rubric_mean_compare_high_mid_low.py` | high/mid/low repeat=3 루브릭 스칼라 평균 (콘솔) |
| `write_langgraph_repeat3_rubric_report.py` | `te_batch_*` → `.maestro` 스타일 루브릭 변동 MD |
| `gen_tier_dialogue_audit.py` | 티어별 대화·의도 감사 MD 생성 (고정 경로, 필요 시 인자화) |

예:

```bash
uv run python scripts/turn_eval/enrich_structural_summary.py Optimized/YYYY-MM-DD/te_HHMMSS_tag_r1
uv run python scripts/turn_eval/write_langgraph_repeat3_rubric_report.py --batch-dir Optimized/.../te_batch_* --out .maestro/reports/.../report.md --report-date YYYY-MM-DD
```

## Data (`scripts/data/`)

| 스크립트 | 용도 |
|----------|------|
| `dataset_download.py` | Hugging Face 등에서 라벨링용 샘플 추출 |
| `dataset_conversation/merge_intent_datasets.py` | 카테고리 JSON → `all_intents_numbered.json` |
| `dataset_conversation/convert_json.py` | 레거시 텍스트 파일 → `*.json` |
| `dataset_conversation/remove_fields.py` | JSON에서 `reason`/`confusion` 필드 제거 |

데이터 파일 위치는 항상 **`data/dataset_conversation/`** (스크립트는 경로만 참조).

## 루트 엔트리포인트 (이동하지 않음)

- `run_turn_eval_langgraph.py` — LangGraph Turn_eval
- `run_turn_eval_mad_optimizer.py` — 레거시 Turn_eval + MAD/CAMEL
- `run_baseline.py`, `run_meta_optimizer.py`, `run_batch_eval_optimizer.py`, `run_reoptimization.py`
- `main.py`, `interactive.py`
