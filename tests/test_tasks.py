import asyncio

import pytest

from astraos.tasks import Priority, TaskItem, TaskQueue, TaskState


@pytest.mark.asyncio
async def test_task_runs_and_completes():
    queue = TaskQueue(concurrency=2)
    queue.start()

    async def work(task):
        return 42

    item = TaskItem(id="1", name="work", run=work)
    await queue.submit(item)
    await queue.join()

    assert item.state == TaskState.DONE
    assert item.result == 42
    await queue.stop()


@pytest.mark.asyncio
async def test_higher_priority_runs_first():
    queue = TaskQueue(concurrency=1)
    order = []

    async def make(name):
        async def work(task):
            order.append(name)
        return work

    # submit before starting workers so both are queued and priority governs order
    await queue.submit(TaskItem(id="low", name="low", run=await make("low"), priority=Priority.LOW))
    await queue.submit(TaskItem(id="high", name="high", run=await make("high"), priority=Priority.HIGH))

    queue.start()
    await queue.join()
    await queue.stop()

    assert order == ["high", "low"]


@pytest.mark.asyncio
async def test_failed_task_retries_then_fails():
    queue = TaskQueue(concurrency=1)
    attempts = []

    async def flaky(task):
        attempts.append(1)
        raise ValueError("nope")

    item = TaskItem(id="flaky", name="flaky", run=flaky, max_retries=2, retry_backoff=0.01)
    queue.start()
    await queue.submit(item)
    await queue.join()
    # allow retry sleeps to finish
    for _ in range(20):
        if item.state == TaskState.FAILED:
            break
        await asyncio.sleep(0.05)
        await queue.join()

    await queue.stop()

    assert item.state == TaskState.FAILED
    assert len(attempts) == 3  # initial attempt + 2 retries
