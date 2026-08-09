import pytest

from astraos.skills.base import SkillContext
from astraos.skills.examples import EchoSkill, FileSearchSkill
from astraos.skills.registry import SkillManager, SkillNotFound


@pytest.mark.asyncio
async def test_register_and_get():
    manager = SkillManager()
    manager.register(EchoSkill())
    assert "echo" in manager
    assert manager.get("echo").name == "echo"


def test_get_missing_skill_raises():
    manager = SkillManager()
    with pytest.raises(SkillNotFound):
        manager.get("nope")


@pytest.mark.asyncio
async def test_echo_skill_runs():
    skill = EchoSkill()
    result = await skill.run(SkillContext(args={"message": "hi"}))
    assert result == "hi"


@pytest.mark.asyncio
async def test_file_search_finds_this_test_file(tmp_path):
    (tmp_path / "a.py").write_text("x = 1")
    (tmp_path / "b.txt").write_text("not python")

    skill = FileSearchSkill()
    result = await skill.run(SkillContext(args={"root": str(tmp_path), "pattern": "*.py"}))

    assert len(result) == 1
    assert result[0].endswith("a.py")
