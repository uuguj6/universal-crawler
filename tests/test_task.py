"""
Tests for task/ — Task Engine
"""

import asyncio
import pytest

from task.models import TaskType, TaskStatus, TaskRequest, TaskResult, Task
from task.engine import TaskEngine, create_default_task_engine
from task.manager import TaskManager
from task.queue import TaskQueue, QueueStats
from task.scheduler import TaskScheduler


class TestTaskType:
    def test_all_types(self) -> None:
        expected = {"preview", "full_run", "export", "resource", "plugin",
                     "retry", "resume", "schedule"}
        assert {t.value for t in TaskType} == expected
        assert len(TaskType) == 8

    def test_has_value(self) -> None:
        assert TaskType.has_value("preview") is True
        assert TaskType.has_value("unknown") is False


class TestTaskStatus:
    def test_all_statuses(self) -> None:
        expected = {"pending", "running", "waiting", "completed", "failed", "cancelled"}
        assert {s.value for s in TaskStatus} == expected


class TestTask:
    def test_default(self) -> None:
        t = Task()
        assert t.status == TaskStatus.PENDING
        assert t.retry_count == 0

    def test_with_id(self) -> None:
        t = Task(task_id="task_001", task_type=TaskType.PREVIEW)
        assert t.task_id == "task_001"


class TestTaskRequest:
    def test_default(self) -> None:
        r = TaskRequest()
        assert r.task_type == TaskType.PREVIEW


class TestTaskResult:
    def test_ok(self) -> None:
        r = TaskResult.ok({"count": 10})
        assert r.is_success is True
        assert bool(r) is True

    def test_failed(self) -> None:
        r = TaskResult.failed("error")
        assert r.is_success is False


class TestTaskQueue:
    def test_empty(self) -> None:
        q = TaskQueue()
        assert len(q) == 0
        assert q.stats.total == 0

    def test_push_and_pop(self) -> None:
        q = TaskQueue()
        t = Task(task_id="t1")
        q.push(t)
        assert len(q) == 1
        popped = q.pop()
        assert popped is not None
        assert popped.task_id == "t1"

    def test_pop_only_pending(self) -> None:
        q = TaskQueue()
        q.push(Task(task_id="t1"))
        q.pop()
        # second pop should return None (all running)
        assert q.pop() is None

    def test_get(self) -> None:
        q = TaskQueue()
        q.push(Task(task_id="t1"))
        t = q.get("t1")
        assert t is not None
        assert q.get("nonexistent") is None

    def test_cancel(self) -> None:
        q = TaskQueue()
        q.push(Task(task_id="t1"))
        assert q.cancel("t1") is True
        assert q.get("t1").status == TaskStatus.CANCELLED

    def test_cancel_nonexistent(self) -> None:
        q = TaskQueue()
        assert q.cancel("nope") is False

    def test_remove(self) -> None:
        q = TaskQueue()
        q.push(Task(task_id="t1"))
        assert q.remove("t1") is True
        assert len(q) == 0

    def test_clear(self) -> None:
        q = TaskQueue()
        q.push(Task(task_id="t1"))
        q.push(Task(task_id="t2"))
        q.clear()
        assert len(q) == 0

    def test_stats(self) -> None:
        q = TaskQueue()
        q.push(Task(task_id="t1"))
        q.push(Task(task_id="t2"))
        popped = q.pop()
        assert popped is not None
        stats = q.stats
        assert stats.total == 2
        assert stats.running == 1
        assert stats.pending == 1

    def test_pending_tasks(self) -> None:
        q = TaskQueue()
        q.push(Task(task_id="t1"))
        q.push(Task(task_id="t2"))
        q.pop()
        pending = q.pending_tasks
        assert len(pending) == 1


class TestTaskScheduler:
    def test_execute_next_empty(self) -> None:
        s = TaskScheduler()
        result = asyncio.run(s.execute_next())
        assert result is None

    def test_execute_next_with_task(self) -> None:
        q = TaskQueue()
        q.push(Task(task_id="t1"))
        s = TaskScheduler(queue=q)
        result = asyncio.run(s.execute_next())
        assert result is not None
        assert result.is_success

    def test_execute_all(self) -> None:
        q = TaskQueue()
        q.push(Task(task_id="t1"))
        q.push(Task(task_id="t2"))
        s = TaskScheduler(queue=q)
        results = asyncio.run(s.execute_all())
        assert len(results) == 2


class TestTaskManager:
    def test_create_task(self) -> None:
        m = TaskManager()
        t = m.create_task(TaskType.PREVIEW, site_name="淘宝")
        assert t.task_id != ""
        assert t.task_type == TaskType.PREVIEW
        assert len(m.queue) == 1

    def test_execute_pending(self) -> None:
        m = TaskManager()
        m.create_task(TaskType.PREVIEW, site_name="test")
        m.create_task(TaskType.FULL_RUN, site_name="test")
        results = asyncio.run(m.execute_pending())
        assert len(results) == 2


class TestTaskEngine:
    def test_create_default(self) -> None:
        e = create_default_task_engine()
        assert e.manager is not None
        assert e.queue is not None

    def test_create_and_execute(self) -> None:
        e = TaskEngine()
        task = e.create_task(TaskType.PREVIEW, site_name="淘宝", keyword="手机")
        assert task.task_id != ""
        assert len(e.queue) == 1
