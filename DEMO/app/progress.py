from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ProgressState:
    task_id: str
    status: str = "pending"
    total_cases: int = 0
    parsed_cases: int = 0
    labeled_cases: int = 0
    current_stage_detail: str = ""
    reports_done: int = 0
    reports_total: int = 0
    error_message: str = ""
    _queues: list = field(default_factory=list, repr=False)

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "total_cases": self.total_cases,
            "parsed_cases": self.parsed_cases,
            "labeled_cases": self.labeled_cases,
            "current_stage_detail": self.current_stage_detail,
            "reports_done": self.reports_done,
            "reports_total": self.reports_total,
            "error_message": self.error_message,
        }


class ProgressManager:
    _instance: Optional[ProgressManager] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._states: dict = {}
        return cls._instance

    def create(self, task_id: str) -> ProgressState:
        state = ProgressState(task_id=task_id)
        self._states[task_id] = state
        return state

    def get(self, task_id: str) -> Optional[ProgressState]:
        return self._states.get(task_id)

    def update(self, task_id: str, **kwargs) -> Optional[ProgressState]:
        state = self._states.get(task_id)
        if not state:
            return None
        for k, v in kwargs.items():
            if hasattr(state, k):
                setattr(state, k, v)
        self._notify(state)
        return state

    def subscribe(self, task_id: str) -> asyncio.Queue:
        state = self._states.get(task_id)
        if not state:
            state = self.create(task_id)
        q: asyncio.Queue = asyncio.Queue()
        state._queues.append(q)
        return q

    def unsubscribe(self, task_id: str, q: asyncio.Queue):
        state = self._states.get(task_id)
        if state and q in state._queues:
            state._queues.remove(q)

    def _notify(self, state: ProgressState):
        data = state.to_dict()
        dead = []
        for q in state._queues:
            try:
                q.put_nowait(data)
            except asyncio.QueueFull:
                dead.append(q)
        for q in dead:
            state._queues.remove(q)

    def remove(self, task_id: str):
        self._states.pop(task_id, None)
