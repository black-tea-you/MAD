# 구조·경로 변경 (2026-04-13)

## 신규 파일

| 경로 | 설명 |
|------|------|
| `code/utils/turn_eval_intent_only_prompt.txt` | intent-only Turn_eval용 짧은 시스템 템플릿 |
| `.maestro/reports/2026-04-13/code_changes.md` | 당일 코드 변경 요약 |
| `.maestro/reports/2026-04-13/plan_changes.md` | 당일 계획·방향 |
| `.maestro/reports/2026-04-13/structure_changes.md` | 본 파일 |

## 수정된 주요 파일

- `code/utils/agent.py`
- `code/utils/turn_eval_validator.py`
- `code/utils/sync_turn_eval_to_config.py`
- `code/utils/config4all.json` (sync 실행으로 `turn_eval_intent_only_prompt` 키 추가)
- `run_turn_eval_mad_optimizer.py`
- `Jupyter_Colab/P_p_Qwen.ipynb`
- `docs/COLAB_DRIVE_QWEN_TURN_EVAL_GEMINI_MAD.md`
- `.env.example`
- `.gitignore`

## 산출물 경로 (기존 규칙 유지)

- Turn_eval 실행 결과: `Optimized/YYYY-MM-DD/te_HHMMSS/` (및 repeat 시 `te_*_rN`, `te_batch_*`).

## .gitignore (당일 보강)

- **Ollama**: Colab/로컬에서 `ollama serve` 리다이렉트로 생기는 로그 — `ollama_server.log`, `ollama*.log` 패턴 추가 (루트 `.gitignore` 참고).
