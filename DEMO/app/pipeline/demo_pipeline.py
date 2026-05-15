import asyncio
import logging
import os
import tempfile
from dataclasses import dataclass, field, asdict

import httpx

from app.config import get_settings
from app.core.region import extract_region, ALL_REGIONS
from app.parsers.excel_parser import parse_excel, validate_raw_row, RawCaseRow
from app.parsers.hearing_parser import parse_hearing_report
from app.parsers.personal_info import extract_personal_info
from app.extractors.rule_extractor import extract_by_rules
from app.extractors.label_extractor import extract_labels_by_rules, extract_labels_with_llm_fallback
from app.llm.summary_generator import extract_with_llm, LLMExtractionResult
from app.llm.base import create_heavy_llm, call_llm_with_retry

logger = logging.getLogger(__name__)


TOWN_SUMMARY_PROMPT = """你是一名纪委案件分析专家。请根据以下{region}的案件数据，生成一份完整的镇级违纪违法案件总结报告。

报告要求：
1. 使用纯文本格式，不要使用Markdown或HTML标记
2. 使用中文数字编号章节（一、二、三、四）
3. 段落间用换行分隔
4. 语言严谨、客观，符合纪委工作文风
5. 数据必须准确，不要编造案件数据中没有的信息

报告框架：

一、基本情况
- 案件总数、时间跨度
- 涉及人员概况（职务分布等）
- 案件总体特征

二、主要违纪违法问题
- 按违纪类型分类统计（违反中央八项规定精神、违反六大纪律、违反国家法律法规）
- 列出各类问题数量和占比
- 分析突出问题

三、典型案例
- 选取2-3个代表性案例
- 每个案例包含：姓名、职务、违纪事实摘要、处分结果
- 案例应具有代表性和教育意义

四、问题分析与建议
- 归纳共性风险和制度漏洞
- 提出针对性整改建议
- 建议应具体、可操作，避免泛泛而谈

{region}案件数据：
{cases_data}

请直接输出报告内容，不要添加标题行或其他格式标记。"""


@dataclass
class ParsedCase:
    case_id: str = ""
    region: str = ""
    name: str = ""
    age: int | None = None
    age_group: str | None = None
    education: str | None = None
    education_level: int | None = None
    position: str | None = None
    rank: str | None = None
    filing_date: str | None = None
    party_discipline: str | None = None
    administrative_penalty: str | None = None
    organizational_measure: str | None = None
    first_labels: list[str] = field(default_factory=list)
    second_labels: dict | None = None
    amount_involved: float | None = None
    punishment: str | None = None
    brief_facts: str | None = None
    violation_facts_summary: str | None = None
    problem_summary: list[str] = field(default_factory=list)
    first_label_source: dict | None = None
    raw_unit_name: str | None = None


def extract_target_region(user_query: str) -> str | None:
    if not user_query:
        return None
    return extract_region(user_query)


async def download_excel(excel_url: str) -> bytes:
    if excel_url.startswith("/uploads/"):
        upload_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads")
        filename = os.path.basename(excel_url)
        file_path = os.path.join(upload_dir, filename)
        if not os.path.exists(file_path):
            raise ValueError(f"文件不存在：{excel_url}")
        with open(file_path, "rb") as f:
            return f.read()

    async with httpx.AsyncClient(timeout=60, follow_redirects=True) as client:
        try:
            response = await client.get(excel_url)
            response.raise_for_status()
            return response.content
        except httpx.HTTPStatusError as e:
            raise ValueError(f"下载Excel失败，HTTP状态码：{e.response.status_code}")
        except httpx.RequestError as e:
            raise ValueError(f"无法下载Excel文件：{str(e)}")


async def parse_case_in_memory(row: RawCaseRow, enable_llm: bool = True) -> ParsedCase:
    row_data = row.data
    rule_result = extract_by_rules(row_data)

    hearing_text = row_data.get("hearing_report")
    hearing_sections = parse_hearing_report(hearing_text)

    personal_info = extract_personal_info(
        hearing_report=hearing_text,
        personal_info_text=hearing_sections.personal_info_text,
    )

    label_result = extract_labels_by_rules(hearing_sections.main_facts or hearing_text)

    llm_result = LLMExtractionResult()
    if enable_llm:
        try:
            label_result = await extract_labels_with_llm_fallback(
                hearing_sections.main_facts or hearing_text,
                rule_result=label_result,
                llm_classify_func=None,
            )
            llm_result = await extract_with_llm(
                hearing_report=hearing_text,
                main_facts=hearing_sections.main_facts,
            )
        except Exception as e:
            logger.warning(f"行{row.row_index} LLM提取失败: {e}")

    rule_labels = set(label_result.first_labels)
    llm_labels = set(llm_result.first_labels)
    merged_labels = sorted(rule_labels | llm_labels)

    merged_sources = {}
    merged_sources.update(label_result.first_label_source)
    merged_sources.update(llm_result.first_label_source)

    case_id = row_data.get("case_id") or f"ROW-{row.row_index}"
    filing_date = row_data.get("filing_date")
    filing_date_str = str(filing_date) if filing_date else None

    return ParsedCase(
        case_id=str(case_id),
        region=rule_result.region or "未知",
        name=row_data.get("name") or "未知",
        age=personal_info.age,
        age_group=personal_info.age_group,
        education=personal_info.education,
        education_level=personal_info.education_level,
        position=personal_info.position or row_data.get("position"),
        rank=personal_info.rank or row_data.get("rank"),
        filing_date=filing_date_str,
        party_discipline=row_data.get("party_discipline"),
        administrative_penalty=row_data.get("administrative_penalty"),
        organizational_measure=row_data.get("organizational_measure"),
        first_labels=merged_labels,
        second_labels=rule_result.second_labels,
        amount_involved=rule_result.amount_involved,
        punishment=rule_result.punishment,
        brief_facts=row_data.get("brief_facts"),
        violation_facts_summary=llm_result.violation_facts_summary,
        problem_summary=llm_result.problem_summary,
        first_label_source=merged_sources if merged_sources else None,
        raw_unit_name=rule_result.raw_unit_name,
    )


async def parse_all_cases(file_bytes: bytes, enable_llm: bool = True) -> list[ParsedCase]:
    rows, meta = parse_excel(file_bytes)
    settings = get_settings()
    semaphore = asyncio.Semaphore(settings.PARSE_MAX_CONCURRENCY)
    results: list[ParsedCase] = []

    async def _parse_one(row: RawCaseRow):
        async with semaphore:
            try:
                case = await parse_case_in_memory(row, enable_llm)
                results.append(case)
            except Exception as e:
                logger.error(f"行{row.row_index}解析异常: {e}")

    batch_size = settings.PARSE_BATCH_SIZE
    for i in range(0, len(rows), batch_size):
        batch = rows[i:i + batch_size]
        await asyncio.gather(*[_parse_one(row) for row in batch], return_exceptions=True)

    return results


def aggregate_region_data(cases: list[ParsedCase], region: str) -> dict:
    region_cases = [c for c in cases if c.region == region]

    label_counts: dict[str, int] = {}
    total_amount = 0.0
    amount_count = 0
    positions: list[str] = []
    filing_dates: list[str] = []

    for case in region_cases:
        for label in case.first_labels:
            label_counts[label] = label_counts.get(label, 0) + 1
        if case.amount_involved:
            total_amount += case.amount_involved
            amount_count += 1
        if case.position:
            positions.append(case.position)
        if case.filing_date:
            filing_dates.append(case.filing_date)

    total = len(region_cases)
    label_distribution = {
        label: {"count": count, "percent": round(count / total * 100, 1) if total > 0 else 0}
        for label, count in sorted(label_counts.items(), key=lambda x: -x[1])
    }

    cases_data_parts = []
    for i, case in enumerate(region_cases, 1):
        parts = [f"案例{i}："]
        parts.append(f"  姓名：{case.name}")
        if case.position:
            parts.append(f"  职务：{case.position}")
        if case.rank:
            parts.append(f"  职级：{case.rank}")
        if case.age:
            parts.append(f"  年龄：{case.age}岁")
        if case.education:
            parts.append(f"  学历：{case.education}")
        if case.first_labels:
            parts.append(f"  违纪类型：{'、'.join(case.first_labels)}")
        if case.amount_involved:
            parts.append(f"  涉案金额：{case.amount_involved}元")
        if case.punishment:
            parts.append(f"  处分结果：{case.punishment}")
        if case.violation_facts_summary:
            parts.append(f"  违纪事实摘要：{case.violation_facts_summary}")
        elif case.brief_facts:
            parts.append(f"  简要案情：{case.brief_facts}")
        if case.problem_summary:
            parts.append(f"  问题归纳：{'、'.join(case.problem_summary)}")
        cases_data_parts.append("\n".join(parts))

    return {
        "region": region,
        "total_cases": total,
        "label_distribution": label_distribution,
        "total_amount": total_amount,
        "amount_count": amount_count,
        "positions": positions,
        "filing_dates": filing_dates,
        "cases_text": "\n\n".join(cases_data_parts),
    }


async def generate_report(aggregate_data: dict) -> str:
    llm = create_heavy_llm()
    if llm is None:
        llm = create_light_llm()
    if llm is None:
        raise ValueError("LLM未配置，无法生成报告。请在.env中配置LLM_HEAVY或LLM_LIGHT相关参数。")

    region = aggregate_data["region"]
    total = aggregate_data["total_cases"]

    if total == 0:
        return f"{region}在案件总表中无案件记录。"

    label_info_lines = []
    for label, info in aggregate_data["label_distribution"].items():
        label_info_lines.append(f"  {label}：{info['count']}件，占比{info['percent']}%")

    stats_summary = f"""统计概览：
- 案件总数：{total}件
- 涉案金额总计：{aggregate_data['total_amount']}元（{aggregate_data['amount_count']}件有金额记录）
- 违纪类型分布：
""" + "\n".join(label_info_lines)

    cases_data = stats_summary + "\n\n" + aggregate_data["cases_text"]

    prompt = TOWN_SUMMARY_PROMPT.format(region=region, cases_data=cases_data)

    report = await call_llm_with_retry(llm, prompt)
    if not report:
        raise ValueError("LLM报告生成失败，请检查LLM配置或稍后重试。")

    report = _clean_report_output(report)
    return report


def _clean_report_output(text: str) -> str:
    import re
    cleaned = text.strip()

    if cleaned.startswith("<think>") or cleaned.startswith("```"):
        think_match = re.search(r"(?:<think>.*?</think>|```.*?```)", cleaned, re.DOTALL)
        if think_match:
            after = cleaned[think_match.end():].strip()
            if after:
                cleaned = after

    lines = cleaned.split("\n")
    content_lines = []
    skip_thinking = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("<think>") or stripped == "```thinking":
            skip_thinking = True
            continue
        if stripped.startswith("</think>") or stripped == "```":
            if skip_thinking:
                skip_thinking = False
                continue
        if skip_thinking:
            continue

        if any(kw in stripped for kw in ["我需要", "让我来", "用户要求", "用户明确", "思考过程", "关键要求", "数据情况", "现在按照", "开始写作", "注意："]):
            continue
        if stripped.startswith(("首先", "其次", "最后")) and len(stripped) < 30:
            continue

        content_lines.append(line)

    result = "\n".join(content_lines).strip()

    chapter_match = re.search(r"(一、基本情况)", result)
    if chapter_match:
        result = result[chapter_match.start():]

    return result


async def run_demo_pipeline(excel_url: str, user_query: str) -> dict:
    region = extract_target_region(user_query)
    if not region:
        raise ValueError("无法识别目标镇名，请指定儋州市的某个镇或办事处（如：那大镇、白马井镇、干冲区办事处等）")

    file_bytes = await download_excel(excel_url)

    cases = await parse_all_cases(file_bytes, enable_llm=True)

    aggregate_data = aggregate_region_data(cases, region)

    report = await generate_report(aggregate_data)

    return {
        "region": region,
        "total_cases": aggregate_data["total_cases"],
        "report": report,
    }
