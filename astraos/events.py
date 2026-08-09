"""Async pub/sub event bus - the nervous system connecting AstraOS modules."""
from __future__ import annotations

import asyncio
import fnmatch
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Union

logger = logging.getLogger("astraos.events")

Handler = Union[Callable[["Event"], None], Callable[["Event"], Awaitable[None]]]


@dataclass(frozen=True)
class Event:
    """A single fact broadcast on the bus, e.g. 'research.finished'."""

    topic: str
    payload: Any = None
    source: str | None = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class EventBus:
    """In-process publish/subscribe bus with glob-style topic matching.

    Subscribers register for a topic pattern (``"research.*"``, ``"*"``) and
    are invoked - in registration order - whenever a matching event is
    published. Handlers may be sync or async; a raising handler is logged
    and does not stop delivery to the remaining subscribers.
    """

    def __init__(self, *, history_size: int = 500) -> None:
        self._subscribers: dict[str, list[Handler]] = {}
        self._history: list[Event] = []
        self._history_size = history_size

    def subscribe(self, pattern: str, handler: Handler) -> Callable[[], None]:
        """Register ``handler`` for topics matching ``pattern``. Returns an unsubscribe callable."""
        self._subscribers.setdefault(pattern, []).append(handler)

        def unsubscribe() -> None:
            handlers = self._subscribers.get(pattern, [])
            if handler in handlers:
                handlers.remove(handler)

        return unsubscribe

    async def publish(self, topic: str, payload: Any = None, *, source: str | None = None) -> Event:
        event = Event(topic=topic, payload=payload, source=source)
        self._record(event)

        for pattern, handlers in list(self._subscribers.items()):
            if not fnmatch.fnmatch(topic, pattern):
                continue
            for handler in list(handlers):
                await self._dispatch(handler, event)
        return event

    async def _dispatch(self, handler: Handler, event: Event) -> None:
        try:
            result = handler(event)
            if asyncio.iscoroutine(result):
                await result
        except Exception:
            logger.exception("Event handler for %r raised while handling %s", handler, event.topic)

    def _record(self, event: Event) -> None:
        self._history.append(event)
        if len(self._history) > self._history_size:
            self._history.pop(0)

    def history(self, pattern: str = "*") -> list[Event]:
        return [e for e in self._history if fnmatch.fnmatch(e.topic, pattern)]
