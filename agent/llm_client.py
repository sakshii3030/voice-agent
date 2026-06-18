"""LLM provider wrapper for the StockIT agent."""

from openai import OpenAI

from agent.config import (
    GROQ_API_KEY,
    GROQ_BASE_URL,
    LLM_MODEL,
    LLM_PROVIDER,
    OPENROUTER_API_KEY,
    OPENROUTER_BASE_URL,
)


class LLMClient:
    """Small wrapper so the orchestrator is not tied directly to any one provider."""

    def __init__(self, provider: str = LLM_PROVIDER, model: str = LLM_MODEL):
        self.provider = provider
        self.model = model

        if provider == "groq":
            if not GROQ_API_KEY:
                raise ValueError("GROQ_API_KEY is missing. Add it to .env.")
            self.client = OpenAI(api_key=GROQ_API_KEY, base_url=GROQ_BASE_URL)

        elif provider == "openrouter":
            if not OPENROUTER_API_KEY:
                raise ValueError("OPENROUTER_API_KEY is missing. Add it to .env.")
            self.client = OpenAI(api_key=OPENROUTER_API_KEY, base_url=OPENROUTER_BASE_URL)

        else:
            raise ValueError(
                f"Unsupported LLM_PROVIDER '{provider}'. Use 'groq' or 'openrouter'."
            )

    def create_response(self, messages: list[dict], tools: list[dict]):
        return self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            tools=tools,
        )
