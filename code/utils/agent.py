import os
import backoff
import time
import random
from openai import OpenAI, RateLimitError, APIError, APIConnectionError
from .openai_utils import OutOfQuotaException, AccessTerminatedException
from .openai_utils import num_tokens_from_string, get_max_context_tokens


def _colab_ollama_num_ctx() -> int | None:
    """
    Ollama OpenAI 호환 /v1/chat/completions 에 options.num_ctx 를 넘길 때 사용.
    LLM_PROVIDER=colab 일 때만 적용. 미설정이면 None (Ollama 기본값).
    """
    if os.getenv("LLM_PROVIDER", "openai").lower() != "colab":
        return None
    for key in ("COLAB_OLLAMA_NUM_CTX", "OLLAMA_NUM_CTX"):
        raw = (os.getenv(key) or "").strip()
        if not raw:
            continue
        try:
            n = int(raw)
        except ValueError:
            continue
        if n >= 512:
            return n
    return None


def _build_client(api_key: str = None) -> OpenAI:
    """
    환경변수 기반으로 LLM 클라이언트를 생성합니다.
    LLM_PROVIDER: "gemini" | "openai" | "colab"
    """
    provider = os.getenv("LLM_PROVIDER", "openai").lower()

    if provider == "gemini":
        return OpenAI(
            api_key=api_key or os.getenv("GEMINI_API_KEY"),
            base_url=os.getenv("GEMINI_ENDPOINT",
                               "https://generativelanguage.googleapis.com/v1beta/openai/"),
        )
    elif provider == "colab":
        return OpenAI(
            api_key=api_key or os.getenv("COLAB_API_KEY", "none"),
            base_url=os.getenv("COLAB_ENDPOINT"),
        )
    else:  # openai (기본)
        return OpenAI(
            api_key=api_key or os.getenv("OPENAI_API_KEY"),
        )


class Agent:
    def __init__(self, model_name: str, name: str, temperature: float, sleep_time: float = 0) -> None:
        """Create an agent

        Args:
            model_name(str): model name
            name (str): name of this agent
            temperature (float): higher values make the output more random
            sleep_time (float): sleep because of rate limits
        """
        self.model_name = model_name
        self.name = name
        self.temperature = temperature
        self.memory_lst = []
        self.sleep_time = sleep_time

    @backoff.on_exception(
        backoff.expo,
        (RateLimitError, APIError, APIConnectionError),
        max_tries=20
    )
    def query(self, messages: "list[dict]", max_tokens: int, api_key: str, temperature: float) -> str:
        """make a query

        Args:
            messages (list[dict]): chat history in openai format
            max_tokens (int): max token in api call
            api_key (str): api key (None이면 환경변수 사용)
            temperature (float): sampling temperature

        Returns:
            str: the return msg
        """
        time.sleep(self.sleep_time)

        # 출력 상한 (긴 토론/평가 응답이 중간에 끊기지 않도록 여유)
        cap = int(os.getenv("AGENT_MAX_OUTPUT_TOKENS", "16384"))
        if max_tokens > 0:
            safe_max_tokens = min(max_tokens, cap)
        else:
            safe_max_tokens = min(2048, cap)

        client = _build_client(api_key)
        create_kwargs: dict = {
            "model": self.model_name,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": safe_max_tokens,
        }
        nctx = _colab_ollama_num_ctx()
        if nctx is not None:
            create_kwargs["extra_body"] = {"options": {"num_ctx": nctx}}
        response = client.chat.completions.create(**create_kwargs)
        content = response.choices[0].message.content
        return content if content is not None else ""

    def set_meta_prompt(self, meta_prompt: str):
        """Set the meta_prompt"""
        self.memory_lst.append({"role": "system", "content": f"{meta_prompt}"})

    def add_event(self, event: str):
        """Add a new event in the memory"""
        self.memory_lst.append({"role": "user", "content": f"{event}"})

    def add_memory(self, memory: str):
        """Monologue in the memory"""
        self.memory_lst.append({"role": "assistant", "content": f"{memory}"})
        print(f"----- {self.name} -----\n{memory}\n")

    def ask(self, temperature: float = None):
        """Query for answer"""
        num_context_token = sum([
            num_tokens_from_string(m["content"], self.model_name)
            for m in self.memory_lst
        ])
        max_ctx = get_max_context_tokens(self.model_name)
        nctx = _colab_ollama_num_ctx()
        if nctx is not None:
            max_ctx = nctx
        remaining = max_ctx - num_context_token
        cap_out = int(os.getenv("AGENT_MAX_OUTPUT_TOKENS", "16384"))
        if remaining <= 0:
            max_token = int(os.getenv("AGENT_MIN_OUTPUT_TOKENS", "1024"))
        else:
            max_token = min(remaining, cap_out)
        return self.query(
            self.memory_lst,
            max_token,
            api_key=getattr(self, 'openai_api_key', None),
            temperature=temperature if temperature is not None else self.temperature
        )
