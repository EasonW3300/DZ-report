import asyncio
import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db, async_session
from app.parsers.excel_parser import parse_excel
from app.pipeline.importer import run_import_pipeline
from app.pipeline.progress import get_progress
from app.schemas.import_ import ImportUploadResponse, ImportProgressResponse

router = APIRouter(prefix="/import", tags=["import"])


@router.post("/upload", response_model=ImportUploadResponse)
async def upload_excel(
    file: UploadFile = File(..., description="Excel案件总表文件(.xlsx)"),
    enable_llm: bool = Query(True, description="是否启用LLM增强解析"),
    db: AsyncSession = Depends(get_db),
):
    if not file.filename or not (file.filename.endswith(".xlsx") or file.filename.endswith(".xls")):
        raise HTTPException(status_code=400, detail="仅支持Excel文件(.xlsx/.xls)")

    try:
        file_bytes = await file.read()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"文件读取失败: {str(e)}")

    try:
        rows, meta = parse_excel(file_bytes)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Excel解析失败: {str(e)}")

    if not rows:
        raise HTTPException(status_code=400, detail="Excel文件为空或无有效数据行")

    task_id = str(uuid.uuid4())

    asyncio.create_task(
        run_import_pipeline(
            rows=rows,
            db_session_factory=async_session,
            task_id=task_id,
            enable_llm=enable_llm,
        )
    )

    return ImportUploadResponse(
        task_id=task_id,
        total_rows=meta["total_rows"],
        columns_found=meta["columns_found"],
        columns_unmapped=meta["columns_unmapped"],
        message=f"已提交导入任务，共{meta['total_rows']}条案件待解析",
    )


@router.get("/progress/{task_id}", response_model=ImportProgressResponse)
async def get_import_progress(task_id: str):
    progress = await get_progress(task_id)
    if not progress:
        raise HTTPException(status_code=404, detail=f"任务 {task_id} 不存在或已过期")

    total = progress.total or 1
    done = progress.parsed + progress.failed + progress.skipped
    percent = round(done / total * 100, 1) if total > 0 else 0

    return ImportProgressResponse(
        task_id=progress.task_id,
        total=progress.total,
        parsed=progress.parsed,
        failed=progress.failed,
        skipped=progress.skipped,
        status=progress.status,
        current_batch=progress.current_batch,
        errors=progress.errors[:20],
        progress_percent=percent,
    )
