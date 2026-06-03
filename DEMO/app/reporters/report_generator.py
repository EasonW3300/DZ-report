"""
报告生成模块——按地区生成 4 章纪律审查报告。

四章结构：
第1章—总体情况分析：案件总数、时间跨度、涉及人员概况
第2章—类型分析报告：按违纪类型分类统计、数量占比、突出问题
第3章—特点总结报告：归纳地区共性风险和制度漏洞
第4章—廉政教育意见建议：针对性整改建议（具体、可操作）

核心技术决策—超大案件量分批摘要：
- 如果一个地区超过 CASES_THRESHOLD(20) 个案件，直接塞给 LLM 会超出上下文限制
- _summarize_cases()：先按 30 个一批做摘要压缩，再拼接所有摘要，喂给四章生成
- _build_stats_summary()：先生成纯统计摘要（总数、一把手数、违纪类型分布等），
  这个不依赖 LLM，直接用代码算出来，保证基础数据准确
"""

from __future__ import annotations

import asyncio
import logging
from typing import Optional

from app.config import get_settings
from app.llm.base import create_heavy_llm, call_llm_with_retry
from app.models import Case
from app.prompts import load_prompt

logger = logging.getLogger(__name__)
settings = get_settings()

# 四章报告的 LLM prompt 引导语
CHAPTER_QUESTIONS = {
    1: "请生成该镇案件总体情况分析",
    2: "请生成该镇案件类型分析报告",
    3: "请生成该镇案件特点总结报告",
    4: "请生成该镇廉政教育意见建议",
}

# 四章报告的章节大标题（拼接时由代码添加，不依赖 LLM 输出）
CHAPTER_TITLES = {
    1: "一、该镇案件总体情况",
    2: "二、案件类型分析",
    3: "三、案件特点总结",
    4: "四、廉政教育意见建议",
}

# 案件数量阈值：超过此值启用分批摘要模式，防止超出 LLM 上下文限制
CASES_THRESHOLD = 20


def format_cases_for_prompt(cases: list) -> str:
    """将案件列表格式化为 LLM prompt 可用的结构化文本。
    每个案件输出所有非空字段的"标签: 值"对，布尔字段转为"是/否"中文。
    """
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
            ("personnel_level", "人员层级"),
            ("position_category", "职务类别"),
            ("has_discipline_violation", "是否有违纪行为"),
            ("has_duty_crime", "是否有职务违法犯罪"),
            ("has_other_crime", "是否有其他违法犯罪"),
            ("violation_count_type", "单项/多项"),
            ("discipline_violations_l1", "违纪一级罪名"),
            ("discipline_violations_l2", "违纪二级罪名"),
            ("duty_crimes_l1", "职务犯罪一级罪名"),
            ("duty_crimes_l2", "职务犯罪二级罪名"),
            ("other_crimes_l1", "其他犯罪一级罪名"),
            ("other_crimes_l2", "其他犯罪二级罪名"),
            ("eight_regulations_violated", "是否违反八项规定"),
            ("eight_regulations_subtype", "八项规定子类型"),
            ("case_summary", "案例描述"),
            ("incident_year", "发案年份"),
            ("incident_age", "发案年龄"),
            ("incident_age_group", "发案年龄段"),
            ("behavior_start_year", "行为起始年份"),
            ("behavior_end_year", "行为结束年份"),
            ("behavior_duration_years", "行为持续年数"),
            ("violation_fields", "违纪违法领域"),
            ("amount_tier", "金额区间(新)"),
        ]
        for attr, label in fields:
            val = getattr(case, attr, None)
            if val is not None and str(val).strip():
                if isinstance(val, int) and attr not in ("processing_id", "violation_start_year", "violation_end_year", "violation_duration", "filing_year", "total_amount", "incident_age", "behavior_start_year", "behavior_end_year", "behavior_duration_years"):
                    val = "是" if val == 1 else "否"
                case_lines.append(f"  {label}: {val}")
        lines.append("\n".join(case_lines))
    return "\n\n".join(lines)


def _build_stats_summary(cases: list) -> str:
    """生成纯统计摘要（不依赖 LLM，代码直接计算）。
    包含：总数、一把手数量、金额统计、纪律类型分布、违纪类型分布、
    年份分布、违纪领域分布、处分分布。
    """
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

    personnel_level_counts = {}
    for c in cases:
        pl = getattr(c, "personnel_level", None)
        if pl:
            personnel_level_counts[pl] = personnel_level_counts.get(pl, 0) + 1

    position_cat_counts = {}
    for c in cases:
        pc = getattr(c, "position_category", None)
        if pc:
            position_cat_counts[pc] = position_cat_counts.get(pc, 0) + 1

    violation_count_type_counts = {}
    for c in cases:
        vct = getattr(c, "violation_count_type", None)
        if vct:
            violation_count_type_counts[vct] = violation_count_type_counts.get(vct, 0) + 1

    new_field_counts = {}
    for c in cases:
        vf = getattr(c, "violation_fields", None)
        if vf:
            for field in vf.split(","):
                field = field.strip()
                if field:
                    new_field_counts[field] = new_field_counts.get(field, 0) + 1

    l1_counts = {}
    for c in cases:
        for attr in ("discipline_violations_l1", "duty_crimes_l1", "other_crimes_l1"):
            val = getattr(c, attr, None)
            if val:
                for item in val.split(","):
                    item = item.strip()
                    if item:
                        l1_counts[item] = l1_counts.get(item, 0) + 1

    eight_subtype_counts = {}
    for c in cases:
        est = getattr(c, "eight_regulations_subtype", None)
        if est:
            eight_subtype_counts[est] = eight_subtype_counts.get(est, 0) + 1

    incident_year_counts = {}
    for c in cases:
        iy = getattr(c, "incident_year", None)
        if iy:
            incident_year_counts[iy] = incident_year_counts.get(iy, 0) + 1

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

    if personnel_level_counts:
        parts = [f"{k}{v}件" for k, v in sorted(personnel_level_counts.items(), key=lambda x: -x[1])]
        lines.append(f"人员层级分布：{', '.join(parts)}")

    if position_cat_counts:
        parts = [f"{k}{v}件" for k, v in sorted(position_cat_counts.items(), key=lambda x: -x[1])]
        lines.append(f"职务类别分布：{', '.join(parts)}")

    if violation_count_type_counts:
        parts = [f"{k}{v}件" for k, v in sorted(violation_count_type_counts.items(), key=lambda x: -x[1])]
        lines.append(f"单项/多项分布：{', '.join(parts)}")

    if new_field_counts:
        parts = [f"{k}{v}件" for k, v in sorted(new_field_counts.items(), key=lambda x: -x[1])]
        lines.append(f"违纪违法领域分布(多选)：{', '.join(parts)}")

    if l1_counts:
        parts = [f"{k}{v}件" for k, v in sorted(l1_counts.items(), key=lambda x: -x[1])]
        lines.append(f"一级罪名分布：{', '.join(parts)}")

    if eight_subtype_counts:
        parts = [f"{k}{v}件" for k, v in sorted(eight_subtype_counts.items(), key=lambda x: -x[1])]
        lines.append(f"八项规定子类型分布：{', '.join(parts)}")

    if incident_year_counts:
        parts = [f"{k}年{v}件" for k, v in sorted(incident_year_counts.items())]
        lines.append(f"发案年份分布：{', '.join(parts)}")

    return "\n".join(lines)


async def _summarize_cases(cases: list, llm) -> str:
    """超大案件量分批摘要：先按30个一批生成摘要，再拼接所有批次摘要。
    解决大量案件超出 LLM 上下文限制的问题。
    """
    stats = _build_stats_summary(cases)
    batch_size = 30
    all_summaries = [stats]

    template = load_prompt("case_summary")

    for i in range(0, len(cases), batch_size):
        batch = cases[i:i + batch_size]
        batch_text = format_cases_for_prompt(batch)
        prompt = template.format(batch_text=batch_text)
        result = await call_llm_with_retry(llm, prompt)
        if result:
            all_summaries.append(result)

    return "\n\n".join(all_summaries)


async def generate_chapter(
    chapter_num: int,
    cases_text: str,
    llm=None,
    pre: str = "",
) -> Optional[str]:
    """生成单章报告内容——调用 Heavy LLM，prompt 前加 /no_think 指令抑制思考输出。
    返回空时自动重试一次。

    Args:
        chapter_num: 章节编号(1-4)
        cases_text: 案件数据文本
        llm: LLM 实例
        pre: 前序章节内容，用于上下文传递
    """
    template = load_prompt(f"chapter{chapter_num}")
    question = CHAPTER_QUESTIONS[chapter_num]
    prompt = template.format(question=question, mcpResult=cases_text, pre=pre)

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
    """生成单个地区的完整4章报告。
    当案件数超过 CASES_THRESHOLD(20) 时自动启用分批摘要模式。
    四章串行生成（后一章可能依赖前一章内容）。
    """
    llm = create_heavy_llm()

    if len(cases) > CASES_THRESHOLD:
        logger.info(f"{region}: {len(cases)} cases exceeds threshold ({CASES_THRESHOLD}), using summary mode")
        cases_text = await _summarize_cases(cases, llm)
    else:
        cases_text = format_cases_for_prompt(cases)

    chapters = {}
    prev_content = ""  # 前序章节内容，用于上下文传递
    for chapter_num in range(1, 5):
        try:
            content = await generate_chapter(chapter_num, cases_text, llm, pre=prev_content)
            chapters[f"chapter{chapter_num}"] = content or ""
            # 将当前章节内容追加到前序内容中，供后续章节参考
            if content:
                prev_content += f"\n\n【第{chapter_num}章】\n{content}"
        except Exception as e:
            logger.error(f"Failed to generate chapter {chapter_num} for {region}: {e}")
            chapters[f"chapter{chapter_num}"] = ""

    full_parts = []
    for chapter_num in range(1, 5):
        key = f"chapter{chapter_num}"
        if chapters.get(key):
            full_parts.append(f"{CHAPTER_TITLES[chapter_num]}\n\n{chapters[key]}")

    chapters["full_report"] = "\n\n".join(full_parts)
    chapters["region"] = region
    chapters["case_count"] = len(cases)
    return chapters
