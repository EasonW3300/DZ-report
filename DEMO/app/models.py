"""
ORM 数据模型——对应 MySQL 三张核心表：tasks / cases / reports。

表关系说明：
- Task（任务）：一次 Excel 上传对应一条任务记录，包含处理状态和统计
- Case（案件）：从 Excel 每行解析出的单个案件，30+ 维度字段
  - 基础信息：姓名、单位、职务、职级、地区、立案年份
  - 六大纪律：6个 SMALLINT 字段（0/1），来自 LLM 打标
  - 八项规定/职务犯罪/其他违规类型：各 1 个 SMALLINT 字段
  - 金额相关：总金额 DECIMAL(12,2)、金额区间、是否涉及金额
  - 审理报告原文：TEXT 字段，LLM 打标的输入源
  - 打标元数据：label_raw_output（LLM原始输出）、label_status
- Report（报告）：按任务+地区分组生成的 4 章报告
  - chapter1~4：四章独立内容
  - full_report：拼接好的完整报告
  - 状态：pending/generating/done/skipped（无案件）/failed
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import String, Integer, Text, DateTime, SmallInteger, DECIMAL, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class Task(Base):
    """任务表——记录每次 Excel 上传的处理状态。"""
    __tablename__ = "tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")  # pending/parsing/labeling/generating/done/failed
    total_cases: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)


class Case(Base):
    """案件表——核心数据表，存储解析后的案件详细信息（30+维度字段）。

    字段分组：
    - 基础信息：region, name, unit, position, rank_type, case_source, filing_year
    - 审理报告原文：hearing_report (TEXT), raw_data (JSON)
    - 个人信息打标：is_leader, age_group, violation_duration 等
    - 六大纪律：political/organizational/integrity/mass/work/life_discipline (0/1)
    - 八项规定及四风：eight_point_regulations, formalism, bureaucratism
    - 职务犯罪类型：corruption_bribery_crime, malfeasance_crime, other_duty_crime
    - 其他违规类型：violate_laws_regulations, mass_micro_corruption, damage_business_env, other_violation_type
    - 行为与金额：specific_behavior, violation_field, involve_amount, total_amount, amount_range
    - 人员层级与职务类别：personnel_level, position_category
    - 三大类标记：has_discipline_violation, has_duty_crime, has_other_crime, violation_count_type
    - 结构化罪名：discipline_violations_l1/l2, duty_crimes_l1/l2, other_crimes_l1/l2
    - 八项规定结构化：eight_regulations_violated, eight_regulations_subtype
    - 案例描述：case_summary
    - 发案时间与年龄：incident_year, incident_age, incident_age_group
    - 行为时间段：behavior_start_year, behavior_end_year, behavior_duration_years
    - 违纪违法领域多选：violation_fields
    - 金额区间新定义：amount_tier
    - 案件处理：party_discipline_penalty, voluntary_confession, refund_compensation
    - 打标元数据：label_raw_output (LLM原始输出), label_status
    """
    __tablename__ = "cases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    processing_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # Excel中的行序号

    # ---- 基础信息 ----
    region: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    unit: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    position: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    rank_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    case_source: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    party_discipline_penalty: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    filing_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # ---- 审理报告原文（LLM打标的输入源）----
    hearing_report: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    raw_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)  # Excel行原始JSON

    # ---- 个人信息维度（LLM打标结果）----
    is_leader: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)     # 是否一把手
    age_group: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    violation_start_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    violation_end_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    violation_duration: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # 违纪持续时间(年)
    time_segment: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)

    # ---- 六大纪律（0/1标记）----
    political_discipline: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    organizational_discipline: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    integrity_discipline: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    mass_discipline: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    work_discipline: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    life_discipline: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)

    # ---- 八项规定及四风 ----
    eight_point_regulations: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    formalism: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)      # 形式主义
    bureaucratism: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)  # 官僚主义

    # ---- 职务犯罪类型 ----
    corruption_bribery_crime: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    malfeasance_crime: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    other_duty_crime: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)

    # ---- 其他违规类型 ----
    violate_laws_regulations: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    mass_micro_corruption: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)   # 群众身边不正之风
    damage_business_env: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)    # 损害营商环境
    other_violation_type: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)

    # ---- 行为详情 ----
    specific_behavior: Mapped[Optional[str]] = mapped_column(Text, nullable=True)       # 具体违纪行为描述
    violation_field: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # 违纪领域
    abuse_position: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0) # 是否利用职务便利

    # ---- 金额相关 ----
    involve_amount: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0) # 是否涉及金额
    total_amount: Mapped[Optional[float]] = mapped_column(DECIMAL(12, 2), nullable=True)  # 涉案总金额
    amount_range: Mapped[Optional[str]] = mapped_column(Text, nullable=True)              # 金额区间

    # ---- 人员层级与职务类别（新增）----
    personnel_level: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)       # 村级/乡级
    position_category: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)     # 正职/副职/普通工作人员

    # ---- 三大类标记（新增）----
    has_discipline_violation: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    has_duty_crime: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    has_other_crime: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    violation_count_type: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)  # 单项/多项

    # ---- 结构化罪名（新增，逗号分隔）----
    discipline_violations_l1: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    discipline_violations_l2: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    duty_crimes_l1: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    duty_crimes_l2: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    other_crimes_l1: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    other_crimes_l2: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # ---- 八项规定结构化（新增）----
    eight_regulations_violated: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    eight_regulations_subtype: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # ---- 案例描述（新增）----
    case_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # ---- 发案时间与年龄（新增）----
    incident_year: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    incident_age: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    incident_age_group: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    # ---- 行为时间段（新增）----
    behavior_start_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    behavior_end_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    behavior_duration_years: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # ---- 违纪违法领域多选（新增）----
    violation_fields: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # 逗号分隔

    # ---- 金额区间新定义（新增）----
    amount_tier: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)  # 数额较大/巨大/特别巨大

    # ---- 案件处理 ----
    voluntary_confession: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)  # 是否主动交代
    refund_compensation: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)   # 是否退缴退赔

    # ---- 打标元数据 ----
    label_raw_output: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # LLM打标原始输出（|||分隔符格式）
    label_status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")  # pending/done/failed

    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)


class Report(Base):
    """报告表——按任务+地区分组，每个地区生成一份4章报告。"""
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_id: Mapped[str] = mapped_column(String(36), nullable=False)
    region: Mapped[str] = mapped_column(String(50), nullable=False)  # 19个乡镇/办事处之一
    chapter1: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # 第一章：总体情况分析
    chapter2: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # 第二章：案件类型分析
    chapter3: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # 第三章：案件特点总结
    chapter4: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # 第四章：廉政教育意见建议
    full_report: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # 完整拼接报告
    case_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")  # pending/generating/done/skipped/failed
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
