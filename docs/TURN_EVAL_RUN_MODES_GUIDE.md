# Turn_eval 실행 가이드 (Legacy / Joint / Intent-only)

이 문서는 현재 레포에서 `run_turn_eval_mad_optimizer.py`를 실행할 때 자주 쓰는 모드를 한 번에 정리한 실행 레시피입니다.

**LangGraph 파이프라인**(MT JSONL 전용 · 의도/루브릭/증분 요약 분리 · 동시 실행)은 별도 문서: **[`TURN_EVAL_LANGGRAPH.md`](TURN_EVAL_LANGGRAPH.md)**.

---

## 1) 공통 전제

- 프로젝트 루트에서 실행:
  - `uv run python run_turn_eval_mad_optimizer.py`
- 기본 출력 경로:
  - 기본: `Optimized/YYYY-MM-DD/te_HHMMSS/`
  - 태그 사용 시: `Optimized/YYYY-MM-DD/te_HHMMSS_<test>_<dataset>/`
  - 반복 실행 시: `..._r1`, `..._r2`, ...
  - 반복 요약: `te_batch_HHMMSS(_<test>_<dataset>)/`
- MT JSONL 벤치 사용 시:
  - `TURN_EVAL_MT_JSONL=<jsonl 경로>`
  - `TURN_EVAL_SAMPLE_SIZE=<대화 샘플 수>`
  - `TURN_EVAL_MT_SAMPLE_MODE=random|sequential`
  - `TURN_EVAL_MT_MSG_MAX_CHARS=<이전 턴 요약 시 메시지별 최대 글자수>`
  - `TURN_EVAL_TEST_NAME=<테스트 라벨(선택)>` (출력 폴더명에 반영)

---

## 2) 프롬프트 Variant 요약

| Variant | 설정값 | 목적 | 모델 출력 핵심 |
|---|---|---|---|
| Legacy | `TURN_EVAL_PROMPT_VARIANT=legacy` | 골드 intent를 템플릿에 주고 루브릭 채점 | `scoring_cot`, `rubric_breakdown` |
| Joint | `TURN_EVAL_PROMPT_VARIANT=joint` | intent+루브릭을 한 번에 blind 추론 | `predicted_intent`, `intent_cot`, `rubric_breakdown` |
| Intent-only | `TURN_EVAL_PROMPT_VARIANT=intent_only` | 의도 분류만 확인(Qwen 가성비 모드) | `predicted_intent`, `intent_cot` |

> `intent_only`는 루브릭 점수를 만들지 않고, 골드 intent와의 일치율(`intent_match`) 중심으로 확인합니다.

---

## 3) 빠른 실행 예시 (PowerShell)

### A. Legacy (루브릭 포함, 기본)

```powershell
$env:LLM_PROVIDER='gemini'
$env:GEMINI_MODEL='gemini-2.5-flash'
$env:TURN_EVAL_PROMPT_VARIANT='legacy'
$env:TURN_EVAL_SKIP_MAD_CAMEL='1'
uv run python run_turn_eval_mad_optimizer.py
```

### B. Joint (의도+루브릭 blind)

```powershell
$env:LLM_PROVIDER='gemini'
$env:GEMINI_MODEL='gemini-2.5-flash'
$env:TURN_EVAL_PROMPT_VARIANT='joint'
$env:TURN_EVAL_SKIP_MAD_CAMEL='1'
uv run python run_turn_eval_mad_optimizer.py
```

### C. Intent-only (Qwen 의도 분류 전용)

```powershell
$env:LLM_PROVIDER='colab'
$env:COLAB_ENDPOINT='http://127.0.0.1:11434/v1'
$env:COLAB_API_KEY='none'
$env:COLAB_MODEL='qwen3.5:4b'
$env:COLAB_OLLAMA_NUM_CTX='32768'

$env:TURN_EVAL_PROMPT_VARIANT='intent_only'
$env:TURN_EVAL_SKIP_MAD_CAMEL='1'
$env:TURN_EVAL_TEST_NAME='qwen_intent_check'
$env:TURN_EVAL_MT_JSONL='data/NEW_MT_BENCH/low_data.jsonl'
$env:TURN_EVAL_SAMPLE_SIZE='1'
$env:TURN_EVAL_MT_SAMPLE_MODE='sequential'
$env:TURN_EVAL_MT_MSG_MAX_CHARS='1200'

uv run python run_turn_eval_mad_optimizer.py
```

> 위 예시의 출력 폴더명 예: `te_214530_qwen_intent_check_run_seed_s001_s005_all_low/`

---

## 4) Colab + Ollama(Qwen) 권장값

- 환경변수:
  - `LLM_PROVIDER=colab`
  - `COLAB_ENDPOINT=http://127.0.0.1:11434/v1`
  - `COLAB_MODEL=qwen3.5:4b` (예시)
  - `COLAB_OLLAMA_NUM_CTX=16384~32768` 권장
- 이유:
  - 긴 시스템 프롬프트 + MT 요약이 길어지면 기본 컨텍스트에서 잘리거나 빈 응답이 날 수 있음.
  - 빈 응답은 `json_parse_error: Expecting value: line 1 column 1 (char 0)`로 나타날 수 있음.

---

## 5) 결과 확인 포인트

### 핵심 파일

- `run_meta.json`: 실행 메타 정보 (`prompt_variant`, `eval_model`, 경로 등)
- `turn_eval_runs.json`: 턴별 결과 본문
- `structural_summary.json`: 구조 검증 요약 및 intent 일치 요약
- `turn_eval_runs_raw/`: 원시 모델 응답 텍스트

### intent-only에서 특히 볼 값

- `turn_eval_runs.json`의 각 항목:
  - `intent` (gold)
  - `predicted_intent`
  - `intent_match` (True/False)
- `structural_summary.json`:
  - `intent_only_mode`
  - `intent_gold_match.correct`, `intent_gold_match.wrong`
  - `intent_gold_match.mismatches`

---

## 6) MAD+CAMEL 이어서 실행 (Resume)

Turn_eval를 먼저 저장한 뒤, 나중에 토론/메타최적화만 이어서 돌릴 수 있습니다.

```powershell
$env:TURN_EVAL_RESUME_FROM='Optimized/2026-04-13/te_123456'
$env:LLM_PROVIDER='gemini'
$env:GEMINI_MODEL='gemini-2.5-flash'
$env:GEMINI_META_OPTIMIZER_MODEL='gemini-2.5-pro'
uv run python run_turn_eval_mad_optimizer.py
```

---

## 7) 자주 생기는 이슈 체크리스트

- `json_parse_error: Expecting value...`
  - `turn_eval_runs_raw/` 파일이 비었는지 확인
  - `COLAB_OLLAMA_NUM_CTX` 상향 (예: `32768`)
  - `TURN_EVAL_MT_MSG_MAX_CHARS` 하향 (예: `2000 -> 1000`)
- `Saved under ...`가 보이는데 노트북이 경로를 못 찾는 경우
  - 실행 `cwd`와 레포 루트 일치 확인
  - Colab 노트북의 검색 glob이 `Optimized/*/te_*` 형태인지 확인

---

## 8) 관련 파일

- 실행기: `run_turn_eval_mad_optimizer.py`
- 검증기: `code/utils/turn_eval_validator.py`
- 프롬프트:
  - `code/utils/turn_eval_prompt.txt`
  - `code/utils/turn_eval_joint_intent_prompt.txt`
  - `code/utils/turn_eval_intent_only_prompt.txt`
- Colab 노트북: `Jupyter_Colab/P_p_Qwen.ipynb`
