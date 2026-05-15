import uuid
from datetime import datetime, date
from sqlalchemy import String, Integer, Float, Text, Date, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class Case(Base):
    __tablename__ = "cases"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    case_id: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)

    region: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    age_group: Mapped[str | None] = mapped_column(String(20), nullable=True)
    education: Mapped[str | None] = mapped_column(String(50), nullable=True)
    education_level: Mapped[int | None] = mapped_column(Integer, nullable=True)
    position: Mapped[str | None] = mapped_column(String(200), nullable=True)
    rank: Mapped[str | None] = mapped_column(String(100), nullable=True)

    filing_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    case_source: Mapped[str | None] = mapped_column(String(200), nullable=True)
    closing_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    party_discipline: Mapped[str | None] = mapped_column(String(100), nullable=True)
    administrative_penalty: Mapped[str | None] = mapped_column(String(100), nullable=True)
    organizational_measure: Mapped[str | None] = mapped_column(String(200), nullable=True)

    first_labels: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    second_labels: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    amount_involved: Mapped[float | None] = mapped_column(Float, nullable=True)
    punishment: Mapped[str | None] = mapped_column(String(100), nullable=True)

    brief_facts: Mapped[str | None] = mapped_column(Text, nullable=True)
    hearing_report: Mapped[str | None] = mapped_column(Text, nullable=True)
    investigation_report: Mapped[str | None] = mapped_column(Text, nullable=True)
    filing_report: Mapped[str | None] = mapped_column(Text, nullable=True)

    violation_facts_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    problem_summary: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    first_label_source: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    detention_start: Mapped[date | None] = mapped_column(Date, nullable=True)
    detention_end: Mapped[date | None] = mapped_column(Date, nullable=True)
    prosecution_transfer_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    raw_unit_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    raw_violation_behavior: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw_duty_violation: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw_other_violation: Mapped[str | None] = mapped_column(Text, nullable=True)

    parse_status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    parse_error: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)


class RegionMapping(Base):
    __tablename__ = "region_mappings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    standard_name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    region_type: Mapped[str] = mapped_column(String(20), nullable=False)
    aliases: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    group_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
