"""Skill manager: register, discover, and look up skills by name."""
from __future__ import annotations

from .base import Skill


class SkillNotFound(KeyError):
    pass


class SkillManager:
    def __init__(self) -> None:
        self._skills: dict[str, Skill] = {}

    def register(self, skill: Skill) -> None:
        self._skills[skill.name] = skill

    def unregister(self, name: str) -> None:
        self._skills.pop(name, None)

    def get(self, name: str) -> Skill:
        try:
            return self._skills[name]
        except KeyError as exc:
            raise SkillNotFound(name) from exc

    def list(self) -> list[Skill]:
        return list(self._skills.values())

    def __contains__(self, name: str) -> bool:
        return name in self._skills
