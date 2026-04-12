# Structure Changes - 2026-04-09

## 1. 최적화 결과 관리 폴더 신설
- **`Optimized/`**: 노드별 최적화 실행 결과가 저장되는 최상위 디렉토리 생성.
  - 하위 폴더 구조: `<노드명>_<실행유형>_<타임스탬프>/` (예: `N4_intent_classifier_Reoptimized_20260409_235306/`)
  - 저장 데이터: 전체 평가 결과(`eval_results.json`), 실패 전용 데이터(`failures.json`), CAMEL 수정 프롬프트(`optimized_prompt.json`).

## 2. 데이터셋 정형화 완료
- **`data/dataset_conversation/`**: 
  - 기존 6개 카테고리의 TXT 파일들을 모두 정제된 `.json` 파일로 변환 완료.
  - `HARD_SET.json`을 포함하여 총 135개의 정형화된 JSON 데이터셋(text, intent) 구축 완료.

## 3. 유효성 검증 스크립트 위치
- 프로젝트 루트(`/`)에 실행 및 최적화 통합 스크립트(`run_batch_eval_optimizer.py`, `run_reoptimization.py`) 배치.
