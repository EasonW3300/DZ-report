from __future__ import annotations

from app.prompts import load_prompt


def build_label_prompt(case_data: dict) -> str:
    template = load_prompt("labeling")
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
