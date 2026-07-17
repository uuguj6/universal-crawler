"""
TaskManager — 任务生命周期管理器
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from task.models import Task, TaskRequest, TaskResult, TaskStatus, TaskType
from task.queue import TaskQueue
from task.scheduler import TaskScheduler


class TaskManager:
    """任务管理器（Stub）"""

    def __init__(
        self,
        queue: Optional[TaskQueue] = None,
        scheduler: Optional[TaskScheduler] = None,
    ) -> None:
        self._queue = queue or TaskQueue()
        self._scheduler = scheduler or TaskScheduler(queue=self._queue)

    @property
    def queue(self) -> TaskQueue:
        return self._queue

    @property
    def scheduler(self) -> TaskScheduler:
        return self._scheduler

    def create_task(
        self,
        task_type: TaskType,
        site_name: str = "",
        **kwargs,
    ) -> Task:
        import uuid
        task = Task(
            task_id=f"task_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:4]}",
            task_type=task_type,
            request=TaskRequest(
                task_type=task_type,
                site_name=site_name,
                config=kwargs,
            ),
        )
        self._queue.push(task)
        return task

    async def execute_pending(self) -> list[TaskResult]:
        return await self._scheduler.execute_all()
