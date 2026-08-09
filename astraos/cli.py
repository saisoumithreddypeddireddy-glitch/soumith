"""Minimal REPL for AstraOS. Run with `astra` (after `pip install -e .`) or
`python -m astraos.cli`.
"""
from __future__ import annotations

import asyncio
import sys

from astraos.kernel import AstraKernel
from astraos.security import PermissionRequest
from astraos.skills.examples import EchoSkill, FileSearchSkill, ShellSkill
from astraos.tasks import TaskState


def _cli_confirm(request: PermissionRequest) -> bool:
    if request.risk.name in ("LOW", "MEDIUM"):
        return True
    answer = input(f"[astra] allow {request.skill}.{request.action} ({request.risk.name})? [y/N] ")
    return answer.strip().lower() == "y"


def build_kernel() -> AstraKernel:
    kernel = AstraKernel(confirm=_cli_confirm)
    kernel.skills.register(EchoSkill())
    kernel.skills.register(FileSearchSkill())
    kernel.skills.register(ShellSkill())
    return kernel


async def _run_repl() -> None:
    kernel = build_kernel()
    kernel.start()
    print("AstraOS kernel ready. Skills:", ", ".join(s.name for s in kernel.skills.list()))
    print("Type a goal (e.g. `echo hello`, `search files *.py in .`, `run ls -la`). Ctrl-D to quit.\n")

    try:
        while True:
            try:
                goal = input("astra> ").strip()
            except EOFError:
                print()
                break
            if not goal:
                continue
            try:
                items = await kernel.submit_goal(goal)
            except Exception as exc:  # noqa: BLE001 - surface planner/permission errors to the user
                print(f"error: {exc}")
                continue
            await kernel.tasks.join()
            for item in items:
                if item.state == TaskState.DONE:
                    print(f"[{item.name}] -> {item.result}")
                elif item.state == TaskState.FAILED:
                    print(f"[{item.name}] failed: {item.error}")
                else:
                    print(f"[{item.name}] {item.state.name}")
    finally:
        await kernel.stop()


def main() -> None:
    try:
        asyncio.run(_run_repl())
    except KeyboardInterrupt:
        sys.exit(0)


if __name__ == "__main__":
    main()
