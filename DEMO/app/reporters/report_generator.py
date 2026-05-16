from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Optional

from app.config import get_settings
from app.llm.base import create_heavy_llm, call_llm_with_retry
from app.models import Case

logger = logging.getLogger(__name__)
settings = get_settings()

PROMPTS_DIR = Path(__file__).parent / "prompts"

CHAPTER_FILES = {
    1: "chapter1.txt",
    2: "chapter2.txt",
    3: "chapter3.txt",
    4: "chapter4.txt",
}

CHAPTER_QUESTIONS = {
    1: "请生成该镇案件总体情况分析",
    2: "请生成该镇案件类型分析报告",
    3: "请生成该镇案件特点总结报告",
    4: "请生成该镇廉政教育意见建议",
}


def _load_chapter_prompt(chapter_num: int) -> str:
    filename = CHAPTER_FILES[chapter_num]
    path = PROMPTS_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Chapter prompt not found: {path}")
    return path.read_text(encoding="utf-8")


def format_cases_for_prompt(cases: list) -> str:
    lines = []
    for case in cases:
        case_lines = [f"案件{case.processing_id or case.id}："]
        fields = [
            ("processing_id", "案件序号"),
            ("name", "姓名"),
            ("unit", "工作单位"),
            ("position", "职务"),
            ("rank_type", "职级"),
            ("is_leader", "是否一把手"),
            ("age_group", "年龄段"),
            ("violation_start_year", "违纪行为起始年份"),
            ("violation_end_year", "违纪行为结束年份"),
            ("violation_duration", "违纪行为持续时间"),
            ("time_segment", "违纪行为年份分段"),
            ("filing_year", "立案年份"),
            ("political_discipline", "违反政治纪律"),
            ("organizational_discipline", "违反组织纪律"),
            ("integrity_discipline", "违反廉洁纪律"),
            ("mass_discipline", "违反群众纪律"),
            ("work_discipline", "违反工作纪律"),
            ("life_discipline", "违反生活纪律"),
            ("eight_point_regulations", "违反中央八项规定精神"),
            ("formalism", "形式主义"),
            ("bureaucratism", "官僚主义"),
            ("corruption_bribery_crime", "贪污贿赂类犯罪"),
            ("malfeasance_crime", "渎职类犯罪"),
            ("other_duty_crime", "其他职务犯罪"),
            ("violate_laws_regulations", "违反国家法律法规"),
            ("mass_micro_corruption", "群众身边不正之风和腐败问题"),
            ("damage_business_env", "损害营商环境问题"),
            ("other_violation_type", "其他违纪类型"),
            ("specific_behavior", "具体违纪行为"),
            ("violation_field", "违纪领域"),
            ("abuse_position", "是否利用职务便利"),
            ("involve_amount", "是否涉及金额"),
            ("total_amount", "涉案总金额"),
            ("amount_range", "金额区间"),
            ("case_source", "案件来源渠道"),
            ("party_discipline_penalty", "党纪处分档次"),
            ("voluntary_confession", "是否主动交代"),
            ("refund_compensation", "是否退缴退赔"),
        ]
        for attr, label in fields:
            val = getattr(case, attr, None)
            if val is not None and str(val).strip():
                if isinstance(val, int) and attr not in ("processing_id", "violation_start_year", "violation_end_year", "violation_duration", "filing_year", "total_amount"):
                    val = "是" if val == 1 else "否"
                case_lines.append(f"  {label}: {val}")
        lines.append("\n".join(case_lines))
    return "\n\n".join(lines)


async def generate_chapter(
    chapter_num: int,
    cases_text: str,
    llm=None,
) -> Optional[str]:
    template = _load_chapter_prompt(chapter_num)
    question = CHAPTER_QUESTIONS[chapter_num]
    prompt = template.format(question=question, mcpResult=cases_text)

    if llm is None:
        llm = create_heavy_llm()
    if llm is None:
        logger.error("Heavy LLM not configured, cannot generate report")
        return None

    result = await call_llm_with_retry(llm, prompt)
    return result


async def generate_region_report(
    region: str,
    cases: list,
) -> dict:
    cases_text = format_cases_for_prompt(cases)
    llm = create_heavy_llm()

    chapters = {}
    for chapter_num in range(1, 5):
        try:
            content = await generate_chapter(chapter_num, cases_text, llm)
            chapters[f"chapter{chapter_num}"] = content or ""
        except Exception as e:
            logger.error(f"Failed to generate chapter {chapter_num} for {region}: {e}")
            chapters[f"chapter{chapter_num}"] = ""

    full_parts = []
    for chapter_num in range(1, 5):
        key = f"chapter{chapter_num}"
        if chapters.get(key):
            full_parts.append(chapters[key])

    chapters["full_report"] = "\n\n".join(full_parts)
    chapters["region"] = region
    chapters["case_count"] = len(cases)
    return chapters
