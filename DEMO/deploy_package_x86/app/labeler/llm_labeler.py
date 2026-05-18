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
}

BOOL_FIELDS = {
    "is_leader", "political_discipline", "organizational_discipline",
    "integrity_discipline", "mass_discipline", "work_discipline",
    "life_discipline", "eight_point_regulations", "formalism",
    "bureaucratism", "corruption_bribery_crime", "malfeasance_crime",
    "other_duty_crime", "violate_laws_regulations", "mass_micro_corruption",
    "damage_business_env", "other_violation_type", "abuse_position",
    "involve_amount", "voluntary_confession", "refund_compensation",
}

INT_FIELDS = {"violation_start_year", "violation_end_year", "violation_duration"}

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
