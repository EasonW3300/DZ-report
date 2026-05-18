from __future__ import annotations

from typing import Optional

REGION_TOWNS = [
    "那大镇", "和庆镇", "南丰镇", "大成镇", "雅星镇", "兰洋镇",
    "光村镇", "木棠镇", "海头镇", "峨蔓镇", "王五镇", "白马井镇",
    "中和镇", "排浦镇", "东成镇", "新州镇",
]

REGION_OFFICES = [
    "干冲区办事处", "新英湾区办事处", "三都区办事处",
]

ALL_REGIONS = REGION_TOWNS + REGION_OFFICES


def extract_region(unit_name: str) -> Optional[str]:
    if not unit_name:
        return None
    for region_name in ALL_REGIONS:
        if region_name in unit_name:
            return region_name
    return None


def get_region_type(region_name: str) -> Optional[str]:
    if region_name in REGION_TOWNS:
        return "town"
    if region_name in REGION_OFFICES:
        return "office"
    return None
