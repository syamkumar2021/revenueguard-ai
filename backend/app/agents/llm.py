"""
Optional LLM helper.

Supports OpenAI and OpenAI-compatible providers such as OpenRouter.
If OPENAI_API_KEY is empty, callers keep the deterministic fallback.
"""

import logging

from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI

from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


def get_llm() -> ChatOpenAI | None:
    api_key = (settings.OPENAI_API_KEY or "").strip()
    if not api_key:
        return None

    kwargs = {
        "model": settings.OPENAI_MODEL,
        "api_key": api_key,
        "temperature": 0,
    }
    base_url = (getattr(settings, "OPENAI_BASE_URL", "") or "").strip()
    if base_url:
        kwargs["base_url"] = base_url
    return ChatOpenAI(**kwargs)


async def polish_text(prompt: str, fallback: str) -> str:
    llm = get_llm()
    if llm is None:
        return fallback

    try:
        response = await llm.ainvoke(
            [
                HumanMessage(
                    content=(
                        "You are a revenue protection analyst. "
                        "Write at most 2 short sentences. "
                        "Use only the provided evidence. "
                        "Do not invent numbers or contract terms.\n\n"
                        f"{prompt}\n\n"
                        f"Deterministic fallback if evidence is thin:\n{fallback}"
                    )
                )
            ]
        )
        text = getattr(response, "content", None)
        if isinstance(text, list):
            text = " ".join(str(part) for part in text)
        return text.strip() if text else fallback
    except Exception as e:
        logger.warning("LLM polish skipped: %s", e)
        return fallback