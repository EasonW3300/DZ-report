import re
from dataclasses import dataclass
from datetime import date
from typing import Optional


@dataclass
class PersonalInfo:
    age: Optional[int] = None
    age_group: Optional[str] = None
    education: Optional[str] = None
    education_level: Optional[int] = None
    position: Optional[str] = None
    rank: Optional[str] = None


AGE_GROUP_RANGES = [
    (0, 25, "25岁以下"),
    (25, 35, "25-35"),
    (35, 45, "35-45"),
    (45, 55, "45-55"),
    (55, 200, "55岁以上"),
]

EDUCATION_LEVEL_MAP: dict[str, int] = {
    "小学": 1,
    "初中": 2,
    "高中": 3,
    "中专": 3,
    "中技": 3,
    "职高": 3,
    "大专": 4,
    "专科": 4,
    "本科": 5,
    "大学": 5,
    "学士": 5,
    "硕士": 6,
    "研究生": 6,
    "博士": 7,
}

BIRTH_DATE_PATTERNS = [
    re.compile(r"(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日\s*出生"),
    re.compile(r"出生[于]?(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日"),
    re.compile(r"(\d{4})[./-](\d{1,2})[./-](\d{1,2})\s*出生"),
]

EDUCATION_PATTERNS = [
    re.compile(r"(博士|硕士|研究生|本科|大学|大专|专科|中专|中技|职高|高中|初中|小学)\s*文?化?程?度?"),
    re.compile(r"文[化学]程度[：:]?\s*(博士|硕士|研究生|本科|大学|大专|专科|中专|中技|职高|高中|初中|小学)"),
    re.compile(r"学历[：:]?\s*(博士|硕士|研究生|本科|大学|大专|专科|中专|中技|职高|高中|初中|小学)"),
]

POSITION_PATTERNS = [
    re.compile(r"(?:现任|担任|职务[：:]?)\s*([^，,。.；;\n]{2,30}?)(?:[，,。.；;]|$)"),
    re.compile(r"(?:工作单位及职务|单位及职务)[：:]?\s*([^，,。.；;\n]{2,50}?)(?:[，,。.；;]|$)"),
]

RANK_PATTERNS = [
    re.compile(r"(?:职级|级别)[：:]?\s*([^，,。.；;\n]{2,20}?)(?:[，,。.；;]|$)"),
]


def _calc_age(birth_year: int, birth_month: int, birth_day: int, reference_date: date | None = None) -> int:
    ref = reference_date or date.today()
    age = ref.year - birth_year
    if (ref.month, ref.day) < (birth_month, birth_day):
        age -= 1
    return max(age, 0)


def _map_age_group(age: int) -> str:
    for low, high, label in AGE_GROUP_RANGES:
        if low <= age < high:
            return label
    return "55岁以上"


def _map_education_level(education: str | None) -> int | None:
    if not education:
        return None
    for key, level in EDUCATION_LEVEL_MAP.items():
        if key in education:
            return level
    return None


def extract_birth_date(text: str | None) -> tuple[int, int, int] | None:
    if not text:
        return None
    for pattern in BIRTH_DATE_PATTERNS:
        match = pattern.search(text)
        if match:
            try:
                return int(match.group(1)), int(match.group(2)), int(match.group(3))
            except (ValueError, IndexError):
                continue
    return None


def extract_education(text: str | None) -> str | None:
    if not text:
        return None
    for pattern in EDUCATION_PATTERNS:
        match = pattern.search(text)
        if match:
            return match.group(1)
    return None


def extract_position(text: str | None) -> str | None:
    if not text:
        return None
    for pattern in POSITION_PATTERNS:
        match = pattern.search(text)
        if match:
            return match.group(1).strip()
    return None


def extract_rank(text: str | None) -> str | None:
    if not text:
        return None
    for pattern in RANK_PATTERNS:
        match = pattern.search(text)
        if match:
            return match.group(1).strip()
    return None


def extract_personal_info(
    hearing_report: str | None,
    personal_info_text: str | None = None,
    reference_date: date | None = None,
) -> PersonalInfo:
    info = PersonalInfo()

    search_text = personal_info_text or hearing_report
    if not search_text:
        return info

    birth = extract_birth_date(search_text)
    if birth:
        info.age = _calc_age(birth[0], birth[1], birth[2], reference_date)
        info.age_group = _map_age_group(info.age)

    info.education = extract_education(search_text)
    info.education_level = _map_education_level(info.education)

    info.position = extract_position(search_text)
    info.rank = extract_rank(search_text)

    return info
