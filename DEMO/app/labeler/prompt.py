from __future__ import annotations

import os
from pathlib import Path

_PROMPT_TEMPLATE: str = ""


def _load_template() -> str:
    global _PROMPT_TEMPLATE
    if _PROMPT_TEMPLATE:
        return _PROMPT_TEMPLATE
    template_path = Path(__file__).parent.parent.parent / "打标智能体(1).txt"
    if template_path.exists():
        _PROMPT_TEMPLATE = template_path.read_text(encoding="utf-8")
    else:
        _PROMPT_TEMPLATE = (
            "/no-think\n\n"
            "用户问题：\n\"\"\"\n{question}\n\"\"\"\n\n"
            "相关知识：\n```\n{mcpResult}\n```\n"
            "请对案件进行分类打标，输出格式使用 {pre} 分隔键值对。"
        )
    return _PROMPT_TEMPLATE


def build_label_prompt(case_data: dict) -> str:
    template = _load_template()
    question = "请对以下案件进行分类打标"
    mcp_result = _format_case_data(case_data)
    pre = "|||"
    return template.format(question=question, mcpResult=mcp_result, pre=pre)


def _format_case_data(case_data: dict) -> str:
    lines = []
    for key, value in case_data.items():
        if value is not None and str(value).strip():
            lines.append(f"{key}: {value}")
    return "\n".join(lines)
