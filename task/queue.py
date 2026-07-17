"""
TaskQueue — 内存任务队列
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from task.models import Task, TaskStatus


@dataclass
class QueueStats:
    total: int = 0
    pending: int = 0
    running: int = 0
    completed: int = 0
    failed: int = 0
    cancelled: int = 0


class TaskQueue:
    """内存任务队列（Stub）"""

    def __init__(self) -> None:
        self._tasks: dict[str, Task] = {}
        self._order: list[str] = []

    def push(self, task: Task) -> None:
        self._tasks[task.task_id] = task
        self._order.append(task.task_id)

    def pop(self) -> Optional[Task]:
        for task_id in self._order:
            task = self._tasks[task_id]
            if task.status == TaskStatus.PENDING:
                task.status = TaskStatus.RUNNING
                return task
        return None

    def get(self, task_id: str) -> Optional[Task]:
        return self._tasks.get(task_id)

    def cancel(self, task_id: str) -> bool:
        task = self._tasks.get(task_id)
        if task and task.status in (TaskStatus.PENDING, TaskStatus.WAITING):
            task.status = TaskStatus.CANCELLED
            return True
        return False

    def remove(self, task_id: str) -> bool:
        if task_id in self._tasks:
            del self._tasks[task_id]
            self._order = [t for t in self._order if t != task_id]
            return True
        return False

    def clear(self) -> None:
        self._tasks.clear()
        self._order.clear()

    @property
    def stats(self) -> QueueStats:
        return QueueStats(
            total=len(self._tasks),
            pending=sum(1 for t in self._tasks.values() if t.status == TaskStatus.PENDING),
            running=sum(1 for t in self._tasks.values() if t.status == TaskStatus.RUNNING),
            completed=sum(1 for t in self._tasks.values() if t.status == TaskStatus.COMPLETED),
            failed=sum(1 for t in self._tasks.values() if t.status == TaskStatus.FAILED),
            cancelled=sum(1 for t in self._tasks.values() if t.status == TaskStatus.CANCELLED),
        )

    @property
    def pending_tasks(self) -> list[Task]:
        return [t for t in self._tasks.values() if t.status == TaskStatus.PENDING]

    @property
    def all_tasks(self) -> list[Task]:
        return [self._tasks[tid] for tid in self._order]

    def __len__(self) -> int:
        return len(self._tasks)
