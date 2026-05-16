from __future__ import annotations

import logging
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.tasks import router as tasks_router
from app.api.reports import router as reports_router
from app.database import init_db, check_db_connection

logger = logging.getLogger(__name__)

app = FastAPI(title="儋州市镇级违纪违法案件批量总结报告系统", version="3.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(tasks_router)
app.include_router(reports_router)


@app.on_event("startup")
async def startup():
    logging.basicConfig(level=logging.INFO)
    logger.info("Starting DEMO V3...")

    db_ok = await check_db_connection()
    if db_ok:
        await init_db()
        logger.info("Database initialized successfully")
    else:
        logger.warning("Database connection failed, tables will not be created")


@app.get("/api/health")
async def health():
    db_ok = await check_db_connection()
    return {"status": "ok" if db_ok else "degraded", "database": db_ok}


frontend_dist = os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")
if os.path.isdir(frontend_dist):
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")
