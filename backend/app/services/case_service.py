from sqlalchemy import select, func, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.case import Case, RegionMapping
from app.schemas.case import CaseCreate, CaseUpdate, RegionMappingCreate


async def create_case(db: AsyncSession, data: CaseCreate) -> Case:
    case = Case(**data.model_dump())
    db.add(case)
    await db.commit()
    await db.refresh(case)
    return case


async def get_case(db: AsyncSession, case_id: str) -> Case | None:
    result = await db.execute(select(Case).where(Case.case_id == case_id))
    return result.scalar_one_or_none()


async def get_case_by_pk(db: AsyncSession, pk: str) -> Case | None:
    result = await db.execute(select(Case).where(Case.id == pk))
    return result.scalar_one_or_none()


async def list_cases(
    db: AsyncSession,
    page: int = 1,
    page_size: int = 20,
    region: str | None = None,
    first_label: str | None = None,
    age_group: str | None = None,
    parse_status: str | None = None,
) -> tuple[list[Case], int]:
    query = select(Case)
    count_query = select(func.count(Case.id))

    if region:
        query = query.where(Case.region == region)
        count_query = count_query.where(Case.region == region)
    if first_label:
        query = query.where(Case.first_labels.contains([first_label]))
        count_query = count_query.where(Case.first_labels.contains([first_label]))
    if age_group:
        query = query.where(Case.age_group == age_group)
        count_query = count_query.where(Case.age_group == age_group)
    if parse_status:
        query = query.where(Case.parse_status == parse_status)
        count_query = count_query.where(Case.parse_status == parse_status)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    offset = (page - 1) * page_size
    query = query.order_by(Case.created_at.desc()).offset(offset).limit(page_size)
    result = await db.execute(query)
    cases = list(result.scalars().all())

    return cases, total


async def update_case_by_pk(db: AsyncSession, pk: str, data: CaseUpdate) -> Case | None:
    case = await get_case_by_pk(db, pk)
    if not case:
        return None
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(case, key, value)
    await db.commit()
    await db.refresh(case)
    return case


async def delete_case_by_pk(db: AsyncSession, pk: str) -> bool:
    case = await get_case_by_pk(db, pk)
    if not case:
        return False
    await db.delete(case)
    await db.commit()
    return True


async def create_region_mapping(db: AsyncSession, data: RegionMappingCreate) -> RegionMapping:
    aliases = data.aliases if data.aliases else []
    mapping = RegionMapping(
        standard_name=data.standard_name,
        region_type=data.region_type,
        aliases=aliases,
        group_name=data.group_name,
        sort_order=data.sort_order,
    )
    db.add(mapping)
    await db.commit()
    await db.refresh(mapping)
    return mapping


async def list_region_mappings(db: AsyncSession) -> list[RegionMapping]:
    result = await db.execute(select(RegionMapping).order_by(RegionMapping.sort_order))
    return list(result.scalars().all())


async def get_region_by_name(db: AsyncSession, name: str) -> RegionMapping | None:
    result = await db.execute(select(RegionMapping).where(RegionMapping.standard_name == name))
    return result.scalar_one_or_none()


async def init_region_mappings(db: AsyncSession) -> int:
    existing = await db.execute(select(func.count(RegionMapping.id)))
    if existing.scalar() > 0:
        return 0

    towns = [
        ("那大镇", 1), ("和庆镇", 2), ("南丰镇", 3), ("大成镇", 4),
        ("雅星镇", 5), ("兰洋镇", 6), ("光村镇", 7), ("木棠镇", 8),
        ("海头镇", 9), ("峨蔓镇", 10), ("王五镇", 11), ("白马井镇", 12),
        ("中和镇", 13), ("排浦镇", 14), ("东成镇", 15), ("新州镇", 16),
    ]
    offices = [
        ("干冲区办事处", 17), ("新英湾区办事处", 18), ("三都区办事处", 19),
    ]

    count = 0
    for name, order in towns:
        mapping = RegionMapping(
            standard_name=name,
            region_type="town",
            aliases=[],
            sort_order=order,
        )
        db.add(mapping)
        count += 1

    for name, order in offices:
        mapping = RegionMapping(
            standard_name=name,
            region_type="office",
            aliases=[],
            sort_order=order,
        )
        db.add(mapping)
        count += 1

    await db.commit()
    return count
