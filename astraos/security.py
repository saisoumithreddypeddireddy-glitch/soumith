"""Permission and audit layer. Every skill invocation is expected to pass through here."""
from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import IntEnum
from pathlib import Path
from typing import Any, Callable

logger = logging.getLogger("astraos.security")


class RiskLevel(IntEnum):
    LOW = 0       # read-only, reversible (e.g. list files)
    MEDIUM = 1    # reversible but stateful (e.g. write a file)
    HIGH = 2      # hard to reverse / touches the outside world (e.g. send email, shell exec)
    CRITICAL = 3  # destructive or irreversible (e.g. delete files, spend money)


class PermissionDenied(Exception):
    pass


@dataclass
class PermissionRequest:
    skill: str
    action: str
    risk: RiskLevel
    detail: str = ""


ConfirmCallback = Callable[[PermissionRequest], bool]


def _default_confirm(request: PermissionRequest) -> bool:
    """Fallback confirmation used when no UI is wired up: auto-approve LOW/MEDIUM, deny the rest."""
    return request.risk <= RiskLevel.MEDIUM


@dataclass
class AuditEntry:
    timestamp: str
    skill: str
    action: str
    risk: str
    allowed: bool
    detail: str = ""


class AuditLog:
    """Append-only local audit trail. Defaults to in-memory; pass a path to persist as JSONL."""

    def __init__(self, path: str | Path | None = None) -> None:
        self._path = Path(path) if path else None
        self._entries: list[AuditEntry] = []
        if self._path:
            self._path.parent.mkdir(parents=True, exist_ok=True)

    def record(self, entry: AuditEntry) -> None:
        self._entries.append(entry)
        if self._path:
            with self._path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(asdict(entry)) + "\n")

    def entries(self) -> list[AuditEntry]:
        return list(self._entries)


class PermissionManager:
    """Gate for risky actions: policy lookup -> confirmation -> audit.

    Policies can be set per (skill, action) pair via :meth:`allow` / :meth:`deny`
    / :meth:`always_ask`. Anything without an explicit policy falls back to the
    ``confirm`` callback, which a UI/CLI/voice layer can override.
    """

    def __init__(self, *, confirm: ConfirmCallback | None = None, audit_log: AuditLog | None = None) -> None:
        self._confirm = confirm or _default_confirm
        self._audit = audit_log or AuditLog()
        self._policies: dict[tuple[str, str], bool | None] = {}

    def allow(self, skill: str, action: str = "*") -> None:
        self._policies[(skill, action)] = True

    def deny(self, skill: str, action: str = "*") -> None:
        self._policies[(skill, action)] = False

    def always_ask(self, skill: str, action: str = "*") -> None:
        self._policies[(skill, action)] = None

    def _lookup_policy(self, skill: str, action: str) -> Any:
        for key in ((skill, action), (skill, "*")):
            if key in self._policies:
                return self._policies[key]
        return ...  # sentinel: no explicit policy

    def check(self, request: PermissionRequest) -> bool:
        """Returns True/False and records an audit entry. Never raises."""
        policy = self._lookup_policy(request.skill, request.action)
        if policy is True:
            allowed = True
        elif policy is False:
            allowed = False
        else:
            allowed = self._confirm(request)

        self._audit.record(
            AuditEntry(
                timestamp=datetime.now(timezone.utc).isoformat(),
                skill=request.skill,
                action=request.action,
                risk=request.risk.name,
                allowed=allowed,
                detail=request.detail,
            )
        )
        if not allowed:
            logger.warning("permission denied: %s.%s (%s)", request.skill, request.action, request.risk.name)
        return allowed

    def require(self, request: PermissionRequest) -> None:
        if not self.check(request):
            raise PermissionDenied(f"{request.skill}.{request.action} ({request.risk.name}) was not authorized")

    @property
    def audit_log(self) -> AuditLog:
        return self._audit
