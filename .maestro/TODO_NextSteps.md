# 🚀 Next Steps (다음 진행할 작업)

> 작성일: 2026-04-09
> 관련 작업: 한국어 코딩 데이터셋 라벨링 및 MAD 평가 파이프라인 도입

**변경 기록 (2026-04-16):**
- LangGraph Turn_eval 파이프라인 도입 (`code/graph/`, `run_turn_eval_langgraph.py`). 실행·환경변수·출력은 **`docs/TURN_EVAL_LANGGRAPH.md`** 참고. 메타 기록은 `.maestro/reports/2026-04-16/` (`code_changes.md`, `structure_changes.md`, `plan_changes.md`).

**변경 기록 (2026-04-10):**
- Turn_eval `tier_gold` / `rubric_breakdown_gold` / MAD·CAMEL 티어 논의:  
  `.maestro/reports/2026-04-10/turn_eval_tier_rubric_gold_mad_camel.md`
- Optimized 출력 경로(`Optimized/YYYY-MM-DD/te_*`):  
  `.maestro/reports/2026-04-10/optimized_output_layout_te_paths.md`
- **다음 세션 온보딩:** `.maestro/reports/2026-04-10/SESSION_HANDOFF.md`
- mid 벤치 루브릭 골드(2~4 맞춤 보류, 실행 후 수동 비교 선호): `.maestro/reports/2026-04-12/turn_eval_mid_rubric_gold_preference.md`

## 1. 평가용 데이터셋(Ko-CodeAlpaca) 소스 스크립트 수정
- **상태**: 보류 중 (DatasetNotFoundError 발생)
- **할 일**: `scripts/data/dataset_download.py` 파일 내 다운로드 타겟 데이터셋 교체
- **해결 방향**: 존재하지 않는 `NomaDamas/Ko-CodeAlpaca` 대신 `CarrotAI/ko-code-alpaca-QA`나 `beomi/KoAlpaca-v1.1a` 등 접근 가능한 다른 유효 한국어 코딩/QA 데이터셋으로 소스 코드를 변경하여 50개 샘플을 온전히 추출합니다.

## 2. 사용자 의도(Intent) 데이터셋 구축 완료
- **상태**: 진행 중 (`data/dataset_conversation/` 에 카테고리별 자료 생성됨)
- **할 일**: 
  - 생성된 6가지 의도(`CREATION`, `REFINEMENT`, `DEBUGGING`, `EXPLORATION`, `SETTING`, `FOLLOW_UP`) 및 예외 케이스(`HARD_SET.json`) 정리.
  - 이를 추출한 50개 샘플 데이터(`intent_types`, `confidence`, `reasoning` 컬럼)를 채우는 기준표 및 테스트셋으로 확립.

## 3. 메타 프롬프트 최적화 (N4 / N7) 파이프라인 연동
- **할 일**: 구축한 라벨링 정답셋(Ground Truth)을 MAD 프레임워크(CAMEL 기반 최적화 체계)의 평가 기준으로 사용.
- **해결 방향**: 앞서 협의된 "N4, N7 시스템 프롬프트 오프라인/배치 튜닝"에서 시스템이 의도를 얼마나 정확히 파악하는지(Confidence, Reasoning 포함) 테스트하고, 이를 바탕으로 에이전트 간 토론에 활용될 시스템 프롬프트를 단단하게 만듭니다.
