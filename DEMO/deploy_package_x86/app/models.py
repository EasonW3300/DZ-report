from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import String, Integer, Text, DateTime, SmallInteger, DECIMAL, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    total_cases: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)


class Case(Base):
    __tablename__ = "cases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    processing_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    region: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    unit: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    position: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    rank_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    case_source: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    party_discipline_penalty: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    filing_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    hearing_report: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    raw_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    is_leader: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    age_group: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    violation_start_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    violation_end_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    violation_duration: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    time_segment: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    political_discipline: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    organizational_discipline: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    integrity_discipline: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    mass_discipline: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    work_discipline: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    life_discipline: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    eight_point_regulations: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    formalism: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    bureaucratism: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    corruption_bribery_crime: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    malfeasance_crime: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    other_duty_crime: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    violate_laws_regulations: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    mass_micro_corruption: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    damage_business_env: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    other_violation_type: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    specific_behavior: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    violation_field: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    abuse_position: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    involve_amount: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    total_amount: Mapped[Optional[float]] = mapped_column(DECIMAL(12, 2), nullable=True)
    amount_range: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    voluntary_confession: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    refund_compensation: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)

    label_raw_output: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    label_status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")

    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_id: Mapped[str] = mapped_column(String(36), nullable=False)
    region: Mapped[str] = mapped_column(String(50), nullable=False)
    chapter1: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    chapter2: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    chapter3: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    chapter4: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    full_report: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    case_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
