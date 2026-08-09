import pytest

from astraos.events import EventBus


@pytest.mark.asyncio
async def test_publish_delivers_to_matching_subscriber():
    bus = EventBus()
    received = []
    bus.subscribe("research.*", lambda e: received.append(e.topic))

    await bus.publish("research.finished", {"ok": True})
    await bus.publish("writer.started")

    assert received == ["research.finished"]


@pytest.mark.asyncio
async def test_async_handler_is_awaited():
    bus = EventBus()
    received = []

    async def handler(event):
        received.append(event.payload)

    bus.subscribe("*", handler)
    await bus.publish("anything", "payload")

    assert received == ["payload"]


@pytest.mark.asyncio
async def test_raising_handler_does_not_block_other_subscribers():
    bus = EventBus()
    calls = []

    def bad_handler(event):
        raise RuntimeError("boom")

    def good_handler(event):
        calls.append(event.topic)

    bus.subscribe("*", bad_handler)
    bus.subscribe("*", good_handler)

    await bus.publish("topic")

    assert calls == ["topic"]


@pytest.mark.asyncio
async def test_unsubscribe_stops_delivery():
    bus = EventBus()
    received = []
    unsubscribe = bus.subscribe("*", lambda e: received.append(e.topic))
    unsubscribe()

    await bus.publish("topic")

    assert received == []


@pytest.mark.asyncio
async def test_history_filters_by_pattern():
    bus = EventBus()
    await bus.publish("a.1")
    await bus.publish("b.1")

    assert [e.topic for e in bus.history("a.*")] == ["a.1"]
