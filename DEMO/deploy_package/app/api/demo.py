import os
import uuid

from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel, Field

router = APIRouter(tags=["demo"])

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


class UploadResponse(BaseModel):
    url: str = Field(..., description="Excel文件下载URL")
    filename: str = Field(..., description="原始文件名")


class SummaryRequest(BaseModel):
    excel_url: str = Field(..., description="Excel案件总表下载地址")
    user_query: str = Field(..., description="用户要求，如：帮我对那大镇进行总结案例的输出")


class SummaryResponse(BaseModel):
    success: bool = Field(..., description="是否成功")
    region: str | None = Field(None, description="识别到的目标镇名")
    total_cases: int | None = Field(None, description="该镇案件总数")
    report: str | None = Field(None, description="纯文本总结案例报告")
    error: str | None = Field(None, description="错误信息")


@router.get("/health")
async def health_check():
    return {"status": "ok"}


@router.post("/upload", response_model=UploadResponse)
async def upload_excel(file: UploadFile = File(..., description="Excel案件总表文件")):
    if not file.filename or not (file.filename.endswith(".xlsx") or file.filename.endswith(".xls")):
        raise HTTPException(status_code=400, detail="仅支持Excel文件(.xlsx/.xls)")

    ext = ".xlsx" if file.filename.endswith(".xlsx") else ".xls"
    file_id = f"{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(UPLOAD_DIR, file_id)

    content = await file.read()
    with open(file_path, "wb") as f:
        f.write(content)

    url = f"/uploads/{file_id}"

    return UploadResponse(url=url, filename=file.filename)


@router.post("/summary", response_model=SummaryResponse)
async def generate_summary(request: SummaryRequest):
    from app.pipeline.demo_pipeline import run_demo_pipeline
    try:
        result = await run_demo_pipeline(
            excel_url=request.excel_url,
            user_query=request.user_query,
        )
        return SummaryResponse(
            success=True,
            region=result["region"],
            total_cases=result["total_cases"],
            report=result["report"],
        )
    except ValueError as e:
        return SummaryResponse(success=False, error=str(e))
    except Exception as e:
        return SummaryResponse(success=False, error=f"内部错误：{str(e)}")
