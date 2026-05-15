import json
import logging
from dataclasses import dataclass, field, asdict
from typing import Optional

from app.core.redis import redis_client

logger = logging.getLogger(__name__)

PROGRESS_KEY_PREFIX = "import_progress:"
COUNTER_KEY_PREFIX = "import_counter:"
PROGRESS_TTL = 86400 * 7


@dataclass
class ImportProgress:
    task_id: str
    total: int = 0
    parsed: int = 0
    failed: int = 0
    skipped: int = 0
    status: str = "pending"
    current_batch: int = 0
    errors: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "ImportProgress":
        return cls(
            task_id=data.get("task_id", ""),
            total=data.get("total", 0),
            parsed=data.get("parsed", 0),
            failed=data.get("failed", 0),
            skipped=data.get("skipped", 0),
            status=data.get("status", "pending"),
            current_batch=data.get("current_batch", 0),
            errors=data.get("errors", []),
        )


def _redis_key(task_id: str) -> str:
    return f"{PROGRESS_KEY_PREFIX}{task_id}"


def _counter_key(task_id: str, counter: str) -> str:
    return f"{COUNTER_KEY_PREFIX}{task_id}:{counter}"


async def create_progress(task_id: str, total: int) -> ImportProgress:
    progress = ImportProgress(task_id=task_id, total=total, status="running")
    await redis_client.setex(
        _redis_key(task_id),
        PROGRESS_TTL,
        json.dumps(progress.to_dict(), ensure_ascii=False),
    )
    for counter in ("parsed", "failed", "skipped"):
        key = _counter_key(task_id, counter)
        await redis_client.setex(key, PROGRESS_TTL, 0)
    return progress


async def get_progress(task_id: str) -> Optional[ImportProgress]:
    raw = await redis_client.get(_redis_key(task_id))
    if not raw:
        return None
    try:
        data = json.loads(raw)
        progress = ImportProgress.from_dict(data)
        progress.parsed = int(await redis_client.get(_counter_key(task_id, "parsed")) or 0)
        progress.failed = int(await redis_client.get(_counter_key(task_id, "failed")) or 0)
        progress.skipped = int(await redis_client.get(_counter_key(task_id, "skipped")) or 0)
        return progress
    except (json.JSONDecodeError, TypeError):
        return None


async def update_progress(
    task_id: str,
    status: str | None = None,
    current_batch: int | None = None,
) -> ImportProgress | None:
    progress = await get_progress(task_id)
    if not progress:
        return None

    if status is not None:
        progress.status = status
    if current_batch is not None:
        progress.current_batch = current_batch

    await redis_client.setex(
        _redis_key(task_id),
        PROGRESS_TTL,
        json.dumps(progress.to_dict(), ensure_ascii=False),
    )
    return progress


async def _add_error(task_id: str, error: dict) -> None:
    raw = await redis_client.get(_redis_key(task_id))
    if not raw:
        return
    try:
        data = json.loads(raw)
        errors = data.get("errors", [])
        errors.append(error)
        if len(errors) > 100:
            errors = errors[-100:]
        data["errors"] = errors
        await redis_client.setex(
            _redis_key(task_id),
            PROGRESS_TTL,
            json.dumps(data, ensure_ascii=False),
        )
    except (json.JSONDecodeError, TypeError):
        pass


async def _check_completion(task_id: str) -> None:
    progress = await get_progress(task_id)
    if not progress:
        return
    if progress.parsed + progress.failed + progress.skipped >= progress.total:
        await update_progress(task_id, status="completed")


async def increment_parsed(task_id: str) -> None:
    await redis_client.incr(_counter_key(task_id, "parsed"))
    await _check_completion(task_id)


async def increment_failed(task_id: str, row_index: int, error_msg: str) -> None:
    await redis_client.incr(_counter_key(task_id, "failed"))
    await _add_error(task_id, {"row_index": row_index, "error": error_msg})
    await _check_completion(task_id)


async def increment_skipped(task_id: str) -> None:
    await redis_client.incr(_counter_key(task_id, "skipped"))
    await _check_completion(task_id)
