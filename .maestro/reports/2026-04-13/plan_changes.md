# 계획·방향 정리 (2026-04-13)

## 의사결정

- **가성비**: 전체 Turn_eval(루브릭)은 Gemini 등 상위 모델이 유리. **Qwen(소형)** 은 `TURN_EVAL_PROMPT_VARIANT=intent_only`로 **의도 분류만** 수행하고, 벤치 **골드 `intent`** 와 `predicted_intent` 일치율(`intent_gold_match`, `intent_match`)로 검증.
- **긴 시스템 프롬프트 이슈**: Turn_eval 전체 템플릿 + MT 컨텍스트는 `num_ctx` 부족 시 빈 응답·JSON 파싱 실패로 이어질 수 있음 → `COLAB_OLLAMA_NUM_CTX`/`OLLAMA_NUM_CTX` 및 `MT_MSG_MAX_CHARS` 조절 병행.

## 이후에 할 수 있는 일 (참고)

- 동일 벤치에 대해 **joint + Gemini** vs **intent_only + Qwen** 의도 일치율을 표로 비교.
- 의도 전용 프롬프트(`turn_eval_intent_only_prompt.txt`) 문구를 벤치 오류 패턴(SETTING vs CREATION 등)에 맞춰 미세 조정.
- `TODO_NextSteps.md` 본문 날짜·항목 갱신은 별도 작업으로 분리 가능.
