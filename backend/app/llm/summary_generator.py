import json
import logging
import re
from dataclasses import dataclass, field

from app.llm.base import create_light_llm, call_llm_with_retry
from app.llm.prompts import (
    LABEL_CLASSIFY_PROMPT,
    VIOLATION_FACTS_SUMMARY_PROMPT,
    PROBLEM_INDUCTION_PROMPT,
)

logger = logging.getLogger(__name__)


@dataclass
class LLMExtractionResult:
    first_labels: list[str] = field(default_factory=list)
    first_label_source: dict = field(default_factory=dict)
    violation_facts_summary: str | None = None
    problem_summary: list[str] = field(default_factory=list)


def _parse_json_response(text: str | None) -> dict | None:
    if not text:
        return None
    json_match = re.search(r"```json\s*(.*?)\s*```", text, re.DOTALL)
    if json_match:
        text = json_match.group(1)
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return None


async def classify_labels(text: str | None) -> list[str]:
    if not text:
        return []

    llm = create_light_llm()
    if llm is None:
        return []

    prompt = LABEL_CLASSIFY_PROMPT.format(text=text[:2000])
    response = await call_llm_with_retry(llm, prompt)
    if not response:
        return []

    result = _parse_json_response(response)
    if result and "labels" in result:
        return [str(l) for l in result["labels"] if isinstance(l, str)]
    return []


def _clean_llm_output(text: str | None) -> str | None:
    if not text:
        return None
    cleaned = text.strip()
    if cleaned.startswith("```"):
        code_match = re.search(r"```(?:\w*)\n?(.*?)```", cleaned, re.DOTALL)
        if code_match:
            cleaned = code_match.group(1).strip()

    thinking_patterns = [
        r"^.*?思考[：:]*\n",
        r"^.*?让我.*?\n",
        r"^.*?我需要.*?\n",
        r"^.*?分析.*?\n",
        r"^.*?用户要求.*?\n",
    ]
    for pattern in thinking_patterns:
        cleaned = re.sub(pattern, "", cleaned, count=1, flags=re.DOTALL)

    lines = cleaned.split("\n")
    content_lines = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            content_lines.append(line)
            continue
        if any(kw in stripped for kw in ["我需要", "让我", "用户要求", "用户明确", "思考过程"]):
            continue
        if stripped.startswith(("首先", "其次", "最后", "以下", "根据用户")) and len(stripped) < 30:
            continue
        content_lines.append(line)

    result = "\n".join(content_lines).strip()
    return result if result else cleaned


async def generate_violation_summary(text: str | None) -> str | None:
    if not text:
        return None

    llm = create_light_llm()
    if llm is None:
        return None

    prompt = VIOLATION_FACTS_SUMMARY_PROMPT.format(text=text[:3000])
    response = await call_llm_with_retry(llm, prompt)
    return _clean_llm_output(response)


async def generate_problem_induction(text: str | None) -> list[str]:
    if not text:
        return []

    llm = create_light_llm()
    if llm is None:
        return []

    prompt = PROBLEM_INDUCTION_PROMPT.format(text=text[:3000])
    response = await call_llm_with_retry(llm, prompt)
    if not response:
        return []

    result = _parse_json_response(response)
    if result and "problems" in result:
        return [str(p) for p in result["problems"] if isinstance(p, str)]
    return []


async def extract_with_llm(
    hearing_report: str | None,
    main_facts: str | None = None,
) -> LLMExtractionResult:
    result = LLMExtractionResult()

    search_text = main_facts or hearing_report
    if not search_text:
        return result

    try:
        labels = await classify_labels(search_text)
        result.first_labels = labels
        result.first_label_source = {l: "llm" for l in labels}
    except Exception as e:
        logger.warning(f"LLM标签分类失败: {e}")

    try:
        summary_text = main_facts or hearing_report
        result.violation_facts_summary = await generate_violation_summary(summary_text)
    except Exception as e:
        logger.warning(f"LLM违纪事实摘要生成失败: {e}")

    try:
        result.problem_summary = await generate_problem_induction(search_text)
    except Exception as e:
        logger.warning(f"LLM问题归纳生成失败: {e}")

    return result
