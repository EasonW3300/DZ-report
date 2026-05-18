from __future__ import annotations

import asyncio
import json
import os
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sse_starlette.sse import EventSourceResponse

from app.database import get_db
from app.models import Task, Report, Case
from app.progress import ProgressManager
from app.services.pipeline import run_pipeline

router = APIRouter(prefix="/api/tasks", tags=["tasks"])

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("")
async def create_task(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in (".xlsx", ".xls"):
        raise HTTPException(status_code=400, detail="Only .xlsx and .xls files are supported")

    task_id = str(uuid.uuid4())
    file_bytes = await file.read()

    save_dir = os.path.join(UPLOAD_DIR, task_id)
    os.makedirs(save_dir, exist_ok=True)
    file_path = os.path.join(save_dir, file.filename)
    with open(file_path, "wb") as f:
        f.write(file_bytes)

    from app.database import async_session
    async with async_session() as db:
        task = Task(
            id=task_id,
            filename=file.filename,
            file_path=file_path,
            status="pending",
            total_cases=0,
        )
        db.add(task)
        await db.commit()

    pm = ProgressManager()
    pm.create(task_id)

    asyncio.create_task(run_pipeline(task_id))

    return {
        "id": task.id,
        "filename": task.filename,
        "status": task.status,
        "created_at": task.created_at.isoformat() if task.created_at else None,
    }


@router.get("")
async def list_tasks():
    from app.database import async_session
    async with async_session() as db:
        result = await db.execute(
            select(Task).order_by(Task.created_at.desc())
        )
        tasks = list(result.scalars().all())
        return [
            {
                "id": t.id,
                "filename": t.filename,
                "status": t.status,
                "total_cases": t.total_cases,
                "created_at": t.created_at.isoformat() if t.created_at else None,
            }
            for t in tasks
        ]


@router.get("/{task_id}")
async def get_task(task_id: str):
    from app.database import async_session
    async with async_session() as db:
        result = await db.execute(select(Task).where(Task.id == task_id))
        task = result.scalar_one_or_none()
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")

        report_result = await db.execute(
            select(Report).where(Report.task_id == task_id)
        )
        reports = list(report_result.scalars().all())

        return {
            "id": task.id,
            "filename": task.filename,
            "status": task.status,
            "total_cases": task.total_cases,
            "created_at": task.created_at.isoformat() if task.created_at else None,
            "reports": [
                {
                    "region": r.region,
                    "case_count": r.case_count,
                    "status": r.status,
                }
                for r in reports
            ],
        }


@router.delete("/{task_id}")
async def delete_task(task_id: str):
    from app.database import async_session
    import shutil

    async with async_session() as db:
        result = await db.execute(select(Task).where(Task.id == task_id))
        task = result.scalar_one_or_none()
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")

        file_path = task.file_path

        await db.execute(delete(Report).where(Report.task_id == task_id))
        await db.execute(delete(Case).where(Case.task_id == task_id))
        await db.delete(task)
        await db.commit()

    pm = ProgressManager()
    pm.remove(task_id)

    upload_dir = os.path.join(UPLOAD_DIR, task_id)
    if os.path.isdir(upload_dir):
        shutil.rmtree(upload_dir, ignore_errors=True)

    return {"detail": "deleted"}


@router.get("/{task_id}/progress")
async def task_progress(task_id: str):
    pm = ProgressManager()
    state = pm.get(task_id)

    if not state:
        from app.database import async_session
        async with async_session() as db:
            result = await db.execute(select(Task).where(Task.id == task_id))
            task = result.scalar_one_or_none()
            if not task:
                raise HTTPException(status_code=404, detail="Task not found")

            state = pm.create(task_id)
            state.status = task.status
            state.total_cases = task.total_cases
            state.parsed_cases = task.total_cases
            state.labeled_cases = task.total_cases
            if task.status == "done":
                state.current_stage_detail = "全部处理完成！"
                state.reports_total = 0
                state.reports_done = 0

    async def event_generator():
        q = pm.subscribe(task_id)
        yield {"event": "progress", "data": json.dumps(state.to_dict())}

        try:
            while True:
                try:
                    data = await asyncio.wait_for(q.get(), timeout=30.0)
                    yield {"event": "progress", "data": json.dumps(data)}
                    if data.get("status") in ("done", "failed"):
                        break
                except asyncio.TimeoutError:
                    yield {"event": "keepalive", "data": ""}
        finally:
            pm.unsubscribe(task_id, q)

    return EventSourceResponse(event_generator())
