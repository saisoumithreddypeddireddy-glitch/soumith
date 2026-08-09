"""Breaks a goal into an ordered list of skill invocations.

The default implementation is a small rule-based matcher - enough to drive
the kernel end to end with zero external dependencies. Real reasoning
("Build my startup" -> 50 tasks) belongs behind the pluggable ``reasoner``
callback: wire in any LLM (local or hosted) that turns a goal + the list of
available skills into a list of :class:`PlanStep`. AstraOS's planner does not
hardcode a model - that's the model-agnostic promise.
"""
from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Union

from astraos.skills.registry import SkillManager


@dataclass
class PlanStep:
    skill: str
    args: dict[str, Any] = field(default_factory=dict)
    description: str = ""


class PlannerError(Exception):
    pass


Reasoner = Callable[[str, list], Union[list[PlanStep], Awaitable[list[PlanStep]]]]

_BUILTIN_PATTERNS: list[tuple[re.Pattern, Callable[[re.Match], PlanStep]]] = [
    (
        re.compile(r"^echo\s+(?P<message>.+)$", re.IGNORECASE),
        lambda m: PlanStep("echo", {"message": m["message"]}, "echo a message"),
    ),
    (
        re.compile(
            r"^(?:search|find)\s+files?(?:\s+matching)?\s+['\"]?(?P<pattern>[^'\"]+?)['\"]?\s+in\s+(?P<root>.+)$",
            re.IGNORECASE,
        ),
        lambda m: PlanStep(
            "file_search", {"pattern": m["pattern"], "root": m["root"]}, "search for files"
        ),
    ),
    (
        re.compile(r"^(?:run|shell)\s+(?P<command>.+)$", re.IGNORECASE),
        lambda m: PlanStep("shell", {"command": m["command"]}, "run a shell command"),
    ),
]


class Planner:
    def __init__(self, skills: SkillManager, *, reasoner: Reasoner | None = None) -> None:
        self._skills = skills
        self._reasoner = reasoner

    async def plan(self, goal: str) -> list[PlanStep]:
        step = self._match_builtin(goal)
        if step is not None:
            return [step]

        if self._reasoner is not None:
            result = self._reasoner(goal, self._skills.list())
            if asyncio.iscoroutine(result):
                result = await result
            return list(result)

        raise PlannerError(
            f"no built-in rule or reasoner could turn {goal!r} into a plan. "
            "Wire a Planner(reasoner=...) callback backed by an LLM to handle open-ended goals."
        )

    @staticmethod
    def _match_builtin(goal: str) -> PlanStep | None:
        goal = goal.strip()
        for pattern, build in _BUILTIN_PATTERNS:
            match = pattern.match(goal)
            if match:
                return build(match)
        return None
