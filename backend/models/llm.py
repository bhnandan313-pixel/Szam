# backend/models/llm.py

import os

from services.llm_service import deepseek_chat


class LLMClient:

    def __init__(
        self,
        provider: str | None = None
    ):
        self.provider = (
            provider
            or os.getenv(
                "LLM_PROVIDER",
                "deepseek"
            )
        ).lower()

    def generate(
        self,
        system_prompt: str,
        user_prompt: str
    ) -> str:

        if self.provider == "deepseek":

            return deepseek_chat(
                system_prompt,
                user_prompt
            )

        raise ValueError(
            f"Unsupported LLM provider: {self.provider}"
        )