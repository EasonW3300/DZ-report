from datetime import date, datetime
from pydantic import BaseModel, Field


class ImportUploadResponse(BaseModel):
    task_id: str = Field(..., description="导入任务ID")
    total_rows: int = Field(..., description="Excel总行数")
    columns_found: list[str] = Field(..., description="识别到的Excel列名")
    columns_unmapped: list[str] = Field(default_factory=list, description="未映射的Excel列名")
    message: str = Field(..., description="提示信息")


class ImportProgressResponse(BaseModel):
    task_id: str = Field(..., description="导入任务ID")
    total: int = Field(..., description="总案件数")
    parsed: int = Field(..., description="已解析数")
    failed: int = Field(..., description="失败数")
    skipped: int = Field(..., description="跳过数（重复）")
    status: str = Field(..., description="任务状态: pending/running/completed")
    current_batch: int = Field(0, description="当前批次")
    errors: list[dict] = Field(default_factory=list, description="错误记录")
    progress_percent: float = Field(0, description="进度百分比")
