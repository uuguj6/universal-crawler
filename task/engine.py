"""
TaskEngine — 统一任务引擎
"""

from __future__ import annotations

from typing import Optional

from task.models import TaskType, TaskRequest, TaskResult
from task.manager import TaskManager
from task.queue import TaskQueue
from task.scheduler import TaskScheduler


class TaskEngine:
    """统一任务引擎

    Usage:
        engine = TaskEngine()
        task = engine.create_task(TaskType.PREVIEW, site_name="淘宝")
        result = await engine.execute(task.task_id)
    """

    def __init__(
        self,
        manager: Optional[TaskManager] = None,
    ) -> None:
        self._manager = manager or TaskManager()

    @property
    def manager(self) -> TaskManager:
        return self._manager

    @property
    def queue(self) -> TaskQueue:
        return self._manager.queue

    def create_task(
        self,
        task_type: TaskType,
        site_name: str = "",
        **kwargs,
    ):
        return self._manager.create_task(task_type, site_name, **kwargs)

    async def execute(self, task_id: str) -> TaskResult | None:
        task = self.queue.get(task_id)
        if task is None:
            return TaskResult.failed(f"任务不存在: {task_id}")
        results = await self._manager.execute_pending()
        return results[0] if results else TaskResult.ok()

    async def execute_all(self) -> list[TaskResult]:
        return await self._manager.execute_pending()


def create_default_task_engine() -> TaskEngine:
    return TaskEngine()
