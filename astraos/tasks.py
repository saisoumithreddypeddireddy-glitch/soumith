"""Task queue - runs background work with priorities, retries, progress and cancellation."""
from __future__ import annotations

import asyncio
import itertools
import logging
from dataclasses import dataclass, field
from enum import IntEnum
from typing import Any, Awaitable, Callable

logger = logging.getLogger("astraos.tasks")

Runnable = Callable[["TaskItem"], Awaitable[Any]]


class TaskState(IntEnum):
    PENDING = 0
    RUNNING = 1
    DONE = 2
    FAILED = 3
    CANCELLED = 4


class Priority(IntEnum):
    LOW = 0
    NORMAL = 1
    HIGH = 2
    CRITICAL = 3


@dataclass
class TaskItem:
    id: str
    name: str
    run: Runnable
    priority: Priority = Priority.NORMAL
    max_retries: int = 0
    retry_backoff: float = 1.0
    metadata: dict[str, Any] = field(default_factory=dict)

    state: TaskState = field(default=TaskState.PENDING, compare=False)
    progress: float = field(default=0.0, compare=False)
    attempts: int = field(default=0, compare=False)
    result: Any = field(default=None, compare=False)
    error: BaseException | None = field(default=None, compare=False)

    def set_progress(self, fraction: float) -> None:
        self.progress = max(0.0, min(1.0, fraction))


class TaskQueue:
    """Priority-ordered async task runner with a bounded pool of workers."""

    def __init__(self, *, concurrency: int = 4) -> None:
        self._concurrency = concurrency
        self._queue: asyncio.PriorityQueue = asyncio.PriorityQueue()
        self._counter = itertools.count()
        self._tasks: dict[str, TaskItem] = {}
        self._asyncio_tasks: dict[str, asyncio.Task] = {}
        self._workers: list[asyncio.Task] = []
        self._on_change: list[Callable[[TaskItem], None]] = []

    def on_change(self, callback: Callable[[TaskItem], None]) -> None:
        self._on_change.append(callback)

    def _notify(self, task: TaskItem) -> None:
        for cb in self._on_change:
            try:
                cb(task)
            except Exception:
                logger.exception("task-queue on_change callback raised")

    async def submit(self, task: TaskItem) -> TaskItem:
        self._tasks[task.id] = task
        # Lower number = higher priority in PriorityQueue; invert enum value.
        rank = -int(task.priority)
        await self._queue.put((rank, next(self._counter), task))
        self._notify(task)
        return task

    def get(self, task_id: str) -> TaskItem | None:
        return self._tasks.get(task_id)

    def cancel(self, task_id: str) -> bool:
        task = self._tasks.get(task_id)
        if task is None or task.state not in (TaskState.PENDING, TaskState.RUNNING):
            return False
        if task.state == TaskState.RUNNING:
            aio_task = self._asyncio_tasks.get(task_id)
            if aio_task:
                aio_task.cancel()
        else:
            task.state = TaskState.CANCELLED
            self._notify(task)
        return True

    def start(self) -> None:
        if self._workers:
            return
        self._workers = [asyncio.create_task(self._worker_loop()) for _ in range(self._concurrency)]

    async def stop(self) -> None:
        for w in self._workers:
            w.cancel()
        for w in self._workers:
            try:
                await w
            except asyncio.CancelledError:
                pass
        self._workers = []

    async def _worker_loop(self) -> None:
        while True:
            _, _, task = await self._queue.get()
            if task.state == TaskState.CANCELLED:
                self._queue.task_done()
                continue
            await self._run_task(task)
            self._queue.task_done()

    async def _run_task(self, task: TaskItem) -> None:
        task.state = TaskState.RUNNING
        self._notify(task)
        aio_task = asyncio.ensure_future(task.run(task))
        self._asyncio_tasks[task.id] = aio_task
        try:
            task.result = await aio_task
            task.state = TaskState.DONE
            task.progress = 1.0
        except asyncio.CancelledError:
            task.state = TaskState.CANCELLED
        except Exception as exc:  # noqa: BLE001 - task failures are data, not control flow
            task.attempts += 1
            task.error = exc
            if task.attempts <= task.max_retries:
                logger.warning("task %s failed (attempt %d), retrying: %s", task.id, task.attempts, exc)
                await asyncio.sleep(task.retry_backoff * task.attempts)
                await self.submit(task)
                return
            task.state = TaskState.FAILED
            logger.error("task %s failed permanently: %s", task.id, exc)
        finally:
            self._asyncio_tasks.pop(task.id, None)
        self._notify(task)

    async def join(self) -> None:
        await self._queue.join()
