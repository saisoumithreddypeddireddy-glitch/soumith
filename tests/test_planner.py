import pytest

from astraos.planner import Planner, PlanStep, PlannerError
from astraos.skills.registry import SkillManager


@pytest.mark.asyncio
async def test_builtin_echo_pattern():
    steps = await Planner(SkillManager()).plan("echo hello world")
    assert steps == [PlanStep("echo", {"message": "hello world"}, "echo a message")]


@pytest.mark.asyncio
async def test_builtin_file_search_pattern():
    steps = await Planner(SkillManager()).plan("search files '*.py' in /tmp")
    assert steps[0].skill == "file_search"
    assert steps[0].args == {"pattern": "*.py", "root": "/tmp"}


@pytest.mark.asyncio
async def test_unmatched_goal_without_reasoner_raises():
    with pytest.raises(PlannerError):
        await Planner(SkillManager()).plan("build my entire startup")


@pytest.mark.asyncio
async def test_reasoner_is_used_as_fallback():
    async def reasoner(goal, skills):
        return [PlanStep("echo", {"message": goal})]

    steps = await Planner(SkillManager(), reasoner=reasoner).plan("build my entire startup")
    assert steps == [PlanStep("echo", {"message": "build my entire startup"})]
