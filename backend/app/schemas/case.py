from datetime import date, datetime
from pydantic import BaseModel, Field


class CaseCreate(BaseModel):
    case_id: str = Field(..., description="案件唯一标识")
    region: str = Field(..., description="区域")
    name: str = Field(..., description="被调查人姓名")
    age: int | None = Field(None, description="年龄")
    age_group: str | None = Field(None, description="年龄段")
    education: str | None = Field(None, description="学历")
    education_level: int | None = Field(None, description="学历等级")
    position: str | None = Field(None, description="工作单位及职务")
    rank: str | None = Field(None, description="职级")
    filing_date: date | None = Field(None, description="立案时间")
    case_source: str | None = Field(None, description="案件来源")
    closing_date: date | None = Field(None, description="结案时间")
    party_discipline: str | None = Field(None, description="党纪处分")
    administrative_penalty: str | None = Field(None, description="政务处分")
    organizational_measure: str | None = Field(None, description="组织措施")
    first_labels: list[str] | None = Field(None, description="一级标签")
    second_labels: dict | None = Field(None, description="二级标签")
    amount_involved: float | None = Field(None, description="涉案金额")
    punishment: str | None = Field(None, description="处分结果")
    brief_facts: str | None = Field(None, description="简要案情")
    hearing_report: str | None = Field(None, description="审理报告原文")
    investigation_report: str | None = Field(None, description="审查调查报告")
    filing_report: str | None = Field(None, description="立案报告")
    violation_facts_summary: str | None = Field(None, description="违纪事实摘要")
    problem_summary: list[str] | None = Field(None, description="问题归纳")
    first_label_source: dict | None = Field(None, description="一级标签来源")
    detention_start: date | None = Field(None, description="留置起始时间")
    detention_end: date | None = Field(None, description="留置结束时间")
    prosecution_transfer_date: date | None = Field(None, description="移送检察机关时间")
    raw_unit_name: str | None = Field(None, description="原始填报单位名称")
    raw_violation_behavior: str | None = Field(None, description="原始违纪行为字段")
    raw_duty_violation: str | None = Field(None, description="原始职务违法犯罪行为字段")
    raw_other_violation: str | None = Field(None, description="原始其他违法犯罪行为字段")
    parse_status: str = Field("pending", description="解析状态: pending/completed/failed")
    parse_error: str | None = Field(None, description="解析错误信息")


class CaseUpdate(BaseModel):
    age: int | None = None
    age_group: str | None = None
    education: str | None = None
    education_level: int | None = None
    position: str | None = None
    rank: str | None = None
    filing_date: date | None = None
    case_source: str | None = None
    closing_date: date | None = None
    party_discipline: str | None = None
    administrative_penalty: str | None = None
    organizational_measure: str | None = None
    first_labels: list[str] | None = None
    second_labels: dict | None = None
    amount_involved: float | None = None
    punishment: str | None = None
    brief_facts: str | None = None
    hearing_report: str | None = None
    investigation_report: str | None = None
    filing_report: str | None = None
    violation_facts_summary: str | None = None
    problem_summary: list[str] | None = None
    first_label_source: dict | None = None
    detention_start: date | None = None
    detention_end: date | None = None
    prosecution_transfer_date: date | None = None
    parse_status: str | None = None
    parse_error: str | None = None


class CaseResponse(BaseModel):
    id: str
    case_id: str
    region: str
    name: str
    age: int | None
    age_group: str | None
    education: str | None
    education_level: int | None
    position: str | None
    rank: str | None
    filing_date: date | None
    case_source: str | None
    closing_date: date | None
    party_discipline: str | None
    administrative_penalty: str | None
    organizational_measure: str | None
    first_labels: list[str] | None
    second_labels: dict | None
    amount_involved: float | None
    punishment: str | None
    brief_facts: str | None
    hearing_report: str | None
    violation_facts_summary: str | None
    problem_summary: list[str] | None
    first_label_source: dict | None
    parse_status: str
    parse_error: str | None
    raw_unit_name: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CaseListResponse(BaseModel):
    total: int
    items: list[CaseResponse]
    page: int
    page_size: int


class RegionMappingCreate(BaseModel):
    standard_name: str = Field(..., description="标准区域名称")
    region_type: str = Field(..., description="区域类型: town/office")
    aliases: list[str] | None = Field(None, description="别名列表")
    group_name: str | None = Field(None, description="分组名称")
    sort_order: int = Field(0, description="排序序号")


class RegionMappingResponse(BaseModel):
    id: str
    standard_name: str
    region_type: str
    aliases: list[str] | None
    group_name: str | None
    sort_order: int

    model_config = {"from_attributes": True}
