from astraos.memory import LongTermMemory, ShortTermMemory


def test_short_term_rolls_over_capacity():
    mem = ShortTermMemory(capacity=2)
    mem.add("user", "one")
    mem.add("user", "two")
    mem.add("user", "three")
    assert [m["content"] for m in mem.recent()] == ["two", "three"]


def test_long_term_remember_and_search():
    mem = LongTermMemory(":memory:")
    mem.remember("preference", "user prefers dark mode")
    mem.remember("episodic", "user asked to build a website")

    results = mem.search("dark mode")
    assert len(results) == 1
    assert results[0].kind == "preference"


def test_long_term_recent_filters_by_kind():
    mem = LongTermMemory(":memory:")
    mem.remember("episodic", "first goal")
    mem.remember("preference", "likes concise answers")
    mem.remember("episodic", "second goal")

    episodic = mem.recent(kind="episodic")
    assert [r.content for r in episodic] == ["second goal", "first goal"]


def test_long_term_forget_removes_record():
    mem = LongTermMemory(":memory:")
    record = mem.remember("episodic", "temporary")
    mem.forget(record.id)
    assert mem.search("temporary") == []
