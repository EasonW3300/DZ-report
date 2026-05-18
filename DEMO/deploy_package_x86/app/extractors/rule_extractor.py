import re
from dataclasses import dataclass, field
from app.core.region import extract_region


@dataclass
class RuleExtractionResult:
    region: str | None = None
    amount_involved: float | None = None
    punishment: str | None = None
    second_labels: dict | None = None
    raw_unit_name: str | None = None
    raw_violation_behavior: str | None = None
    raw_duty_violation: str | None = None
    raw_other_violation: str | None = None


AMOUNT_PATTERNS = [
    re.compile(r"涉案金额[：:]?\s*(\d+(?:\.\d+)?)\s*万?元"),
    re.compile(r"涉案(\d+(?:\.\d+)?)\s*万?元"),
    re.compile(r"收受[^\d]*?(\d+(?:\.\d+)?)\s*万?元"),
    re.compile(r"贪污[^\d]*?(\d+(?:\.\d+)?)\s*万?元"),
    re.compile(r"受贿[^\d]*?(\d+(?:\.\d+)?)\s*万?元"),
    re.compile(r"挪用[^\d]*?(\d+(?:\.\d+)?)\s*万?元"),
    re.compile(r"侵占[^\d]*?(\d+(?:\.\d+)?)\s*万?元"),
    re.compile(r"(\d+(?:\.\d+)?)\s*万元"),
    re.compile(r"(\d+(?:\.\d+)?)\s*元"),
]

WAN_YUAN_PATTERN = re.compile(r"万")


def extract_region_from_raw(raw_unit_name: str | None) -> str | None:
    if not raw_unit_name:
        return None
    return extract_region(raw_unit_name)


def extract_amount(text: str | None) -> float | None:
    if not text:
        return None

    search_texts = []
    if text:
        search_texts.append(text)

    for pattern in AMOUNT_PATTERNS:
        for search_text in search_texts:
            match = pattern.search(search_text)
            if match:
                amount_str = match.group(1)
                try:
                    amount = float(amount_str)
                    full_match = match.group(0)
                    if WAN_YUAN_PATTERN.search(full_match):
                        return amount * 10000
                    if amount < 1000:
                        return amount * 10000
                    return amount
                except ValueError:
                    continue
    return None


def extract_punishment(
    party_discipline: str | None,
    administrative_penalty: str | None,
    organizational_measure: str | None,
) -> str | None:
    parts = []
    if party_discipline and party_discipline.strip():
        parts.append(f"党纪处分：{party_discipline.strip()}")
    if administrative_penalty and administrative_penalty.strip():
        parts.append(f"政务处分：{administrative_penalty.strip()}")
    if organizational_measure and organizational_measure.strip():
        parts.append(f"组织措施：{organizational_measure.strip()}")
    return "；".join(parts) if parts else None


def extract_second_labels(
    raw_violation_behavior: str | None,
    raw_duty_violation: str | None,
    raw_other_violation: str | None,
) -> dict:
    labels: dict = {}

    if raw_violation_behavior and raw_violation_behavior.strip():
        items = [s.strip() for s in re.split(r"[，,；;、\n]", raw_violation_behavior.strip()) if s.strip()]
        if items:
            labels["违纪行为"] = items

    if raw_duty_violation and raw_duty_violation.strip():
        items = [s.strip() for s in re.split(r"[，,；;、\n]", raw_duty_violation.strip()) if s.strip()]
        if items:
            labels["职务违法犯罪行为"] = items

    if raw_other_violation and raw_other_violation.strip():
        items = [s.strip() for s in re.split(r"[，,；;、\n]", raw_other_violation.strip()) if s.strip()]
        if items:
            labels["其他违法犯罪行为"] = items

    return labels if labels else None


def extract_by_rules(row_data: dict) -> RuleExtractionResult:
    result = RuleExtractionResult()

    raw_unit_name = row_data.get("raw_unit_name")
    result.raw_unit_name = raw_unit_name
    result.region = extract_region_from_raw(raw_unit_name)

    hearing_report = row_data.get("hearing_report")
    brief_facts = row_data.get("brief_facts")
    search_text = " ".join(filter(None, [hearing_report, brief_facts]))
    result.amount_involved = extract_amount(search_text)

    result.punishment = extract_punishment(
        row_data.get("party_discipline"),
        row_data.get("administrative_penalty"),
        row_data.get("organizational_measure"),
    )

    result.raw_violation_behavior = row_data.get("raw_violation_behavior")
    result.raw_duty_violation = row_data.get("raw_duty_violation")
    result.raw_other_violation = row_data.get("raw_other_violation")
    result.second_labels = extract_second_labels(
        result.raw_violation_behavior,
        result.raw_duty_violation,
        result.raw_other_violation,
    )

    return result
