"""Read-only filesystem search - the seed of the 'search everything' file skill."""
from __future__ import annotations

from pathlib import Path

from astraos.security import RiskLevel
from astraos.skills.base import Skill, SkillContext


class FileSearchSkill(Skill):
    name = "file_search"
    description = "Search for files under a root directory matching a glob pattern."
    risk = RiskLevel.LOW

    async def run(self, ctx: SkillContext) -> list[str]:
        root = Path(ctx.args.get("root", ".")).expanduser().resolve()
        pattern = ctx.args.get("pattern", "*")
        if not root.exists():
            raise FileNotFoundError(f"search root does not exist: {root}")
        return sorted(str(p) for p in root.rglob(pattern) if p.is_file())
