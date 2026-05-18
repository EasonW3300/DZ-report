from __future__ import annotations

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from app.database import async_session
from app.models import Report

router = APIRouter(prefix="/api/tasks", tags=["reports"])


@router.get("/{task_id}/reports")
async def list_reports(task_id: str):
    async with async_session() as db:
        result = await db.execute(
            select(Report).where(Report.task_id == task_id)
        )
        reports = list(result.scalars().all())
        return [
            {
                "region": r.region,
                "case_count": r.case_count,
                "status": r.status,
            }
            for r in reports
        ]


@router.get("/{task_id}/reports/{region}")
async def get_report(task_id: str, region: str):
    async with async_session() as db:
        result = await db.execute(
            select(Report).where(
                Report.task_id == task_id,
                Report.region == region,
            )
        )
        report = result.scalar_one_or_none()
        if not report:
            raise HTTPException(status_code=404, detail="Report not found")

        return {
            "region": report.region,
            "case_count": report.case_count,
            "chapter1": report.chapter1,
            "chapter2": report.chapter2,
            "chapter3": report.chapter3,
            "chapter4": report.chapter4,
            "full_report": report.full_report,
            "status": report.status,
        }
