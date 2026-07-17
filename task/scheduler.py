"""TaskScheduler — 任务调度器（预留）"""

from __future__ import annotations

from task.queue import TaskQueue
from task.models import Task, TaskStatus, TaskResult


class TaskScheduler:
    """任务调度器（Stub）"""

    def __init__(self, queue=None):
        if queue is not None:
            self._queue = queue
        else:
            self._queue = TaskQueue()

    @property
    def queue(self) -> TaskQueue:
        return self._queue

    async def execute_next(self) -> TaskResult | None:
        task = self._queue.pop()
        if task is None:
            return None
        return TaskResult.ok()

    async def execute_all(self) -> list[TaskResult]:
        results = []
        while True:
            result = await self.execute_next()
            if result is None:
                break
            results.append(result)
        return results
