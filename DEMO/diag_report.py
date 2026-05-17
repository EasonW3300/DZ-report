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
            reports = list(result.scalars().all())
            print(f"\n{'='*60}")
            print(f"=== {region_name}: {len(reports)} reports ===")
            for r in reports:
                print(f"\n--- Report for task {r.task_id[:8]}, case_count={r.case_count} ---")
                for ch in ['chapter1', 'chapter2', 'chapter3', 'chapter4']:
                    content = getattr(r, ch) or ""
                    has_content = bool(content.strip())
                    print(f"  {ch}: {'HAS CONTENT' if has_content else 'EMPTY'} ({len(content)} chars)")
                    if has_content:
                        print(f"    First 100: {content[:100]}")
                full = r.full_report or ""
                print(f"  full_report: {len(full)} chars")

asyncio.run(check())
