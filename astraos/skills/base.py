"""Base class every AstraOS capability implements.

'Adding a new capability should mean installing a new skill rather than
rewriting the whole system' - so the contract here is deliberately small:
declare what you are and what you need, implement `run`.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from astraos.security import RiskLevel


@dataclass
class SkillContext:
    """Everything a skill gets handed when it runs."""

    args: dict[str, Any] = field(default_factory=dict)
    kernel: Any = None  # astraos.kernel.AstraKernel, avoids a circular import


class Skill(ABC):
    """Subclass this and set the class attributes to add a new capability."""

    name: str = "unnamed_skill"
    description: str = ""
    risk: RiskLevel = RiskLevel.LOW
    action: str = "run"  # permission-check action label, override for finer-grained skills

    @abstractmethod
    async def run(self, ctx: SkillContext) -> Any:
        """Execute the skill. Raise on failure; return a JSON-serializable result on success."""
        raise NotImplementedError

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return f"<Skill {self.name!r} risk={self.risk.name}>"
