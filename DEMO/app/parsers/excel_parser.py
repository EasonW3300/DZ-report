from __future__ import annotations

import io
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional, Tuple, List, Dict

import pandas as pd


EXCEL_COLUMN_MAPPING: dict[str, str] = {
    "序号": "case_id",
    "编号": "case_id",
    "填报单位名称": "raw_unit_name",
    "姓名": "name",
    "被调查人": "name",
    "工作单位及职务": "position",
    "立案时间": "filing_date",
    "结案时间": "closing_date",
    "案件来源": "case_source",
    "党纪处分": "party_discipline",
    "政务处分": "administrative_penalty",
    "组织措施": "organizational_measure",
    "违纪行为": "raw_violation_behavior",
    "职务违法犯罪行为": "raw_duty_violation",
    "其他违法犯罪行为": "raw_other_violation",
    "审理报告": "hearing_report",
    "审查调查报告": "investigation_report",
    "立案报告": "filing_report",
    "简要案情": "brief_facts",
    "职级": "rank",
    "留置起始时间": "detention_start",
    "留置结束时间": "detention_end",
    "移送检察机关时间": "prosecution_transfer_date",
}


@dataclass
class RawCaseRow:
    row_index: int
    data: dict = field(default_factory=dict)


def _safe_str(value) -> str | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    s = str(value).strip()
    return s if s else None


def _safe_date(value) -> date | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, (datetime, date)):
        return value if isinstance(value, date) else value.date()
    if isinstance(value, str):
        s = value.strip()
        if not s:
            return None
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%Y/%m/%d", "%Y年%m月%d日", "%Y.%m.%d"):
            try:
                return datetime.strptime(s, fmt).date()
            except ValueError:
                continue
    if isinstance(value, (int, float)):
        try:
            ts = pd.Timestamp("1899-12-30") + pd.Timedelta(days=int(value))
            return ts.date()
        except (ValueError, OverflowError):
            pass
    return None


def _build_column_mapping(df_columns: list[str]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for col in df_columns:
        col_stripped = col.strip()
        if col_stripped in EXCEL_COLUMN_MAPPING:
            mapping[col] = EXCEL_COLUMN_MAPPING[col_stripped]
    return mapping


def parse_excel(file_bytes: bytes, sheet_name: int | str = 0) -> tuple[list[RawCaseRow], dict]:
    df = pd.read_excel(
        io.BytesIO(file_bytes),
        sheet_name=sheet_name,
        dtype=str,
        engine="openpyxl",
    )

    col_mapping = _build_column_mapping(df.columns.tolist())

    date_fields = {
        "filing_date", "closing_date", "detention_start",
        "detention_end", "prosecution_transfer_date",
    }

    rows: list[RawCaseRow] = []
    for idx, pd_row in df.iterrows():
        row_data: dict = {}
        for excel_col, model_field in col_mapping.items():
            raw_val = pd_row.get(excel_col)
            if model_field in date_fields:
                row_data[model_field] = _safe_date(raw_val)
            else:
                row_data[model_field] = _safe_str(raw_val)

        rows.append(RawCaseRow(row_index=int(idx), data=row_data))

    meta = {
        "total_rows": len(rows),
        "columns_found": list(col_mapping.keys()),
        "columns_mapped": col_mapping,
        "columns_unmapped": [
            c for c in df.columns.tolist()
            if c.strip() not in EXCEL_COLUMN_MAPPING
        ],
    }
    return rows, meta


def validate_raw_row(row: RawCaseRow) -> list[str]:
    errors: list[str] = []
    data = row.data

    if not data.get("name"):
        errors.append("姓名为空")
    if not data.get("raw_unit_name"):
        errors.append("填报单位名称为空")
    if not data.get("hearing_report"):
        errors.append("审理报告为空")

    return errors
