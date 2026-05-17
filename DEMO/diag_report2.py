from __future__ import annotations
import sys
sys.path.insert(0, '.')
import asyncio
from app.database import async_session
from app.models import Report
from sqlalchemy import select

async def check():
    async with async_session() as db:
        for region_name in ['光村镇', '兰洋镇']:
            result = await db.execute(
                select(Report).where(Report.region == region_name, Report.status == 'done')
            )
            r = result.scalar_one()
            print(f"\n{'='*60}")
            print(f"=== {region_name} ===")
            for ch in ['chapter1', 'chapter2', 'chapter3', 'chapter4']:
                content = getattr(r, ch) or ""
                if content:
                    print(f"\n--- {ch} ({len(content)} chars) ---")
                    print(content)
                else:
                    print(f"\n--- {ch}: EMPTY ---")

asyncio.run(check())
