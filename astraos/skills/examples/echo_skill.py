"""Trivial skill used for smoke-testing the kernel end to end."""
from __future__ import annotations

from astraos.security import RiskLevel
from astraos.skills.base import Skill, SkillContext


class EchoSkill(Skill):
    name = "echo"
    description = "Repeats back the given message. Useful for testing the pipeline."
    risk = RiskLevel.LOW

    async def run(self, ctx: SkillContext) -> str:
        return str(ctx.args.get("message", ""))
