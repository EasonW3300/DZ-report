from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Optional

from app.config import get_settings
from app.llm.base import create_light_llm, create_heavy_llm, call_llm_with_retry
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

CASES_THRESHOLD = 20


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


def _build_stats_summary(cases: list) -> str:
    total = len(cases)
    leaders = sum(1 for c in cases if getattr(c, "is_leader", 0) == 1)
    has_amount = sum(1 for c in cases if getattr(c, "involve_amount", 0) == 1)
    amounts = [getattr(c, "total_amount", 0) or 0 for c in cases if getattr(c, "involve_amount", 0) == 1]

    discipline_counts = {}
    for key, label in [
        ("political_discipline", "政治纪律"),
        ("organizational_discipline", "组织纪律"),
        ("integrity_discipline", "廉洁纪律"),
        ("mass_discipline", "群众纪律"),
        ("work_discipline", "工作纪律"),
        ("life_discipline", "生活纪律"),
        ("eight_point_regulations", "中央八项规定精神"),
    ]:
        count = sum(1 for c in cases if getattr(c, key, 0) == 1)
        if count > 0:
            discipline_counts[label] = count

    violation_type_counts = {}
    for key, label in [
        ("corruption_bribery_crime", "贪污贿赂类犯罪"),
        ("malfeasance_crime", "渎职类犯罪"),
        ("other_duty_crime", "其他职务犯罪"),
        ("violate_laws_regulations", "违反国家法律法规"),
        ("mass_micro_corruption", "群众身边不正之风和腐败问题"),
        ("damage_business_env", "损害营商环境问题"),
        ("formalism", "形式主义"),
        ("bureaucratism", "官僚主义"),
    ]:
        count = sum(1 for c in cases if getattr(c, key, 0) == 1)
        if count > 0:
            violation_type_counts[label] = count

    year_counts = {}
    for c in cases:
        fy = getattr(c, "filing_year", None)
        if fy:
            year_counts[fy] = year_counts.get(fy, 0) + 1

    field_counts = {}
    for c in cases:
        vf = getattr(c, "violation_field", None)
        if vf:
            field_counts[vf] = field_counts.get(vf, 0) + 1

    penalty_counts = {}
    for c in cases:
        pd = getattr(c, "party_discipline_penalty", None)
        if pd:
            penalty_counts[pd] = penalty_counts.get(pd, 0) + 1

    lines = [f"【统计摘要】案件总数：{total}"]
    lines.append(f"一把手案件：{leaders}件")
    lines.append(f"涉及金额案件：{has_amount}件")
    if amounts:
        lines.append(f"涉案金额范围：{min(amounts)}-{max(amounts)}元，合计{sum(amounts)}元")

    if discipline_counts:
        parts = [f"{k}{v}件" for k, v in sorted(discipline_counts.items(), key=lambda x: -x[1])]
        lines.append(f"违反纪律类型分布：{', '.join(parts)}")

    if violation_type_counts:
        parts = [f"{k}{v}件" for k, v in sorted(violation_type_counts.items(), key=lambda x: -x[1])]
        lines.append(f"违纪违法类型分布：{', '.join(parts)}")

    if year_counts:
        parts = [f"{k}年{v}件" for k, v in sorted(year_counts.items())]
        lines.append(f"立案年份分布：{', '.join(parts)}")

    if field_counts:
        parts = [f"{k}{v}件" for k, v in sorted(field_counts.items(), key=lambda x: -x[1])]
        lines.append(f"违纪领域分布：{', '.join(parts)}")

    if penalty_counts:
        parts = [f"{k}{v}件" for k, v in sorted(penalty_counts.items(), key=lambda x: -x[1])]
        lines.append(f"党纪处分分布：{', '.join(parts)}")

    return "\n".join(lines)


async def _summarize_cases(cases: list, llm) -> str:
    stats = _build_stats_summary(cases)
    batch_size = 30
    all_summaries = [stats]

    for i in range(0, len(cases), batch_size):
        batch = cases[i:i + batch_size]
        batch_text = format_cases_for_prompt(batch)
        prompt = (
            "/no_think\n"
            "请对以下案件数据进行归纳总结，提取关键统计信息和典型特征。"
            "输出格式要求：按类别列出统计结果，标注典型案件编号。不要输出分析建议，只做客观归纳。\n\n"
            f"{batch_text}"
        )
        result = await call_llm_with_retry(llm, prompt)
        if result:
            all_summaries.append(result)

    return "\n\n".join(all_summaries)


async def generate_chapter(
    chapter_num: int,
    cases_text: str,
    llm=None,
) -> Optional[str]:
    template = _load_chapter_prompt(chapter_num)
    question = CHAPTER_QUESTIONS[chapter_num]
    prompt = "/no_think\n" + template.format(question=question, mcpResult=cases_text)

    if llm is None:
        llm = create_heavy_llm()
    if llm is None:
        logger.error("Heavy LLM not configured, cannot generate report")
        return None

    result = await call_llm_with_retry(llm, prompt)
    if not result or not result.strip():
        logger.warning(f"Chapter {chapter_num} returned empty, retrying once...")
        result = await call_llm_with_retry(llm, prompt, max_retries=1)
    return result


async def generate_region_report(
    region: str,
    cases: list,
) -> dict:
    llm = create_heavy_llm()

    if len(cases) > CASES_THRESHOLD:
        logger.info(f"{region}: {len(cases)} cases exceeds threshold ({CASES_THRESHOLD}), using summary mode")
        cases_text = await _summarize_cases(cases, llm)
    else:
        cases_text = format_cases_for_prompt(cases)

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
