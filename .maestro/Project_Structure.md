# 📂 Multi-Agents-Debate 프로젝트 구조 가이드

> **AI 에이전트를 위한 안내서 (System Guideline)**: 
> 새로운 AI 어시스턴트가 프로젝트에 처음 접속했을 때, 전체적인 구조와 흐름을 빠르게 파악할 수 있도록 작성된 프로젝트 트리 개요입니다.

본 레포지토리는 "Multi-Agent Debate (MAD)" 역량을 바탕으로, LLM 기반 에이전트의 자체 최적화(CAMEL 기법 인용)를 결합하여 **시스템 프롬프트(특히 N4, N7 시스템 프롬프트)를 배틀 테스트 및 오프라인-튜닝**하는 파이프라인을 구축 중인 프로젝트입니다.

---

## 🌲 디렉토리 구조 (Directory Structure)

```text
Multi-Agents-Debate/
├── .maestro/               # 🤖 AI 어시스턴트 메타-컨텍스트(기록/계획) 관리
│   ├── Agent/              # AI 행동 규칙 정의 문서 (Agent_Rule.md 등)
│   ├── reports/            # 작업 내역, 날짜별 변경점 (plan_changes.md 등)
│   │   ├── 2026-04-12/turn_eval_validation_set_min_spec.md  # Turn_eval 검증 세트 최소 스펙 (docs와 동기)
│   │   ├── 2026-04-12/turn_eval_score_tier_bands.md          # 루브릭 1–5점 ↔ high/mid/low 대역 (docs와 동기)
│   │   └── 2026-04-16/code_changes.md                       # LangGraph Turn_eval 파이프라인 도입 (docs/TURN_EVAL_LANGGRAPH.md)
│   ├── CAMEL_MAD_integration_plan.md # CAMEL+MAD 통합 아키텍처 상세 기획서 (핵심!)
│   ├── TODO_NextSteps.md   # [실행 대기중] 앞으로 해결해야 할 작업 보드
│   └── Project_Structure.md # (현재 파일)
│
├── code/                   # 🧠 MAD 프레임워크 백엔드 코드
│   ├── graph/              # LangGraph 기반 Turn_eval (MT JSONL 전용, run_turn_eval_langgraph.py)
│   │   ├── state.py        # TurnEvalState TypedDict
│   │   ├── prompts.py      # 노드별 짧은 프롬프트 (의도 / 루브릭 / 증분 요약)
│   │   ├── nodes.py        # prepare → classify → rubric → summarize 루프
│   │   ├── graph_builder.py
│   │   └── batch_runner.py # 동시 실행 (최대 5 그래프)
│   ├── utils/
│   │   ├── agent.py        # LLM(OpenAI/Gemini/Colab API) 모델 직접 호출부
│   │   ├── config4all.json # 에이전트들의 시스템 프롬프트 및 전역 세팅 (튜닝 타겟)
│   │   └── ...             # turn_eval_validator.py, prompt_optimizer.py 등
│   └── (기타 core 로직 파일들)
│
├── data/                   # 📊 데이터셋 및 모델 토론(Debate) 결과 저장소
│   └── dataset_conversation/ # 사용자 의도(Intent) 분류를 위해 수제작 중인 테스트셋 
│       └── (CREATION, DEBUGGING, REFINEMENT, EXPLORATION, SETTING 등)
│
├── scripts/                # 🛠️ 보조 유틸 (엔트리포인트 run_*.py는 루트 유지)
│   ├── README.md           # 스크립트 목록·실행 예시
│   ├── turn_eval/          # Turn_eval 산출 분석·리포트·structural_summary 백필
│   └── data/               # 데이터셋 다운로드·dataset_conversation 전처리
│       ├── dataset_download.py
│       └── dataset_conversation/  # merge / convert_json / remove_fields
│
├── (Root Files)
│   ├── interactive.py        # 인터랙티브 방식으로 에이전트 토론을 테스트하는 파일
│   ├── run_turn_eval_mad_optimizer.py  # Turn_eval + (옵션) MAD/CAMEL — 레거시 단일 호출 파이프라인
│   ├── run_turn_eval_langgraph.py      # Turn_eval — LangGraph (MT JSONL 필수, 동시 실행)
│   ├── run_meta_optimizer.py # 본격적인 메타-프롬프트(Meta-prompt) 최적화 배치 스크립트
│   ├── run_baseline.py       # 기준 모델 평가 스크립트
│   ├── pyproject.toml        # 최신 uv 기반 패키지/의존성 통합 관리 파일 (*중요*)
│   ├── uv.lock               # 패키지 버전 잠금 파일
│   ├── requirements.txt      # (레거시) 기존 패키지 목록
│   └── .env.example          # 필수 API 환경 변수 키 목록
```

---

## 📝 넥스트 AI를 위한 중요 규칙 (Critical Rules for the Next AI)

1. **사전 지식 습득 의무**: 새로운 태스크를 요구받으면, 반드시 `.maestro/CAMEL_MAD_integration_plan.md` 파일과 `.maestro/TODO_NextSteps.md`를 우선으로 `view_file` 도구를 사용해 읽고 전체 진척 상황을 싱크(Sync) 맞추세요.
2. **uv 기반 가상환경**: 파이썬 패키지를 추가하거나 설치할 일이 있다면 `pip install` 대신 `uv add` 및 `uv sync`를 사용하도록 구조화되어 있습니다 (`pyproject.toml` 기반).
3. **아키텍처 스탠스**: 단순히 코드를 평가하는 것(Re-evaluation)에 그치고 않고, 평가 노드(가점/감점 판독기)들의 **시스템 프롬프트가 과연 얼마나 논리적인지를 토론 시켜 스스로 검증 및 강화(Meta-Prompt Optimization)**하는 것이 최근 프로젝트의 가장 핵심적인 전환 방향입니다.
4. **Turn_eval 실행 경로**: 레거시는 `run_turn_eval_mad_optimizer.py`(joint/legacy/intent_only), LangGraph 분리 파이프라인은 `run_turn_eval_langgraph.py` + `code/graph/` — 상세는 **`docs/TURN_EVAL_LANGGRAPH.md`** 참고.
