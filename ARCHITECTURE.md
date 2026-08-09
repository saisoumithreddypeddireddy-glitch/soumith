# AstraOS Architecture

```
             USER
               |
     Voice / Chat / Vision
               |
        ASTRA KERNEL
               |
 ───────────────────────────────
 Planner · Memory · Security
 Task Queue · Event Bus · Skills
 ───────────────────────────────
               |
   Research · Browser · Desktop
   Coding · Vision · Voice
   Files · Cloud · Terminal
   Git · Documents · Media
```

The kernel decides. Everything under it is a replaceable skill.

## Modules (current implementation)

| Module | File | Responsibility |
|---|---|---|
| Event Bus | `astraos/events.py` | Async pub/sub. Modules communicate by publishing/subscribing to topics (`goal.received`, `skill.<name>.finished`, ...) instead of calling each other directly. |
| Task Queue | `astraos/tasks.py` | Priority-ordered async worker pool. Handles retries with backoff, progress, and cancellation. |
| Security | `astraos/security.py` | `PermissionManager` gates every skill call behind a risk level (LOW/MEDIUM/HIGH/CRITICAL), a policy table, and a pluggable confirmation callback. `AuditLog` records every decision. |
| Memory | `astraos/memory/` | `ShortTermMemory` (in-process rolling window) and `LongTermMemory` (SQLite-backed, tagged by kind: episodic/semantic/preference/project). |
| Skills | `astraos/skills/` | `Skill` is the capability contract (`name`, `risk`, `run(ctx)`). `SkillManager` registers and looks them up by name. |
| Planner | `astraos/planner.py` | Turns a goal string into an ordered list of `PlanStep`s. Ships with a small rule-based matcher and a pluggable `reasoner` slot for wiring in any LLM. |
| Kernel | `astraos/kernel.py` | `AstraKernel` wires all of the above together: `submit_goal()` plans a goal, enqueues each step as a task, and each task calls `run_skill()`, which checks permissions, executes the skill, and publishes lifecycle events. |
| CLI | `astraos/cli.py` | A REPL (`astra`) that registers the example skills and drives the kernel interactively. |

## Request flow

```
submit_goal("echo hello")
    -> events.publish("goal.received")
    -> planner.plan(goal) -> [PlanStep(skill="echo", args={"message": "hello"})]
    -> events.publish("goal.planned")
    -> for each step: tasks.submit(TaskItem(run=run_skill(step)))
    -> worker picks up task
        -> security.require(PermissionRequest(skill, action, risk))
        -> events.publish("skill.echo.started")
        -> skill.run(ctx)
        -> events.publish("skill.echo.finished")
```

Anything downstream (a UI, a logger, a notification skill) subscribes to the event bus rather than being hardwired into the kernel.

## Why this shape

- **Loose coupling.** The kernel does not import `astraos.skills.examples`; the CLI (or any host application) registers the skills it wants. New capabilities are added by writing a `Skill` subclass and registering it, not by modifying the kernel.
- **Model-agnostic planning.** `Planner` has no dependency on any specific model or provider. The default rule-based matcher works with zero network access; a real reasoning engine (local or hosted LLM) plugs in via the `reasoner` callback with the same interface.
- **Security by construction.** `run_skill()` cannot execute a skill without going through `PermissionManager.require()`. There's no code path that skips the permission check.
- **Local-first.** Memory is SQLite, the event bus and task queue are in-process asyncio - the kernel runs fully offline. Networked skills (browser, research, cloud) are opt-in additions.

## What's not built yet

This repo currently implements the kernel core and three example skills (`echo`, `file_search`, `shell`) to prove the architecture end to end. The larger vision - voice, vision/OCR, browser automation, document generation, a plugin marketplace, hardware-adaptive local model selection - are all meant to be built as additional `Skill` implementations (and, for model selection, a `LocalModelManager` component) without changing the kernel contract described above. See the project README for the full roadmap.
