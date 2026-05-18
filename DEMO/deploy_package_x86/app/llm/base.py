from __future__ import annotations

import asyncio
import logging
import re
from typing import Optional

from langchain_core.language_models import BaseChatModel
from langchain_openai import ChatOpenAI
from app.config import get_settings

logger = logging.getLogger(__name__)

_THINK_PATTERN = re.compile(
    r"<think>.*?</think>",
    re.DOTALL,
)


def strip_think_tags(text: str) -> str:
    if not text:
        return text
    cleaned = _THINK_PATTERN.sub("", text)
    return cleaned.strip()


def create_light_llm() -> Optional[BaseChatModel]:
    settings = get_settings()
    if not settings.LLM_LIGHT_URL or not settings.LLM_LIGHT_MODEL:
        logger.warning("轻量LLM未配置（LLM_LIGHT_URL/LLM_LIGHT_MODEL），LLM增强功能不可用")
        return None

    return ChatOpenAI(
        base_url=settings.LLM_LIGHT_URL,
        api_key=settings.LLM_LIGHT_API_KEY or "not-needed",
        model=settings.LLM_LIGHT_MODEL,
        temperature=0.1,
        max_tokens=2048,
    )


def create_heavy_llm() -> Optional[BaseChatModel]:
    settings = get_settings()
    if not settings.LLM_HEAVY_URL or not settings.LLM_HEAVY_MODEL:
        logger.warning("高质量LLM未配置（LLM_HEAVY_URL/LLM_HEAVY_MODEL），高质量生成功能不可用")
        return None

    return ChatOpenAI(
        base_url=settings.LLM_HEAVY_URL,
        api_key=settings.LLM_HEAVY_API_KEY or "not-needed",
        model=settings.LLM_HEAVY_MODEL,
        temperature=0.3,
        max_tokens=8192,
    )


async def call_llm_with_retry(
    llm: BaseChatModel,
    prompt: str,
    max_retries: Optional[int] = None,
    retry_delay: Optional[float] = None,
) -> Optional[str]:
    settings = get_settings()
    retries = max_retries if max_retries is not None else settings.LLM_MAX_RETRIES
    delay = retry_delay if retry_delay is not None else settings.LLM_RETRY_DELAY

    for attempt in range(retries + 1):
        try:
            from langchain_core.messages import HumanMessage
            response = await llm.ainvoke([HumanMessage(content=prompt)])
            result = response.content
            return strip_think_tags(result)
        except Exception as e:
            if attempt < retries:
                wait_time = delay * (2 ** attempt)
                logger.warning(f"LLM调用失败（第{attempt + 1}次），{wait_time}秒后重试: {e}")
                await asyncio.sleep(wait_time)
            else:
                logger.error(f"LLM调用失败，已达最大重试次数: {e}")
                return None
    return None
