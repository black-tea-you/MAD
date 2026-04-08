# CAMEL + MAD 통합 구현 계획

> 작성일: 2026-04-08  
> 상태: 📋 계획 확정, 구현 대기 중

---

## 목표

기존 MAD(Multi-Agent Debate) 파이프라인에 CAMEL 논문의 3가지 핵심 기법을 통합하여,  
**문제 도메인에 맞춰 시스템 프롬프트가 스스로 진화하는 평가 환경** 구축.

---

## 환경 설정 (확정 사항)

### API 연결 방식
- `.env` 파일 + `python-dotenv` 사용
- API 키는 절대 하드코딩 금지 → `.gitignore`에 `.env` 등록
- **지원 프로바이더:**
  - `gemini` : Google Gemini API (OpenAI-compatible 엔드포인트 `/v1beta/openai/`)
  - `colab`  : Colab에서 vLLM/Ollama 실행 후 ngrok 터널링
  - `openai` : 기존 OpenAI API (레거시)

```
# .env 구조
GEMINI_API_KEY=...
GEMINI_ENDPOINT=https://generativelanguage.googleapis.com/v1beta/openai/

COLAB_ENDPOINT=https://xxxx.ngrok-free.app/v1
COLAB_API_KEY=none

LLM_PROVIDER=gemini   # "gemini" | "colab" | "openai" 중 선택
```

- Colab 시크릿: 좌측 🔑 Secrets 패널에 동일 키 이름 등록 후 `userdata.get('KEY')` 호출

---

## CAMEL 기법 적용 계획 (3단계)

### Technique 1 — Task Specifier (동적 프롬프트 생성)

**신규 파일:** `code/utils/task_specifier.py`

- 역할: 문제가 주어지면 본격적인 토론 시작 전에 도메인을 분석
- 출력: Affirmative / Negative 에이전트에 맞는 최적화된 시스템 프롬프트를 런타임에 자동 생성
- 호출 위치: `Debate.__init__()` → `init_prompt()` 직후, `creat_agents()` 직전

```
입력 문제
    ↓
TaskSpecifierAgent (LLM 호출)
    ↓
{
  "affirmative_system_prompt": "...",
  "negative_system_prompt": "...",
  "debate_style": "aggressive | balanced | socratic",
  "domain": "translation | math | qa | reasoning"
}
    ↓
config에 덮어쓰기 → 토론 시작
```

---

### Technique 2 — Evaluation Agent (자기 개선 루프)

**신규 파일:** `code/utils/evaluator.py`

- 역할: 토론 종료 후 오답/공회전 감지 → 원인 분석 → 프롬프트 패치 → 재토론
- `max_retry` 기본값: `2` (API 비용 고려)

#### 활성화 트리거

| 상황 | 트리거 조건 |
|------|------------|
| **정답 있는 경우** (CounterintuitiveQA 등) | `predicted != ground_truth` |
| **정답 없는 경우** (오픈 토론, interactive.py) | 아래 3가지 중 하나 |
| └ 공회전 감지 | 모든 라운드에서 `"Whether there is a preference": "No"` |
| └ Judge fallback | `max_round` 초과하여 Judge 에이전트가 개입 |
| └ 정체 감지 | 라운드 간 양측 답변 텍스트 유사도 임계값 초과 (변화 없음) |

#### 출력 형식

```json
{
  "failure_mode": "no_engagement | weak_negative | loose_consensus | ...",
  "feedback": "자연어 진단 메시지",
  "prompt_patch": {
    "affirmative_system_prompt": "...",
    "negative_system_prompt": "...",
    "moderator_meta_prompt": "..."
  }
}
```

#### 루프 흐름

```
토론 실행
    ↓
성공? ──Yes──→ 종료
    ↓ No
EvaluationAgent (토론 로그 분석)
    ↓
prompt_patch 적용
    ↓
재토론 (attempt < max_retry)
    ↓
최종 종료
```

---

### Technique 3 — Batch Prompt Optimizer (OWL 스타일 메타학습)

**신규 파일:** `code/utils/prompt_optimizer.py`

- 역할: 배치 실행 결과를 누적하여 높은 정답률을 기록한 프롬프트 패턴을 다음 배치에 반영
- 보상 신호: `debate.save_file['success']` (True/False)
- 저장 위치: **데이터셋별 독립 저장** (파이프라인 설계 시 상세 결정)

```
data/
├── CommonMT/
│   └── Lexical_Ambiguity/
│       └── optimized_config.json   ← 이 서브셋 전용 최적 프롬프트
└── CounterintuitiveQA/
    └── optimized_config.json       ← 이 데이터셋 전용 최적 프롬프트
```

- 동작: 배치 종료 후 상위 K개 성공 패턴 선택 → `optimized_config.json` 저장 → 다음 배치 시 로드
- **파이프라인 설계 시 상세 설명 예정**

---

## 수정 대상 파일 정리

| 파일 | 유형 | 주요 변경 내용 |
|------|------|----------------|
| `code/utils/task_specifier.py` | 🆕 신규 | TaskSpecifierAgent 클래스 |
| `code/utils/evaluator.py` | 🆕 신규 | EvaluationAgent 클래스 |
| `code/utils/prompt_optimizer.py` | 🆕 신규 | BatchPromptOptimizer 클래스 |
| `code/utils/agent.py` | ✏️ 수정 | OpenAI API v1.0+ 마이그레이션, Gemini/Colab 엔드포인트 지원 |
| `interactive.py` | ✏️ 수정 | TaskSpecifier + EvaluationAgent 래핑 |
| `code/debate4tran.py` | ✏️ 수정 | TaskSpecifier + EvaluationAgent + BatchOptimizer 래핑 |
| `code/utils/config4all.json` | ✏️ 수정 | 신규 에이전트 프롬프트 키 추가 |
| `code/utils/config4tran.json` | ✏️ 수정 | 번역 태스크 전용 컨텍스트 키 추가 |
| `.env` | 🆕 신규 | API 키 및 엔드포인트 시크릿 관리 |
| `.env.example` | 🆕 신규 | 키 구조 참고용 템플릿 (git 추적 O) |
| `.gitignore` | ✏️ 수정 | `.env` 추가 |

---

## 진행 상태

- [x] 기존 코드 구조 분석 완료
- [x] CAMEL 통합 아키텍처 설계 완료
- [x] Open Questions 확정 (2026-04-08)
  - [x] API 방식: `.env` + Gemini/Colab endpoint
  - [x] EvaluationAgent 활성화: Moderator 판정 기반 자율 트리거
  - [x] 저장 방식: 데이터셋별 `optimized_config.json`
- [ ] 구현 시작 대기 중 (승인 후 진행)
- [ ] `agent.py` API 마이그레이션
- [ ] `task_specifier.py` 구현
- [ ] `evaluator.py` 구현
- [ ] `prompt_optimizer.py` 구현 (파이프라인 설계 후)
- [ ] `interactive.py` 래핑
- [ ] `debate4tran.py` 래핑
- [ ] config JSON 업데이트
- [ ] 통합 테스트

---

## 참고

- CAMEL 논문: [arXiv:2303.17760](https://arxiv.org/abs/2303.17760)
- MAD 논문: [arXiv:2305.19118](https://arxiv.org/abs/2305.19118)
- OWL (CAMEL 확장): [CAMEL-AI/owl](https://github.com/camel-ai/owl)
