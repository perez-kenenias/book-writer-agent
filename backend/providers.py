"""
LLM provider abstraction. Set LLM_PROVIDER in .env to switch:
  anthropic | openai | deepseek | gemini | ollama
"""
import os
from abc import ABC, abstractmethod


class BaseLLMProvider(ABC):
    @abstractmethod
    def generate(self, system: str, user: str, max_tokens: int = 8192) -> str:
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        pass


# ── Anthropic ──────────────────────────────────────────────────────────────────
# Uses native SDK. Prompt caching active on system prompt (saves ~90% token cost
# on consecutive chapter generations for the same book).

class AnthropicProvider(BaseLLMProvider):
    def __init__(self):
        import anthropic
        key = os.getenv("ANTHROPIC_API_KEY")
        if not key:
            raise RuntimeError("ANTHROPIC_API_KEY no está configurada en .env")
        self.client = anthropic.Anthropic(api_key=key)
        self.model = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6")

    @property
    def name(self) -> str:
        return f"anthropic/{self.model}"

    def generate(self, system: str, user: str, max_tokens: int = 8192) -> str:
        response = self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=[
                {
                    "type": "text",
                    "text": system,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[{"role": "user", "content": user}],
        )
        return response.content[0].text


# ── OpenAI-compatible (covers OpenAI, DeepSeek, Gemini, Ollama) ───────────────

class OpenAICompatibleProvider(BaseLLMProvider):
    def __init__(self, provider_name: str, api_key: str, base_url: str, model: str):
        from openai import OpenAI
        self._name = f"{provider_name}/{model}"
        self.model = model
        self.client = OpenAI(api_key=api_key, base_url=base_url)

    @property
    def name(self) -> str:
        return self._name

    def generate(self, system: str, user: str, max_tokens: int = 8192) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return response.choices[0].message.content


# ── Factory ────────────────────────────────────────────────────────────────────

def get_provider() -> BaseLLMProvider:
    provider = os.getenv("LLM_PROVIDER", "anthropic").lower().strip()

    if provider == "anthropic":
        return AnthropicProvider()

    if provider == "openai":
        key = os.getenv("OPENAI_API_KEY")
        if not key:
            raise RuntimeError("OPENAI_API_KEY no está configurada en .env")
        return OpenAICompatibleProvider(
            provider_name="openai",
            api_key=key,
            base_url="https://api.openai.com/v1",
            model=os.getenv("OPENAI_MODEL", "gpt-4o"),
        )

    if provider == "deepseek":
        key = os.getenv("DEEPSEEK_API_KEY")
        if not key:
            raise RuntimeError("DEEPSEEK_API_KEY no está configurada en .env")
        return OpenAICompatibleProvider(
            provider_name="deepseek",
            api_key=key,
            base_url="https://api.deepseek.com",
            model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
        )

    if provider == "gemini":
        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY no está configurada en .env")
        return OpenAICompatibleProvider(
            provider_name="gemini",
            api_key=key,
            base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
            model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash"),
        )

    if provider == "ollama":
        return OpenAICompatibleProvider(
            provider_name="ollama",
            api_key="ollama",  # Ollama no requiere API key real
            base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
            model=os.getenv("OLLAMA_MODEL", "llama3.2"),
        )

    supported = "anthropic | openai | deepseek | gemini | ollama"
    raise ValueError(f"Provider '{provider}' no soportado. Opciones: {supported}")
