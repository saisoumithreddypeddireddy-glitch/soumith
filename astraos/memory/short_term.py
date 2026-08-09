"""Short-term / working memory: the current conversation and task context."""
from __future__ import annotations

from collections import deque
from typing import Any, Iterable


class ShortTermMemory:
    """A bounded rolling window of recent turns/facts, kept in-process only."""

    def __init__(self, capacity: int = 50) -> None:
        self._capacity = capacity
        self._buffer: deque[dict[str, Any]] = deque(maxlen=capacity)

    def add(self, role: str, content: Any, **extra: Any) -> None:
        self._buffer.append({"role": role, "content": content, **extra})

    def recent(self, n: int | None = None) -> list[dict[str, Any]]:
        items = list(self._buffer)
        return items if n is None else items[-n:]

    def clear(self) -> None:
        self._buffer.clear()

    def __iter__(self) -> Iterable[dict[str, Any]]:
        return iter(self._buffer)

    def __len__(self) -> int:
        return len(self._buffer)
