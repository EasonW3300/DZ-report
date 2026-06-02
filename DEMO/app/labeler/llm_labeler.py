"""
LLM 打标模块——使用 Light 模型对案件进行 30+ 维度的分类打标。

核心技术决策——为什么用 ||| 分隔符而不是 JSON：
- LLM 输出 JSON 容易少括号、多逗号，解析直接挂
- 用 ||| 这种自定义分隔符，一行一个键值对：|||key: value
- 容错性高，单行解析失败不影响其他行
- 解析逻辑见 parse_label_output()：按 ||| split 再按 : split

打标流程：
1. _case_to_dict() 将 Case ORM 对象转为字典
2. build_label_prompt() 组装 prompt（模板+案件数据）
3. 调用 Light LLM 获取输出（带重试，最多 LLM_MAX_RETRIES 次，指数退避）
4. parse_label_output() 解析 ||| 分隔符格式的输出
5. map_parsed_to_case() 将解析结果写入 Case 对象的对应字段
"""

from __future__ import annotations

import asyncio
import logging
import re
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.labeler.prompt import build_label_prompt
from app.llm.base import create_light_llm
from app.models import Case

logger = logging.getLogger(__name__)
settings = get_settings()

# 布尔字段的"是"值集合（用于解析 LLM 输出中的布尔标记）
BOOL_YES = {"是", "true", "True", "1", "yes", "YES"}

LABEL_FIELD_MAP = {
    "is_leader": "is_leader",
    "age_group": "age_group",
    "violation_start_year": "violation_start_year",
    "violation_end_year": "violation_end_year",
    "violation_duration": "violation_duration",
    "time_segment": "time_segment",
    "political_discipline": "political_discipline",
    "organizational_discipline": "organizational_discipline",
    "integrity_discipline": "integrity_discipline",
    "mass_discipline": "mass_discipline",
    "work_discipline": "work_discipline",
    "life_discipline": "life_discipline",
    "eight_point_regulations": "eight_point_regulations",
    "formalism": "formalism",
    "bureaucratism": "bureaucratism",
    "corruption_bribery_crime": "corruption_bribery_crime",
    "malfeasance_crime": "malfeasance_crime",
    "other_duty_crime": "other_duty_crime",
    "violate_laws_regulations": "violate_laws_regulations",
    "mass_micro_corruption": "mass_micro_corruption",
    "damage_business_env": "damage_business_env",
    "other_violation_type": "other_violation_type",
    "specific_behavior": "specific_behavior",
    "violation_field": "violation_field",
    "abuse_position": "abuse_position",
    "involve_amount": "involve_amount",
    "total_amount": "total_amount",
    "amount_range": "amount_range",
    "voluntary_confession": "voluntary_confession",
    "refund_compensation": "refund_compensation",
    "personnel_level": "personnel_level",
    "position_category": "position_category",
    "has_discipline_violation": "has_discipline_violation",
    "has_duty_crime": "has_duty_crime",
    "has_other_crime": "has_other_crime",
    "violation_count_type": "violation_count_type",
    "discipline_violations_l1": "discipline_violations_l1",
    "discipline_violations_l2": "discipline_violations_l2",
    "duty_crimes_l1": "duty_crimes_l1",
    "duty_crimes_l2": "duty_crimes_l2",
    "other_crimes_l1": "other_crimes_l1",
    "other_crimes_l2": "other_crimes_l2",
    "eight_regulations_violated": "eight_regulations_violated",
    "eight_regulations_subtype": "eight_regulations_subtype",
    "case_summary": "case_summary",
    "incident_year": "incident_year",
    "incident_age": "incident_age",
    "incident_age_group": "incident_age_group",
    "behavior_start_year": "behavior_start_year",
    "behavior_end_year": "behavior_end_year",
    "behavior_duration_years": "behavior_duration_years",
    "violation_fields": "violation_fields",
    "amount_tier": "amount_tier",
}

BOOL_FIELDS = {
    "is_leader", "political_discipline", "organizational_discipline",
    "integrity_discipline", "mass_discipline", "work_discipline",
    "life_discipline", "eight_point_regulations", "formalism",
    "bureaucratism", "corruption_bribery_crime", "malfeasance_crime",
    "other_duty_crime", "violate_laws_regulations", "mass_micro_corruption",
    "damage_business_env", "other_violation_type", "abuse_position",
    "involve_amount", "voluntary_confession", "refund_compensation",
    "has_discipline_violation", "has_duty_crime", "has_other_crime",
    "eight_regulations_violated",
}

INT_FIELDS = {
    "violation_start_year", "violation_end_year", "violation_duration",
    "incident_age", "behavior_start_year", "behavior_end_year",
    "behavior_duration_years",
}

FLOAT_FIELDS = {"total_amount"}


def parse_label_output(raw: str, pre: str = "|||") -> dict:
    result = {}
    parts = raw.split(pre)
    for part in parts:
        part = part.strip()
        if not part or ":" not in part:
            continue
        colon_idx = part.index(":")
        key = part[:colon_idx].strip()
        value = part[colon_idx + 1:].strip()
        if not key:
            continue
        result[key] = value
    return result


def map_parsed_to_case(case: Case, parsed: dict) -> Case:
    for prompt_key, model_attr in LABEL_FIELD_MAP.items():
        raw_val = parsed.get(prompt_key)
        if raw_val is None:
            continue
        if model_attr in BOOL_FIELDS:
            setattr(case, model_attr, 1 if raw_val in BOOL_YES else 0)
        elif model_attr in INT_FIELDS:
            try:
                setattr(case, model_attr, int(float(raw_val)))
            except (ValueError, TypeError):
                pass
        elif model_attr in FLOAT_FIELDS:
            try:
                setattr(case, model_attr, float(raw_val))
            except (ValueError, TypeError):
                pass
        else:
            setattr(case, model_attr, str(raw_val))

    if "case_filing_year" in parsed:
        try:
            case.filing_year = int(float(parsed["case_filing_year"]))
        except (ValueError, TypeError):
            pass

    return case


def _case_to_dict(case: Case) -> dict:
    data = {}
    if case.hearing_report:
        data["审理报告"] = case.hearing_report
    if case.name:
        data["姓名"] = case.name
    if case.unit:
        data["填报单位名称"] = case.unit
    if case.position:
        data["职务"] = case.position
    if case.rank_type:
        data["职级"] = case.rank_type
    if case.case_source:
        data["案件来源"] = case.case_source
    if case.party_discipline_penalty:
        data["党纪处分"] = case.party_discipline_penalty
    if case.filing_year:
        data["立案时间"] = str(case.filing_year)
    if case.processing_id:
        data["案件序号"] = str(case.processing_id)
    if case.raw_data:
        raw = case.raw_data
        extra_keys = [
            "违纪行为", "职务违法犯罪行为", "其他违法犯罪行为",
            "工作单位及职务", "职级", "结案时间", "政务处分",
        ]
        for key in extra_keys:
            val = raw.get(key)
            if val and str(val).strip() and str(val).strip() not in ("无", "/", "—"):
                data[key] = str(val)
    return data


async def label_case(case: Case, db: AsyncSession) -> Case:
    case_data = _case_to_dict(case)
    prompt_text = build_label_prompt(case_data)

    llm = create_light_llm()

    for attempt in range(settings.LLM_MAX_RETRIES):
        try:
            response = await llm.ainvoke(prompt_text)
            raw_output = response.content if hasattr(response, "content") else str(response)
            case.label_raw_output = raw_output

            parsed = parse_label_output(raw_output)
            if not parsed:
                raise ValueError("Empty parsed result from LLM output")

            case = map_parsed_to_case(case, parsed)
            case.label_status = "done"
            return case

        except Exception as e:
            logger.warning(f"Label attempt {attempt + 1}/{settings.LLM_MAX_RETRIES} failed for case {case.id}: {e}")
            if attempt < settings.LLM_MAX_RETRIES - 1:
                await asyncio.sleep(settings.LLM_RETRY_DELAY * (2 ** attempt))
            else:
                case.label_status = "failed"
                case.label_raw_output = str(e)
                logger.error(f"All label attempts failed for case {case.id}")

    return case
