# 코드 변경 요약 (2026-04-13)

## Ollama / Colab 컨텍스트

- **`code/utils/agent.py`**
  - `COLAB_OLLAMA_NUM_CTX` / `OLLAMA_NUM_CTX`: `LLM_PROVIDER=colab`일 때 `chat.completions.create(..., extra_body={"options": {"num_ctx": n}})` 전달.
  - `ask()`에서 출력 토큰 예산 계산 시 동일 `num_ctx`를 컨텍스트 상한으로 사용.
  - `message.content`가 `None`이면 빈 문자열 반환.

## Turn_eval — intent-only 모드

- **`code/utils/turn_eval_intent_only_prompt.txt`** (신규): 짧은 blind 의도 분류 전용; `predicted_intent` + `intent_cot` JSON만 요구.
- **`code/utils/turn_eval_validator.py`**: `parse_intent_only_json`, `validate_turn_eval_intent_only_output`.
- **`run_turn_eval_mad_optimizer.py`**
  - `TURN_EVAL_PROMPT_VARIANT=intent_only` 지원; `run_meta.prompt_variant`, `structural_summary.intent_only_mode` / `intent_gold_match`.
  - `build_turn_eval_digest_for_llm(..., intent_only_mode=)` — digest에서 루브릭 섹션 분기.
  - `TURN_EVAL_PROMPT_VARIANT` 허용값 검증: `legacy` | `joint` | `intent_only`.
  - resume 시 `intent_only_mode` digest 반영; 템플릿은 config 또는 `turn_eval_intent_only_prompt.txt` 폴백.
- **`code/utils/sync_turn_eval_to_config.py`**: `turn_eval_intent_only_prompt`를 `config4all.json`에 반영.

## Colab 노트북 `Jupyter_Colab/P_p_Qwen.ipynb`

- `Optimized/*/te_*` glob 수정: `*/*/te_*` → `*/te_*` (실제 경로 `Optimized/<날짜>/te_*`와 일치).
- Turn_eval subprocess **stdout 버퍼** 후 로그의 `Saved under …` 파싱 → **절대 경로** 재출력.
- `TURN_EVAL_PROMPT_VARIANT`에 **`intent_only`** 분기; 기본값을 Qwen용으로 `intent_only`로 설정 (필요 시 `legacy`/`joint`로 변경).
- ×3 셀 동일 템플릿 분기 및 저장 경로 요약.

## 문서·예시

- **`run_turn_eval_mad_optimizer.py`** 모듈 docstring: `COLAB_OLLAMA_NUM_CTX`, `intent_only` variant 설명.
- **`docs/COLAB_DRIVE_QWEN_TURN_EVAL_GEMINI_MAD.md`**: §4.1 `num_ctx` 권장.
- **`.env.example`**: Colab Ollama `num_ctx` 주석 (PowerShell/로컬에서 반영됨).

## 기타

- **`.gitignore`**: `.tmp/`, `**/.tmp/` (이전 세션); 당일 추가로 Ollama 서버 로그 패턴 — `structure_changes.md` 및 루트 `.gitignore` 참고.
