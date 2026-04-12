# Code Changes - 2026-04-09

## 1. 데이터 전처리 유틸리티
- **[NEW] `data/dataset_conversation/convert_json.py`**: 기존 TXT 형태의 의도 분류 예시(CREATION, DEBUGGING 등)를 `HARD_SET.json`과 동일한 JSON 형식을 갖추도록 파싱하는 스크립트 작성.
- **[NEW] `data/dataset_conversation/remove_fields.py`**: AI 평가에 불필요한 `reason`, `confusion` 필드를 제거하고 `text`, `intent` 필드만 남기는 정리 스크립트 작성.

## 2. CAMEL 배치 최적화 시스템
- **[NEW] `code/utils/batch_optimizer.py`**: `BatchPromptOptimizerAgent` 클래스 구현.
  - 배치 단위로 발생한 실패 사례(`failures.json`)를 분석하여 시스템 프롬프트를 개선함.
  - JSON 파싱 신뢰성을 높이기 위해 텍스트 태그(`### ANALYSIS`, `### OPTIMIZED_PROMPT`) 기반 추출 로직 적용.
- **[NEW] `run_batch_eval_optimizer.py`**: 전체 데이터셋(135개)을 실행하고 정확도를 측정하며, 오류 사례를 수집하여 최적화까지 연결하는 메인 파이프라인.
- **[NEW] `run_reoptimization.py`**: 이미 완료된 평가 결과의 실패 사례만을 사용하여 프롬프트 최적화 작업만 다시 수행할 수 있는 경량 스크립트.

## 3. 프롬프트 업데이트
- **`code/utils/config4all.json`**: 
  - N4 노드용 `intent_classifier_prompt` 기준안 추가.
  - 명시적 규칙(Strict Rules)과 우선순위(Priority Order: DEBUGGING > REFINEMENT > CREATION > ...)를 도입하여 정밀도 향상.

## 4. 의존성 관리
- `pyproject.toml`에 `python-dotenv` 패키지 추가 (`uv add` 사용).
