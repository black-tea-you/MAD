# Multi-Agents-Debate (MAD)

[Multi-Agent Debate (MAD)](https://github.com/Skytliang/Multi-Agents-Debate)를 기반으로, **프롬프트·평가기(Turn_eval)를 오프라인에서 검증·튜닝**하는 저장소입니다.  
찬반 토론(MAD)과 메타 프롬프트 최적화(CAMEL 계열)를 묶어, **의도 분류·루브릭 채점·대화 요약** 파이프라인을 반복 실험할 수 있습니다.

원 논문/데모(번역·CounterintuitiveQA 등) 코드는 유지되어 있고, 현재 개발의 중심은 **멀티턴 벤치(`data/NEW_MT_BENCH/`) + LangGraph Turn_eval** 입니다.

---

## 빠른 시작

**요구 사항:** Python ≥ 3.13, [uv](https://docs.astral.sh/uv/)

```bash
git clone https://github.com/black-tea-you/MAD.git
cd MAD
uv sync
cp .env.example .env   # API 키·모델 설정
```

Gemini 예시 (`.env`):

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=...
GEMINI_MODEL=gemini-2.5-flash
GEMINI_META_OPTIMIZER_MODEL=gemini-2.5-pro
```

**LangGraph Turn_eval** (권장, MT JSONL 필수):

```powershell
# PowerShell — repo root
$env:TURN_EVAL_MT_JSONL = "data/NEW_MT_BENCH/high_data.jsonl"
$env:TURN_EVAL_SAMPLE_SIZE = "5"
$env:TURN_EVAL_MT_SAMPLE_MODE = "sequential"
$env:TURN_EVAL_REPEAT = "3"
$env:TURN_EVAL_TEST_NAME = "high_r3_gemini"
$env:TURN_EVAL_SKIP_MAD_CAMEL = "1"
uv run python run_turn_eval_langgraph.py
```

산출물: `Optimized/YYYY-MM-DD/te_HHMMSS(_tag)(_rN)/`, repeat 시 `te_batch_*` + `consistency_rubrics_only.json`.

**MAD + CAMEL만 이어서** (평가는 이미 끝난 폴더):

```powershell
$env:TURN_EVAL_RESUME_FROM = "Optimized\2026-04-19\te_024203_low_r3_gemini_low_data_r1"
$env:TURN_EVAL_PROMPT_VARIANT = "legacy"
uv run python run_turn_eval_mad_optimizer.py
```

---

## 루트 엔트리포인트

| 파일 | 역할 |
|------|------|
| [`run_turn_eval_langgraph.py`](run_turn_eval_langgraph.py) | **현행 Turn_eval.** Node1 의도 → Node2 루브릭 → Node3 갱신 요약. `TURN_EVAL_MT_JSONL` 필수, 최대 5동시 실행, repeat·consistency 배치 지원. |
| [`run_turn_eval_mad_optimizer.py`](run_turn_eval_mad_optimizer.py) | **레거시 통합.** 단일 호출 Turn_eval(joint/legacy/intent_only) + (옵션) MAD 토론 + CAMEL 메타 옵티마이저. `TURN_EVAL_RESUME_FROM`으로 MAD/CAMEL만 재개. |
| [`run_baseline.py`](run_baseline.py) | MAD `Debate` 엔진·CounterintuitiveQA 베이스라인. Turn_eval의 토론 단계가 여기 `Debate`를 사용. |
| [`run_batch_eval_optimizer.py`](run_batch_eval_optimizer.py) | 의도 분류기 배치 평가 + 실패 케이스 기반 프롬프트 배치 최적화. |
| [`run_meta_optimizer.py`](run_meta_optimizer.py) | 단일 노드(N4 등) MAD 스트레스 테스트 + 메타 옵티마이저 프로토타입. |
| [`run_reoptimization.py`](run_reoptimization.py) | `Optimized/.../failures.json` 기준 2차 재최적화. |
| [`interactive.py`](interactive.py) | MAD 대화형 데모. |
| [`main.py`](main.py) | 패키지 플레이스홀더 (실행 파이프라인 아님). |

보조 스크립트(분석·리포트·데이터 전처리)는 [`scripts/README.md`](scripts/README.md) 참고.

---

## LangGraph Turn_eval 흐름

```text
prepare_turn → classify_intent → evaluate_turn → summarize_previous
                                                        ↓
                                              (다음 턴 → prepare | finalize → END)
```

| 구성 | 경로 |
|------|------|
| 그래프·노드 | [`code/graph/`](code/graph/) — `graph_builder.py`, `nodes.py`, `batch_runner.py` |
| 프롬프트 YAML | [`code/graph/prompt/`](code/graph/prompt/) — `n1_intent_classifier`, `n2_rubric_eval`, `n3_summarizer` |
| 검증 | [`code/utils/turn_eval_validator.py`](code/utils/turn_eval_validator.py) |

Node3 요약은 **턴 누적이 아니라 갱신 요약 1블록**(`human:` / `ai:`) 형식이며, 기술 스택·요구사항·구현 핵심·구체적 후속 질문을 남기도록 프롬프트가 정의되어 있습니다.

주요 환경 변수는 [`docs/TURN_EVAL_LANGGRAPH.md`](docs/TURN_EVAL_LANGGRAPH.md) 표를 따릅니다.

---

## 디렉터리 개요

```text
Multi-Agents-Debate/
├── code/
│   ├── graph/              # LangGraph Turn_eval
│   ├── utils/              # Agent, validator, config4all.json, 옵티마이저
│   └── debate4tran.py      # 번역 태스크 (레거시)
├── data/
│   ├── NEW_MT_BENCH/       # high / mid / low 멀티턴 JSONL
│   └── dataset_conversation/
├── docs/                   # Turn_eval 실행·MAD/CAMEL·티어 밴드 등
├── scripts/                # 분석·리포트·데이터 전처리 (run_* 아님)
├── Optimized/              # 실행 산출 (gitignore 대상일 수 있음)
├── .maestro/               # AI 작업 기록·리포트·구조 가이드
├── run_turn_eval_langgraph.py
├── run_turn_eval_mad_optimizer.py
└── run_baseline.py
```

상세 트리·에이전트 규칙: [`.maestro/Project_Structure.md`](.maestro/Project_Structure.md), 통합 기획: [`.maestro/CAMEL_MAD_integration_plan.md`](.maestro/CAMEL_MAD_integration_plan.md).

---

## 문서

| 문서 | 내용 |
|------|------|
| [`docs/TURN_EVAL_LANGGRAPH.md`](docs/TURN_EVAL_LANGGRAPH.md) | LangGraph 실행·환경변수·출력 경로 |
| [`docs/TURN_EVAL_LANGGRAPH_STATE.md`](docs/TURN_EVAL_LANGGRAPH_STATE.md) | State·노드별 입출력 |
| [`docs/TURN_EVAL_RUN_MODES_GUIDE.md`](docs/TURN_EVAL_RUN_MODES_GUIDE.md) | 레거시 실행 모드·산출물 설명 |
| [`docs/TURN_EVAL_MAD_CAMEL_PROMPTS.md`](docs/TURN_EVAL_MAD_CAMEL_PROMPTS.md) | MAD/CAMEL 프롬프트·재개 절차 |
| [`docs/TURN_EVAL_SCORE_TIER_BANDS.md`](docs/TURN_EVAL_SCORE_TIER_BANDS.md) | 루브릭 점수 ↔ high/mid/low |
| [`docs/COLAB_DRIVE_QWEN_TURN_EVAL_GEMINI_MAD.md`](docs/COLAB_DRIVE_QWEN_TURN_EVAL_GEMINI_MAD.md) | Colab·Gemini·Ollama 설정 |

분석 리포트 예: [`.maestro/reports/`](.maestro/reports/) (날짜별 루브릭 repeat=3 비교 등).

---

## 데이터 준비 (레거시 단일 JSON 경로)

멀티턴 JSONL만 쓸 때는 생략 가능합니다.

```bash
uv run python scripts/data/dataset_conversation/merge_intent_datasets.py
uv run python code/utils/sync_turn_eval_to_config.py
```

---

## 라이선스

원 MAD 코드는 GPL-3.0 ([`LICENSE`](LICENSE)). 이 저장소의 추가 파이프라인·데이터·문서는 동일 레포 정책을 따릅니다.

---

## 참고

- 업스트림 MAD: [Skytliang/Multi-Agents-Debate](https://github.com/Skytliang/Multi-Agents-Debate)
- 이 포크/작업 원격: `https://github.com/black-tea-you/MAD.git`
