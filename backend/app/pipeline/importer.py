import asyncio
import hashlib
import logging
import uuid
from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.parsers.excel_parser import RawCaseRow, validate_raw_row
from app.parsers.hearing_parser import parse_hearing_report
from app.parsers.personal_info import extract_personal_info
from app.extractors.rule_extractor import extract_by_rules
from app.extractors.label_extractor import extract_labels_by_rules, extract_labels_with_llm_fallback
from app.llm.summary_generator import extract_with_llm
from app.pipeline.progress import (
    create_progress, get_progress, increment_parsed,
    increment_failed, increment_skipped, update_progress,
)
from app.pipeline.dedup import check_duplicate
from app.schemas.case import CaseCreate

logger = logging.getLogger(__name__)


def _generate_case_id(row_data: dict, row_index: int) -> str:
    if row_data.get("case_id"):
        return str(row_data["case_id"])

    raw_unit = row_data.get("raw_unit_name") or ""
    name = row_data.get("name") or ""
    filing = str(row_data.get("filing_date") or "")
    raw = f"{raw_unit}_{name}_{filing}_{row_index}"
    hash_val = hashlib.md5(raw.encode("utf-8")).hexdigest()[:12]
    return f"CASE-{hash_val}"


def _assemble_case_data(
    row_data: dict,
    rule_result,
    personal_info,
    label_result,
    llm_result,
    hearing_sections,
) -> dict:
    first_labels = label_result.first_labels if label_result.first_labels else llm_result.first_labels
    first_label_source = label_result.first_label_source if label_result.first_label_source else llm_result.first_label_source

    rule_labels = set(label_result.first_labels)
    llm_labels = set(llm_result.first_labels)
    merged_labels = sorted(rule_labels | llm_labels)

    merged_sources = {}
    merged_sources.update(label_result.first_label_source)
    merged_sources.update(llm_result.first_label_source)

    problem_summary = llm_result.problem_summary if llm_result.problem_summary else None

    case_data = {
        "case_id": _generate_case_id(row_data, 0),
        "region": rule_result.region or "未知",
        "name": row_data.get("name") or "未知",
        "age": personal_info.age,
        "age_group": personal_info.age_group,
        "education": personal_info.education,
        "education_level": personal_info.education_level,
        "position": personal_info.position or row_data.get("position"),
        "rank": personal_info.rank or row_data.get("rank"),
        "filing_date": row_data.get("filing_date"),
        "case_source": row_data.get("case_source"),
        "closing_date": row_data.get("closing_date"),
        "party_discipline": row_data.get("party_discipline"),
        "administrative_penalty": row_data.get("administrative_penalty"),
        "organizational_measure": row_data.get("organizational_measure"),
        "first_labels": merged_labels if merged_labels else None,
        "second_labels": rule_result.second_labels,
        "amount_involved": rule_result.amount_involved,
        "punishment": rule_result.punishment,
        "brief_facts": row_data.get("brief_facts"),
        "hearing_report": row_data.get("hearing_report"),
        "investigation_report": row_data.get("investigation_report"),
        "filing_report": row_data.get("filing_report"),
        "violation_facts_summary": llm_result.violation_facts_summary,
        "problem_summary": problem_summary,
        "first_label_source": merged_sources if merged_sources else None,
        "detention_start": row_data.get("detention_start"),
        "detention_end": row_data.get("detention_end"),
        "prosecution_transfer_date": row_data.get("prosecution_transfer_date"),
        "raw_unit_name": rule_result.raw_unit_name,
        "raw_violation_behavior": rule_result.raw_violation_behavior,
        "raw_duty_violation": rule_result.raw_duty_violation,
        "raw_other_violation": rule_result.raw_other_violation,
        "parse_status": "completed",
        "parse_error": None,
    }

    return case_data


async def parse_single_row(
    row: RawCaseRow,
    db: AsyncSession,
    task_id: str,
    enable_llm: bool = True,
) -> CaseCreate | None:
    row_data = row.data

    validation_errors = validate_raw_row(row)
    if validation_errors:
        if not row_data.get("name") and not row_data.get("hearing_report"):
            await increment_failed(task_id, row.row_index, f"必要字段缺失: {'; '.join(validation_errors)}")
            return None

    name = row_data.get("name")
    region_from_rule = None
    raw_unit = row_data.get("raw_unit_name")
    if raw_unit:
        from app.core.region import extract_region
        region_from_rule = extract_region(raw_unit)

    filing_date = row_data.get("filing_date")
    existing = await check_duplicate(db, name, region_from_rule, filing_date)
    if existing:
        await increment_skipped(task_id)
        return None

    rule_result = extract_by_rules(row_data)

    hearing_text = row_data.get("hearing_report")
    hearing_sections = parse_hearing_report(hearing_text)

    personal_info = extract_personal_info(
        hearing_report=hearing_text,
        personal_info_text=hearing_sections.personal_info_text,
    )

    label_result = extract_labels_by_rules(hearing_sections.main_facts or hearing_text)

    llm_result = None
    if enable_llm:
        try:
            label_result = await extract_labels_with_llm_fallback(
                hearing_sections.main_facts or hearing_text,
                rule_result=label_result,
                llm_classify_func=None,
            )
            llm_result = await extract_with_llm(
                hearing_report=hearing_text,
                main_facts=hearing_sections.main_facts,
            )
        except Exception as e:
            logger.warning(f"行{row.row_index} LLM提取失败，仅使用规则提取结果: {e}")

    if llm_result is None:
        from app.llm.summary_generator import LLMExtractionResult
        llm_result = LLMExtractionResult()

    case_data = _assemble_case_data(
        row_data, rule_result, personal_info, label_result, llm_result, hearing_sections,
    )

    case_data["case_id"] = _generate_case_id(row_data, row.row_index)

    return CaseCreate(**case_data)


async def process_batch(
    rows: list[RawCaseRow],
    db: AsyncSession,
    task_id: str,
    semaphore: asyncio.Semaphore,
    enable_llm: bool = True,
) -> list[CaseCreate]:
    results: list[CaseCreate] = []

    async def _process_one(row: RawCaseRow):
        async with semaphore:
            try:
                case_create = await parse_single_row(row, db, task_id, enable_llm)
                if case_create:
                    results.append(case_create)
            except Exception as e:
                logger.error(f"行{row.row_index} 解析异常: {e}")
                await increment_failed(task_id, row.row_index, str(e))

    await asyncio.gather(*[_process_one(row) for row in rows], return_exceptions=True)
    return results


async def run_import_pipeline(
    rows: list[RawCaseRow],
    db_session_factory,
    task_id: str,
    enable_llm: bool = True,
) -> None:
    settings = get_settings()
    batch_size = settings.PARSE_BATCH_SIZE
    max_concurrency = settings.PARSE_MAX_CONCURRENCY
    semaphore = asyncio.Semaphore(max_concurrency)

    await create_progress(task_id, total=len(rows))

    total_batches = (len(rows) + batch_size - 1) // batch_size

    for batch_idx in range(total_batches):
        start = batch_idx * batch_size
        end = min(start + batch_size, len(rows))
        batch_rows = rows[start:end]

        await update_progress(task_id, current_batch=batch_idx + 1)

        async with db_session_factory() as db:
            try:
                case_creates = await process_batch(batch_rows, db, task_id, semaphore, enable_llm)

                for case_create in case_creates:
                    try:
                        from app.services.case_service import create_case
                        await create_case(db, case_create)
                        await increment_parsed(task_id)
                    except Exception as e:
                        logger.error(f"案件{case_create.case_id}入库失败: {e}")
                        await increment_failed(task_id, 0, f"入库失败: {str(e)}")

                await db.commit()
            except Exception as e:
                logger.error(f"批次{batch_idx + 1}处理失败: {e}")
                await db.rollback()
                for row in batch_rows:
                    await increment_failed(task_id, row.row_index, f"批次处理失败: {str(e)}")

    await update_progress(task_id, status="completed")
