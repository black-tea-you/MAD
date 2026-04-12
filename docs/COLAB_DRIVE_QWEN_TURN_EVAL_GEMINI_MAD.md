# Colab + Google Drive Desktop, Turn_eval(Qwen) / MAD·CAMEL(Gemini) 분리 실행

로컬 PC에서 **Google Drive Desktop**으로 레포 폴더를 동기화한 뒤, **Google Colab**에서 동일 경로(마운트된 Drive)를 사용해 작업하는 절차와, **Turn_eval만 로컬 Qwen**, **MAD·CAMEL은 Gemini**로 두는 방법을 정리합니다.

---

## 1. 폴더·동기화 전제

- PC에 `Multi-Agents-Debate`를 **Drive와 동기화되는 폴더** 안에 둡니다 (예: `G:\내 드라이브\...\Multi-Agents-Debate`).
- Colab에서는 **드라이브 마운트** 후 위와 동일한 상대 경로로 `cd` 합니다.

```python
from google.colab import drive
drive.mount("/content/drive")
# 예: 동기화 경로에 맞게 수정
%cd "/content/drive/MyDrive/.../Multi-Agents-Debate"
```

- 노트북에서 `run_turn_eval_mad_optimizer.py` 등을 실행하면, 결과(`Optimized/` 등)도 Drive에 쌓여 로컬과 자동 동기화됩니다. (동기화 지연·충돌은 PC/Colab 동시 편집 시 주의.)

---

## 2. `.env`를 Drive에 그대로 두는 것과 보안

### 리스크

| 항목 | 설명 |
|------|------|
| **Google 계정 노출** | Drive에 올린 파일은 해당 Google 계정에 귀속됩니다. 계정이 탈취되면 `.env`도 함께 노출됩니다. |
| **공유·링크** | 폴더/파일을 “링크가 있는 사용자” 등으로 공유하면 API 키가 유출될 수 있습니다. |
| **Git** | `.env`는 **반드시 `.gitignore`에 포함**되어 있어야 하며, 원격 저장소에 올리지 않습니다. (Drive 동기화 ≠ Git 푸시이지만, 실수로 커밋하는 사고가 가장 흔합니다.) |
| **협업** | 동기화 폴더를 팀원과 공유하면 `.env`가 그대로 보일 수 있습니다. |

### 권장 완화

1. **Drive에서 해당 레포 상위 폴더는 비공개**로 두고, 불필요한 공유를 켜지 않습니다.
2. **Gemini/OpenAI 키는 주기적으로 로테이션**하고, 유출 의심 시 즉시 폐기합니다.
3. Colab만 쓸 때는 **Colab Secrets**(🔑)에 키를 넣고, 노트북 시작 시 `os.environ[...] = userdata.get(...)`로 주입하는 방식이 `.env` 파일 자체를 Drive에 안 두는 대안입니다. (운영 편의 vs 노출 면적 축소 트레이드오프.)
4. **Qwen은 Colab 로컬 HTTP(`127.0.0.1`)만 쓰면 API 키가 필요 없습니다.** Gemini만 Secrets/`.env`로 관리해도 됩니다.

**요약:** Drive + Desktop 동기화만으로 “절대 안전”은 아니지만, **비공개 Drive + Git에 `.env` 미커밋 + 공유 금지**면 많은 팀에서 허용하는 수준입니다. 더 민감하면 Secrets 전용으로 키를 분리하세요.

---

## 3. Turn_eval만 Qwen, MAD·CAMEL은 Gemini — 현재 코드에서의 가능한 방법

`code/utils/agent.py`의 `_build_client()`는 **`LLM_PROVIDER` 하나**만 사용합니다.  
그래서 **한 번의 `run_turn_eval_mad_optimizer.py` 실행 안에서** “Turn_eval만 Colab Qwen, 동일 프로세스에서 MAD만 Gemini”는 **지원되지 않습니다.**

대신 아래 **2단계**로 동일 결과에 가깝게 나눌 수 있습니다.

### 1단계 — Colab (GPU + 로컬 Qwen)

- Colab에서 vLLM/Ollama 등으로 **OpenAI 호환 서버**를 띄우고 `http://127.0.0.1:8000/v1` 같이 **루프백**만 사용 (ngrok 불필요).
- `.env` 예:

```env
LLM_PROVIDER=colab
COLAB_ENDPOINT=http://127.0.0.1:8000/v1
COLAB_API_KEY=none
COLAB_MODEL=Qwen/실제-서빙-모델-이름
TURN_EVAL_SKIP_MAD_CAMEL=1
# 필요 시: TURN_EVAL_MT_JSONL=..., TURN_EVAL_SAMPLE_SIZE=...
```

- `GEMINI_MODEL`을 비우면 `eval_model`은 `COLAB_MODEL`을 따릅니다 (`run_turn_eval_mad_optimizer.py`).

실행:

```bash
uv run python run_turn_eval_mad_optimizer.py
```

산출물: `Optimized/YYYY-MM-DD/te_HHMMSS/` 아래 `turn_eval_runs.json`, `structural_summary.json` 등 **MAD·CAMEL 이전까지** 저장.

### 2단계 — Gemini가 붙는 환경 (로컬 PC 또는 Colab에서 Gemini 키 사용)

동기화된 폴더에서 **같은 출력 디렉터리**를 가리키며 재개:

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=...
GEMINI_ENDPOINT=https://generativelanguage.googleapis.com/v1beta/openai/
GEMINI_MODEL=gemini-2.5-flash
GEMINI_META_OPTIMIZER_MODEL=gemini-2.5-pro
TURN_EVAL_RESUME_FROM=Optimized/YYYY-MM-DD/te_HHMMSS
```

실행:

```bash
uv run python run_turn_eval_mad_optimizer.py
```

`TURN_EVAL_RESUME_FROM`가 설정되면 **Turn_eval은 다시 돌리지 않고**, 해당 폴더에 **MAD 토론 + CAMEL 메타 옵티마이저**만 이어서 기록합니다 (`run_turn_eval_mad_optimizer.py` 상단 주석 및 `run_mad_camel_resume` 참고).

### 정리

| 단계 | 실행 환경 | 모델 |
|------|-----------|------|
| 1 | Colab + Drive 경로 | Qwen (로컬 OpenAI 호환) |
| 2 | Gemini API 사용 가능한 머신 | Gemini (토론 + 메타) |

한 세션·한 프로세스에서만 자동화하려면 향후 `LLM_PROVIDER`를 역할별로 나누는 코드 변경이 필요합니다.

---

## 4. Colab 노트북에서의 최소 셀 구성 (참고)

1. Drive 마운트, `%cd`로 레포 루트.
2. `uv sync` 또는 `pip install -e .` 등 의존성 설치.
3. Qwen 서버를 **백그라운드**로 기동 (`nohup` 등) 후 포트가 열릴 때까지 대기.
4. 1단계 `.env` 또는 `os.environ` 설정 후 `run_turn_eval_mad_optimizer.py` 실행.
5. (선택) 2단계는 PC에서 `.env`를 Gemini로 바꾼 뒤 `TURN_EVAL_RESUME_FROM`으로 재실행.

### 4.1 Ollama 컨텍스트 (`num_ctx`) — Turn_eval+MT 시 권장

`turn_eval_prompt.txt`는 길고, MT 벤치는 이전 턴에 코드 블록이 붙어 **입력 토큰이 수천~만 단위**로 늘 수 있습니다. Ollama는 GPU VRAM에 따라 **기본 `num_ctx`가 4096 근처**로 잡히는 경우가 많아, 컨텍스트 밖이 잘리거나 **빈 assistant 응답** → `json_parse_error: Expecting value: line 1 column 1` 로 이어질 수 있습니다.

레포의 `code/utils/agent.py`는 **`LLM_PROVIDER=colab`일 때** 환경변수로 Ollama에 매 요청 `options.num_ctx`를 넘깁니다.

- `COLAB_OLLAMA_NUM_CTX` 또는 별칭 `OLLAMA_NUM_CTX` — 정수, 권장 **16384~32768** (VRAM 여유에 맞게 조절).
- Colab 노트북 `Jupyter_Colab/P_p_end.ipynb`의 Turn_eval 셀에서 `env["COLAB_OLLAMA_NUM_CTX"] = "32768"` 형태로 설정하면 됩니다.

대안으로 Ollama [Modelfile](https://docs.ollama.com/api/openai-compatibility)의 `PARAMETER num_ctx …` 로 별도 태그 모델을 만들어도 됩니다.

---

## 5. 관련 파일

- LLM 클라이언트: `code/utils/agent.py`
- Turn_eval 파이프라인·재개: `run_turn_eval_mad_optimizer.py`
- 환경 변수 예시: `.env.example`
