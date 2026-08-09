# Contributing to AstraOS

AstraOS is early - the kernel core (event bus, task queue, security layer,
memory, skill registry, planner) is in place; almost everything above it is
still open.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

## Adding a skill

A skill is a small, self-contained capability. To add one:

1. Subclass `astraos.skills.base.Skill`.
2. Set `name`, `description`, and `risk` (`RiskLevel.LOW` for read-only/reversible
   actions, up through `RiskLevel.CRITICAL` for destructive/irreversible ones).
3. Implement `async def run(self, ctx: SkillContext)`.
4. Register an instance with `kernel.skills.register(YourSkill())`.

Look at `astraos/skills/examples/` for reference implementations (`echo`,
`file_search`, `shell`). Skills should not bypass the kernel's permission
check - `AstraKernel.run_skill()` already gates every call, so a skill's
`run()` can assume it has been authorized.

## Where to help

- **Skills**: research, browser automation, documents (docx/xlsx/pptx/pdf),
  Git/coding, vision/OCR, voice, calendar/email, image/video/audio generation.
- **Planner**: wire a real reasoning backend (local or hosted LLM) into the
  `reasoner` callback and improve goal decomposition beyond the built-in
  rule-based matcher.
- **Local Model Manager**: hardware-aware selection of small/medium/large
  local models.
- **Plugin Marketplace**: a discovery/installation mechanism for
  community-built skills.

## Guidelines

- Keep the kernel (`astraos/kernel.py`, `events.py`, `tasks.py`,
  `security.py`) free of skill-specific logic - it should stay usable
  without any particular skill installed.
- New capabilities are new skills, not new kernel code paths.
- Every skill declares a `risk` level honestly; don't mark a destructive
  action LOW just to skip confirmation.
- Add tests under `tests/` for anything you contribute.
