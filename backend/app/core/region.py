REGION_TOWNS = [
    "那大镇", "和庆镇", "南丰镇", "大成镇", "雅星镇", "兰洋镇",
    "光村镇", "木棠镇", "海头镇", "峨蔓镇", "王五镇", "白马井镇",
    "中和镇", "排浦镇", "东成镇", "新州镇",
]

REGION_OFFICES = [
    "干冲区办事处", "新英湾区办事处", "三都区办事处",
]

ALL_REGIONS = REGION_TOWNS + REGION_OFFICES

REGION_GROUPS = {
    "北部乡镇": ["和庆镇", "南丰镇", "兰洋镇"],
    "南部乡镇": ["雅星镇", "大成镇", "海头镇"],
    "东部乡镇": ["光村镇", "木棠镇", "峨蔓镇"],
    "西部乡镇": ["排浦镇", "白马井镇"],
    "中部乡镇": ["那大镇", "东成镇", "中和镇", "新州镇", "王五镇"],
    "办事处": ["干冲区办事处", "新英湾区办事处", "三都区办事处"],
}


def extract_region(unit_name: str) -> str | None:
    if not unit_name:
        return None
    for region_name in ALL_REGIONS:
        if region_name in unit_name:
            return region_name
    return None


def resolve_region_group(group_name: str) -> list[str]:
    return REGION_GROUPS.get(group_name, [])


def get_region_type(region_name: str) -> str | None:
    if region_name in REGION_TOWNS:
        return "town"
    if region_name in REGION_OFFICES:
        return "office"
    return None
