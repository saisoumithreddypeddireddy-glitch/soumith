"""Runs a shell command. HIGH risk - the kernel gates this behind a permission check
before `run` is ever called, but the skill still enforces a timeout defensively."""
from __future__ import annotations

import asyncio

from astraos.security import RiskLevel
from astraos.skills.base import Skill, SkillContext


class ShellSkill(Skill):
    name = "shell"
    description = "Executes a shell command and returns stdout/stderr/exit code."
    risk = RiskLevel.HIGH

    async def run(self, ctx: SkillContext) -> dict:
        command = ctx.args["command"]
        timeout = ctx.args.get("timeout", 30)

        proc = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.wait()
            raise TimeoutError(f"command timed out after {timeout}s: {command}")

        return {
            "exit_code": proc.returncode,
            "stdout": stdout.decode(errors="replace"),
            "stderr": stderr.decode(errors="replace"),
        }
