import os
import logging
from groq import Groq
from utils.config import get_settings

logger = logging.getLogger(__name__)

LLM_TIMEOUT = 30   # seconds per LLM API call


def get_groq_client() -> Groq:
    settings = get_settings()
    return Groq(api_key=settings.groq_api_key, timeout=LLM_TIMEOUT)


def invoke_llm(prompt: str, system_prompt: str = None, max_tokens: int = 2048) -> str:
    settings = get_settings()
    client = get_groq_client()

    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    try:
        response = client.chat.completions.create(
            model=settings.groq_model_id,
            messages=messages,
            max_tokens=max_tokens,
            temperature=0.1,
        )
        return response.choices[0].message.content
    except Exception as e:
        logger.error(f"Groq LLM invocation failed: {e}")
        raise
