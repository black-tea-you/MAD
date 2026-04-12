import tiktoken


# 모델별 최대 컨텍스트 토큰 수
model2max_context = {
    # OpenAI (기존)
    "gpt-4": 7900,
    "gpt-4-0314": 7900,
    "gpt-3.5-turbo-0301": 3900,
    "gpt-3.5-turbo": 3900,
    "text-davinci-003": 4096,
    "text-davinci-002": 4096,
    # Gemini (OpenAI-compatible endpoint)
    "gemini-2.5-flash": 100000,
    "gemini-2.5-pro": 100000,
    "gemini-2.0-flash": 100000,
    "gemini-2.0-flash-lite": 100000,
    "gemini-1.5-pro": 100000,
    "gemini-1.5-flash": 100000,
}


def get_max_context_tokens(model_name: str) -> int:
    """Resolve context window; avoid underestimating Gemini (tiktoken is approximate)."""
    if model_name in model2max_context:
        return model2max_context[model_name]
    if model_name.startswith("gemini-"):
        return 1_000_000
    return 131_072

class OutOfQuotaException(Exception):
    "Raised when the key exceeded the current quota"
    def __init__(self, key, cause=None):
        super().__init__(f"No quota for key: {key}")
        self.key = key
        self.cause = cause

    def __str__(self):
        if self.cause:
            return f"{super().__str__()}. Caused by {self.cause}"
        else:
            return super().__str__()

class AccessTerminatedException(Exception):
    "Raised when the key has been terminated"
    def __init__(self, key, cause=None):
        super().__init__(f"Access terminated key: {key}")
        self.key = key
        self.cause = cause

    def __str__(self):
        if self.cause:
            return f"{super().__str__()}. Caused by {self.cause}"
        else:
            return super().__str__()

def num_tokens_from_string(string: str, model_name: str) -> int:
    """Returns the number of tokens in a text string.
    Gemini 등 tiktoken 미지원 모델은 cl100k_base로 근사.
    """
    try:
        encoding = tiktoken.encoding_for_model(model_name)
    except KeyError:
        # Gemini / Colab 모델 등 tiktoken 미지원 → cl100k_base 근사
        encoding = tiktoken.get_encoding("cl100k_base")
    num_tokens = len(encoding.encode(string))
    return num_tokens
