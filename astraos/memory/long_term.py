"""Long-term memory: durable, queryable store for facts that outlive a session.

Backed by SQLite so it works out of the box with zero external services
(local-first). Records are tagged by ``kind`` (semantic / episodic / project /
preference, or any string a skill wants) so different memory types can share
one store while still being queried separately.

Search is keyword-based by default. A real embedding-based semantic search
can be plugged in later by swapping :meth:`LongTermMemory.search` for a
vector-index implementation without changing the public API.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass
class MemoryRecord:
    id: int
    kind: str
    content: str
    metadata: dict[str, Any]
    created_at: str


class LongTermMemory:
    def __init__(self, path: str | Path = ":memory:") -> None:
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(path))
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kind TEXT NOT NULL,
                content TEXT NOT NULL,
                metadata TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL
            )
            """
        )
        self._conn.execute("CREATE INDEX IF NOT EXISTS idx_memories_kind ON memories(kind)")
        self._conn.commit()

    def remember(self, kind: str, content: str, metadata: dict[str, Any] | None = None) -> MemoryRecord:
        import json

        created_at = datetime.now(timezone.utc).isoformat()
        meta_json = json.dumps(metadata or {})
        cur = self._conn.execute(
            "INSERT INTO memories (kind, content, metadata, created_at) VALUES (?, ?, ?, ?)",
            (kind, content, meta_json, created_at),
        )
        self._conn.commit()
        return MemoryRecord(id=cur.lastrowid, kind=kind, content=content, metadata=metadata or {}, created_at=created_at)

    def search(self, query: str, *, kind: str | None = None, limit: int = 10) -> list[MemoryRecord]:
        sql = "SELECT * FROM memories WHERE content LIKE ?"
        params: list[Any] = [f"%{query}%"]
        if kind:
            sql += " AND kind = ?"
            params.append(kind)
        sql += " ORDER BY id DESC LIMIT ?"
        params.append(limit)
        rows = self._conn.execute(sql, params).fetchall()
        return [self._row_to_record(r) for r in rows]

    def recent(self, *, kind: str | None = None, limit: int = 10) -> list[MemoryRecord]:
        sql = "SELECT * FROM memories"
        params: list[Any] = []
        if kind:
            sql += " WHERE kind = ?"
            params.append(kind)
        sql += " ORDER BY id DESC LIMIT ?"
        params.append(limit)
        rows = self._conn.execute(sql, params).fetchall()
        return [self._row_to_record(r) for r in rows]

    def forget(self, record_id: int) -> None:
        self._conn.execute("DELETE FROM memories WHERE id = ?", (record_id,))
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    @staticmethod
    def _row_to_record(row: sqlite3.Row) -> MemoryRecord:
        import json

        return MemoryRecord(
            id=row["id"],
            kind=row["kind"],
            content=row["content"],
            metadata=json.loads(row["metadata"]),
            created_at=row["created_at"],
        )
