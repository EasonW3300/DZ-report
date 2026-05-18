import re
from dataclasses import dataclass, field


FIRST_LABEL_RULES: dict[str, list[re.Pattern]] = {
    "违反中央八项规定精神": [
        re.compile(r"中央八项规定"),
        re.compile(r"八项规定精神"),
        re.compile(r"四风"),
        re.compile(r"形式主义[、,]官僚主义"),
        re.compile(r"享乐主义[、,]奢靡之风"),
    ],
    "违反政治纪律": [
        re.compile(r"违反政治纪律"),
        re.compile(r"政治纪律"),
    ],
    "违反组织纪律": [
        re.compile(r"违反组织纪律"),
        re.compile(r"组织纪律"),
    ],
    "违反廉洁纪律": [
        re.compile(r"违反廉洁纪律"),
        re.compile(r"廉洁纪律"),
    ],
    "违反群众纪律": [
        re.compile(r"违反群众纪律"),
        re.compile(r"群众纪律"),
    ],
    "违反工作纪律": [
        re.compile(r"违反工作纪律"),
        re.compile(r"工作纪律"),
    ],
    "违反生活纪律": [
        re.compile(r"违反生活纪律"),
        re.compile(r"生活纪律"),
    ],
    "违反国家法律法规": [
        re.compile(r"违反国家法律法规"),
        re.compile(r"国家法律法规规定"),
        re.compile(r"刑法"),
        re.compile(r"治安管理处罚"),
        re.compile(r"道路交通安全"),
        re.compile(r"交通肇事"),
        re.compile(r"危险驾驶"),
        re.compile(r"赌博"),
        re.compile(r"开设赌场"),
    ],
}

PARENT_LABEL_MAP: dict[str, str] = {
    "违反政治纪律": "违反六大纪律",
    "违反组织纪律": "违反六大纪律",
    "违反廉洁纪律": "违反六大纪律",
    "违反群众纪律": "违反六大纪律",
    "违反工作纪律": "违反六大纪律",
    "违反生活纪律": "违反六大纪律",
}


@dataclass
class LabelExtractionResult:
    first_labels: list[str] = field(default_factory=list)
    first_label_source: dict = field(default_factory=dict)


def extract_labels_by_rules(text: str | None) -> LabelExtractionResult:
    result = LabelExtractionResult()

    if not text:
        return result

    matched_labels: set[str] = set()
    sources: dict[str, str] = {}

    for label, patterns in FIRST_LABEL_RULES.items():
        for pattern in patterns:
            if pattern.search(text):
                matched_labels.add(label)
                sources[label] = "rule"
                break

    parent_labels: set[str] = set()
    for label in matched_labels:
        parent = PARENT_LABEL_MAP.get(label)
        if parent:
            parent_labels.add(parent)

    all_labels = matched_labels | parent_labels
    result.first_labels = sorted(all_labels)
    result.first_label_source = sources

    return result


def needs_llm_verification(result: LabelExtractionResult) -> bool:
    if not result.first_labels:
        return True
    rule_only_labels = {k for k, v in result.first_label_source.items() if v == "rule"}
    has_six_disciplines = any(k in PARENT_LABEL_MAP or k == "违反六大纪律" for k in rule_only_labels)
    if has_six_disciplines:
        specific = [k for k in rule_only_labels if k in PARENT_LABEL_MAP]
        if not specific:
            return True
    return False


async def extract_labels_with_llm_fallback(
    text: str | None,
    rule_result: LabelExtractionResult | None = None,
    llm_classify_func=None,
) -> LabelExtractionResult:
    if rule_result is None:
        rule_result = extract_labels_by_rules(text)

    if not needs_llm_verification(rule_result) or llm_classify_func is None:
        return rule_result

    try:
        llm_labels = await llm_classify_func(text)
        if llm_labels:
            for label in llm_labels:
                if label not in rule_result.first_labels:
                    rule_result.first_labels.append(label)
                    rule_result.first_label_source[label] = "llm"
            rule_result.first_labels = sorted(set(rule_result.first_labels))
    except Exception:
        pass

    return rule_result
