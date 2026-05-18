import re
from dataclasses import dataclass


@dataclass
class HearingReportSections:
    main_facts: str | None = None
    personal_info_text: str | None = None
    full_text: str | None = None


SECTION_PATTERNS = [
    re.compile(r"一[、.．]\s*主要违纪事实"),
    re.compile(r"一[、.．]\s*违纪事实"),
    re.compile(r"一[、.．]\s*主要违法事实"),
    re.compile(r"一[、.．]\s*违法事实"),
    re.compile(r"一[、.．]\s*主要事实"),
]

NEXT_SECTION_PATTERNS = [
    re.compile(r"二[、.．]\s*"),
    re.compile(r"三[、.．]\s*"),
    re.compile(r"四[、.．]\s*"),
    re.compile(r"五[、.．]\s*"),
    re.compile(r"上述"),
    re.compile(r"综上"),
    re.compile(r"以上"),
]

PERSONAL_INFO_END_PATTERNS = [
    re.compile(r"一[、.．]\s*"),
    re.compile(r"经查"),
    re.compile(r"现查明"),
    re.compile(r"查明"),
]


def extract_main_facts(text: str | None) -> str | None:
    if not text:
        return None

    start_pos = None
    for pattern in SECTION_PATTERNS:
        match = pattern.search(text)
        if match:
            start_pos = match.end()
            break

    if start_pos is None:
        return None

    end_pos = len(text)
    for pattern in NEXT_SECTION_PATTERNS:
        match = pattern.search(text, start_pos)
        if match and match.start() < end_pos:
            end_pos = match.start()

    result = text[start_pos:end_pos].strip()
    return result if result else None


def extract_personal_info_text(text: str | None) -> str | None:
    if not text:
        return None

    end_pos = len(text)
    for pattern in PERSONAL_INFO_END_PATTERNS:
        match = pattern.search(text)
        if match and match.start() > 0:
            end_pos = min(end_pos, match.start())

    result = text[:end_pos].strip()
    return result if result else None


def parse_hearing_report(text: str | None) -> HearingReportSections:
    if not text:
        return HearingReportSections()

    main_facts = extract_main_facts(text)
    personal_info_text = extract_personal_info_text(text)

    return HearingReportSections(
        main_facts=main_facts,
        personal_info_text=personal_info_text,
        full_text=text,
    )
