import pytest

from astraos.kernel import AstraKernel
from astraos.skills.examples import EchoSkill, FileSearchSkill, ShellSkill
from astraos.tasks import TaskState


async def _make_kernel(**kwargs):
    kernel = AstraKernel(**kwargs)
    kernel.skills.register(EchoSkill())
    kernel.skills.register(FileSearchSkill())
    kernel.skills.register(ShellSkill())
    kernel.start()
    return kernel


@pytest.mark.asyncio
async def test_submit_goal_runs_low_risk_skill_end_to_end():
    kernel = await _make_kernel()
    try:
        items = await kernel.submit_goal("echo hello")
        await kernel.tasks.join()

        assert len(items) == 1
        assert items[0].state == TaskState.DONE
        assert items[0].result == "hello"
    finally:
        await kernel.stop()


@pytest.mark.asyncio
async def test_submit_goal_publishes_lifecycle_events():
    kernel = await _make_kernel()
    try:
        topics = []
        kernel.events.subscribe("*", lambda e: topics.append(e.topic))

        await kernel.submit_goal("echo hi")
        await kernel.tasks.join()

        assert "goal.received" in topics
        assert "goal.planned" in topics
        assert "skill.echo.started" in topics
        assert "skill.echo.finished" in topics
    finally:
        await kernel.stop()


@pytest.mark.asyncio
async def test_high_risk_skill_denied_by_default_confirm_fails_task():
    kernel = await _make_kernel()  # no confirm callback -> default denies HIGH risk
    try:
        items = await kernel.submit_goal("run echo hi")
        await kernel.tasks.join()

        assert items[0].state == TaskState.FAILED
        assert "not authorized" in str(items[0].error)
    finally:
        await kernel.stop()


@pytest.mark.asyncio
async def test_high_risk_skill_allowed_with_explicit_policy():
    kernel = await _make_kernel()
    kernel.security.allow("shell")
    try:
        items = await kernel.submit_goal("run echo hi")
        await kernel.tasks.join()

        assert items[0].state == TaskState.DONE
        assert items[0].result["stdout"].strip() == "hi"
    finally:
        await kernel.stop()


@pytest.mark.asyncio
async def test_goal_is_recorded_in_memory():
    kernel = await _make_kernel()
    try:
        await kernel.submit_goal("echo remember me")
        await kernel.tasks.join()
        recalled = kernel.memory.search("remember me")
        assert len(recalled) == 1
    finally:
        await kernel.stop()
