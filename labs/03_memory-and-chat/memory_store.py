"""Versioned, local JSON storage for explicitly saved user memories."""

from __future__ import annotations

import fcntl
import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


def _words(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.casefold()))


class MemoryStore:
    def __init__(self, path: Path) -> None:
        # Atomic replacement and locking must use the shared target, including before it exists.
        self.path = path.resolve()

    def load(self) -> list[dict[str, str]]:
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return []
        except (UnicodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"Invalid memory JSON in {self.path}") from exc
        if not isinstance(payload, dict) or payload.get("version") != 1:
            raise ValueError(f"Unsupported memory format in {self.path}")
        memories = payload.get("memories")
        if not isinstance(memories, list) or any(
            not isinstance(entry, dict)
            or any(not isinstance(entry.get(key), str) for key in ("id", "memory", "created_at", "updated_at"))
            for entry in memories
        ):
            raise ValueError(f"Invalid memory entries in {self.path}")
        return memories

    def _save(self, memories: list[dict[str, str]]) -> None:
        fd, filename = tempfile.mkstemp(dir=self.path.parent, prefix=".memory-", suffix=".tmp")
        temporary = Path(filename)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump({"version": 1, "memories": memories}, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            temporary.replace(self.path)
        finally:
            temporary.unlink(missing_ok=True)

    def _lock(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        return self.path.with_suffix(self.path.suffix + ".lock").open("a")

    def remember(self, memory: str) -> dict[str, str]:
        if not isinstance(memory, str) or not _words(memory) or len(memory.strip()) > 500:
            raise ValueError("memory must contain words and be at most 500 characters")
        memory = memory.strip()
        with self._lock() as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            memories = self.load()
            for entry in memories:
                if _words(entry["memory"]) == _words(memory):
                    return entry
            timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
            entry = {
                "id": f"mem_{uuid4().hex}",
                "memory": memory,
                "created_at": timestamp,
                "updated_at": timestamp,
            }
            self._save([*memories, entry])
            return entry

    def forget(self, query: str) -> dict[str, str]:
        if not isinstance(query, str) or not _words(query):
            raise ValueError("query must contain an entry ID or words from the memory")
        words = _words(query)
        with self._lock() as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            memories = self.load()
            matches = [entry for entry in memories if entry["id"] == query.strip()]
            if not matches:
                matches = [entry for entry in memories if f" {words} " in f" {_words(entry['memory'])} "]
            if len(matches) != 1:
                raise ValueError("No matching memory." if not matches else "Multiple matches. Use the ID shown by /memory.")
            entry = matches[0]
            self._save([item for item in memories if item["id"] != entry["id"]])
            return entry

    def clear(self) -> None:
        with self._lock() as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self._save([])
