from __future__ import annotations

import asyncio
import logging
from collections import defaultdict
from datetime import date, datetime
from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.region import extract_region, ALL_REGIONS
from app.database import async_session
from app.labeler.llm_labeler import label_case
from app.models import Task, Case, Report
from app.parsers.excel_parser import parse_excel, validate_raw_row
from app.progress import ProgressManager
from app.reporters.report_generator import generate_region_report

logger = logging.getLogger(__name__)
settings = get_settings()


def _sanitize_for_json(obj):
    if isinstance(obj, date):
        return obj.isoformat()
    if isinstance(obj, dict):
        return {k: _sanitize_for_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanitize_for_json(v) for v in obj]
    return obj


async def run_pipeline(task_id: str):
    pm = ProgressManager()
    try:
        await _stage_parsing(task_id, pm)
        await _stage_labeling(task_id, pm)
        await _stage_generating(task_id, pm)
        pm.update(task_id, status="done", current_stage_detail="全部处理完成！")
        async with async_session() as db:
            await db.execute(update(Task).where(Task.id == task_id).values(status="done"))
            await db.commit()
    except Exception as e:
        logger.exception(f"Pipeline failed for task {task_id}")
        pm.update(task_id, status="failed", error_message=str(e),
                  current_stage_detail=f"处理失败：{str(e)}")
        async with async_session() as db:
            await db.execute(update(Task).where(Task.id == task_id).values(status="failed"))
            await db.commit()


async def _stage_parsing(task_id: str, pm: ProgressManager):
    pm.update(task_id, status="parsing", current_stage_detail="正在解析Excel文件...")

    async with async_session() as db:
        result = await db.execute(select(Task).where(Task.id == task_id))
        task = result.scalar_one_or_none()
        if not task:
            raise ValueError(f"Task {task_id} not found")

        file_path = task.file_path

    with open(file_path, "rb") as f:
        file_bytes = f.read()

    rows, meta = parse_excel(file_bytes)

    valid_count = 0
    async with async_session() as db:
        for i, row in enumerate(rows):
            errors = validate_raw_row(row)
            if errors:
                if "审理报告为空" in errors:
                    continue

            data = row.data
            region = extract_region(data.get("raw_unit_name", "") or "")

            case = Case(
                task_id=task_id,
                processing_id=i + 1,
                region=region,
                name=data.get("name"),
                unit=data.get("raw_unit_name"),
                position=data.get("position"),
                rank_type=data.get("rank"),
                case_source=data.get("case_source"),
                party_discipline_penalty=data.get("party_discipline"),
                filing_year=None,
                hearing_report=data.get("hearing_report"),
                raw_data=_sanitize_for_json(data),
                label_status="pending",
            )

            filing_date = data.get("filing_date")
            if filing_date and hasattr(filing_date, "year"):
                case.filing_year = filing_date.year

            db.add(case)
            valid_count += 1

            if (i + 1) % 10 == 0 or (i + 1) == len(rows):
                pm.update(task_id, parsed_cases=i + 1, total_cases=len(rows),
                          current_stage_detail=f"正在解析Excel文件（已解析 {i + 1}/{len(rows)} 条）")

        await db.commit()

        await db.execute(
            update(Task).where(Task.id == task_id).values(
                status="labeling", total_cases=valid_count
            )
        )
        await db.commit()

    pm.update(task_id, total_cases=valid_count, parsed_cases=len(rows),
              current_stage_detail=f"Excel解析完成，共 {valid_count} 条有效案件")


async def _stage_labeling(task_id: str, pm: ProgressManager):
    pm.update(task_id, status="labeling",
              current_stage_detail="智能体正在进行分类打标...")

    async with async_session() as db:
        result = await db.execute(
            select(Case).where(Case.task_id == task_id, Case.label_status == "pending")
        )
        cases = list(result.scalars().all())

    if not cases:
        pm.update(task_id, labeled_cases=0,
                  current_stage_detail="无需打标的案件")
        return

    total = len(cases)
    done_count = 0
    semaphore = asyncio.Semaphore(settings.LLM_LABEL_CONCURRENCY)

    async def _label_with_semaphore(case: Case):
        nonlocal done_count
        async with semaphore:
            async with async_session() as db:
                result = await db.execute(select(Case).where(Case.id == case.id))
                fresh_case = result.scalar_one()
                fresh_case = await label_case(fresh_case, db)
                await db.commit()
                done_count += 1
                pm.update(task_id, labeled_cases=done_count,
                          current_stage_detail=f"智能体正在进行分类打标（已打标 {done_count}/{total} 条）")

    batch_size = settings.LLM_LABEL_BATCH_SIZE
    for i in range(0, total, batch_size):
        batch = cases[i:i + batch_size]
        await asyncio.gather(*[_label_with_semaphore(c) for c in batch])

    pm.update(task_id, labeled_cases=done_count,
              current_stage_detail=f"分类打标完成，共打标 {done_count} 条")

    async with async_session() as db:
        await db.execute(update(Task).where(Task.id == task_id).values(status="generating"))
        await db.commit()


async def _stage_generating(task_id: str, pm: ProgressManager):
    pm.update(task_id, status="generating",
              current_stage_detail="正在准备报告生成...")

    async with async_session() as db:
        result = await db.execute(
            select(Case).where(Case.task_id == task_id, Case.label_status == "done")
        )
        all_cases = list(result.scalars().all())

    region_cases: dict[str, list] = defaultdict(list)
    for case in all_cases:
        if case.region and case.region in ALL_REGIONS:
            region_cases[case.region].append(case)

    regions_with_cases = sorted(region_cases.keys())
    regions_without_cases = [r for r in ALL_REGIONS if r not in region_cases]

    async with async_session() as db:
        for region in regions_without_cases:
            report = Report(
                task_id=task_id,
                region=region,
                case_count=0,
                status="skipped",
            )
            db.add(report)

        await db.commit()

    total_reports = len(regions_with_cases)
    pm.update(task_id, reports_total=total_reports,
              current_stage_detail=f"共需生成 {total_reports} 份报告")

    done_reports = 0
    report_semaphore = asyncio.Semaphore(3)

    async def _generate_one_region(region: str, cases: list):
        nonlocal done_reports
        async with report_semaphore:
            pm.update(task_id,
                      current_stage_detail=f"正在生成「{region}」案件总结报告（第 {done_reports + 1}/{total_reports} 个）")

            try:
                result = await generate_region_report(region, cases)

                async with async_session() as db:
                    report = Report(
                        task_id=task_id,
                        region=region,
                        chapter1=result.get("chapter1", ""),
                        chapter2=result.get("chapter2", ""),
                        chapter3=result.get("chapter3", ""),
                        chapter4=result.get("chapter4", ""),
                        full_report=result.get("full_report", ""),
                        case_count=result.get("case_count", len(cases)),
                        status="done",
                    )
                    db.add(report)
                    await db.commit()

            except Exception as e:
                logger.error(f"Failed to generate report for {region}: {e}")
                async with async_session() as db:
                    report = Report(
                        task_id=task_id,
                        region=region,
                        case_count=len(cases),
                        status="failed",
                        error_message=str(e),
                    )
                    db.add(report)
                    await db.commit()

            done_reports += 1
            pm.update(task_id, reports_done=done_reports)

    await asyncio.gather(*[
        _generate_one_region(region, region_cases[region])
        for region in regions_with_cases
    ])

    pm.update(task_id, reports_done=done_reports,
              current_stage_detail=f"报告生成完成，共生成 {done_reports} 份报告")
