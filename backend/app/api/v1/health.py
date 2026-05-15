from fastapi import APIRouter
from app.core.database import check_db_connection
from app.core.redis import check_redis_connection
from app.core.chroma import check_chroma_connection

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check():
    db_ok = await check_db_connection()
    redis_ok = await check_redis_connection()
    chroma_ok = await check_chroma_connection()

    all_ok = db_ok and redis_ok and chroma_ok

    return {
        "status": "ok" if all_ok else "degraded",
        "services": {
            "postgresql": "ok" if db_ok else "unavailable",
            "redis": "ok" if redis_ok else "unavailable",
            "chroma": "ok" if chroma_ok else "unavailable",
        },
    }
