import logging
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.case import Case

logger = logging.getLogger(__name__)


async def check_duplicate(
    db: AsyncSession,
    name: str | None,
    region: str | None,
    filing_date=None,
) -> Case | None:
    if not name:
        return None

    query = select(Case).where(Case.name == name)

    if region:
        query = query.where(Case.region == region)

    if filing_date is not None:
        query = query.where(Case.filing_date == filing_date)

    result = await db.execute(query.limit(1))
    return result.scalar_one_or_none()


async def bulk_check_duplicates(
    db: AsyncSession,
    rows: list[dict],
) -> set[int]:
    if not rows:
        return set()

    duplicate_indices: set[int] = set()

    for idx, row_data in enumerate(rows):
        name = row_data.get("name")
        region = row_data.get("region")
        filing_date = row_data.get("filing_date")

        if not name:
            continue

        existing = await check_duplicate(db, name, region, filing_date)
        if existing:
            duplicate_indices.add(idx)

    return duplicate_indices
