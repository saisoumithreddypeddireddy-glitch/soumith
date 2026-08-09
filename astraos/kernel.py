"""AstraKernel - wires the event bus, task queue, planner, skills and security
layer together. This is the "operating system" from the architecture diagram:
it decides; everything plugged into it is replaceable.
"""
from __future__ import annotations

import json
import uuid
from typing import Any

from astraos.events import EventBus
from astraos.memory import LongTermMemory, ShortTermMemory
from astraos.planner import Planner, PlanStep, Reasoner
from astraos.security import AuditLog, ConfirmCallback, PermissionManager, PermissionRequest
from astraos.skills.base import SkillContext
from astraos.skills.registry import SkillManager
from astraos.tasks import Priority, TaskItem, TaskQueue


class AstraKernel:
    def __init__(
        self,
        *,
        confirm: ConfirmCallback | None = None,
        audit_log_path: str | None = None,
        memory_path: str = ":memory:",
        concurrency: int = 4,
        reasoner: Reasoner | None = None,
    ) -> None:
        self.events = EventBus()
        self.security = PermissionManager(confirm=confirm, audit_log=AuditLog(audit_log_path))
        self.skills = SkillManager()
        self.memory = LongTermMemory(memory_path)
        self.short_term = ShortTermMemory()
        self.tasks = TaskQueue(concurrency=concurrency)
        self.planner = Planner(self.skills, reasoner=reasoner)

    def start(self) -> None:
        self.tasks.start()

    async def stop(self) -> None:
        await self.tasks.stop()
        self.memory.close()

    async def run_skill(self, name: str, args: dict[str, Any]) -> Any:
        """Permission-check, execute, and audit a single skill call - bypasses planning/queueing."""
        skill = self.skills.get(name)
        request = PermissionRequest(
            skill=skill.name,
            action=skill.action,
            risk=skill.risk,
            detail=json.dumps(args, default=str)[:200],
        )
        self.security.require(request)

        ctx = SkillContext(args=args, kernel=self)
        await self.events.publish(f"skill.{skill.name}.started", {"args": args})
        try:
            result = await skill.run(ctx)
        except Exception as exc:
            await self.events.publish(f"skill.{skill.name}.failed", {"error": str(exc)})
            raise
        await self.events.publish(f"skill.{skill.name}.finished", {"result": result})
        return result

    async def submit_goal(self, goal: str, *, priority: Priority = Priority.NORMAL) -> list[TaskItem]:
        """Plan `goal` into steps and enqueue each as a task. Returns the created tasks."""
        self.short_term.add("user", goal)
        self.memory.remember("episodic", goal, {"kind": "goal"})
        await self.events.publish("goal.received", {"goal": goal})

        steps: list[PlanStep] = await self.planner.plan(goal)
        await self.events.publish("goal.planned", {"goal": goal, "steps": len(steps)})

        items: list[TaskItem] = []
        for step in steps:
            items.append(await self._enqueue_step(step, priority))
        return items

    async def _enqueue_step(self, step: PlanStep, priority: Priority) -> TaskItem:
        async def _run(_task: TaskItem, step: PlanStep = step) -> Any:
            return await self.run_skill(step.skill, step.args)

        item = TaskItem(
            id=str(uuid.uuid4()),
            name=step.description or step.skill,
            run=_run,
            priority=priority,
            metadata={"skill": step.skill, "args": step.args},
        )
        return await self.tasks.submit(item)
