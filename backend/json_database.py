"""File-backed document store when MongoDB is not available (prototype / demo)."""

from __future__ import annotations

import asyncio
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_STORE_PATH = Path(__file__).resolve().parent / "data" / "local_store.json"
_lock = asyncio.Lock()


def _new_id() -> str:
    return str(uuid.uuid4())


def _serialize_value(v: Any) -> Any:
    if isinstance(v, datetime):
        return {"__dt": v.astimezone(timezone.utc).isoformat()}
    if isinstance(v, dict):
        return {k: _serialize_value(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_serialize_value(x) for x in v]
    return v


def _deserialize_value(v: Any) -> Any:
    if isinstance(v, dict) and "__dt" in v and len(v) == 1:
        s = v["__dt"]
        try:
            return datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return s
    if isinstance(v, dict):
        return {k: _deserialize_value(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_deserialize_value(x) for x in v]
    return v


def _serialize_doc(doc: dict[str, Any]) -> dict[str, Any]:
    return {k: _serialize_value(v) for k, v in doc.items()}


def _deserialize_doc(doc: dict[str, Any]) -> dict[str, Any]:
    return {k: _deserialize_value(v) for k, v in doc.items()}


def _read_file() -> dict[str, list[dict[str, Any]]]:
    if not _STORE_PATH.exists():
        return {"organizations": [], "jobs": [], "screenings": []}
    raw = json.loads(_STORE_PATH.read_text(encoding="utf-8"))
    out: dict[str, list[dict[str, Any]]] = {"organizations": [], "jobs": [], "screenings": []}
    for key in out:
        for item in raw.get(key, []):
            out[key].append(_deserialize_doc(item))
    return out


def _write_file(data: dict[str, list[dict[str, Any]]]) -> None:
    _STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
    serializable = {k: [_serialize_doc(d) for d in v] for k, v in data.items()}
    _STORE_PATH.write_text(json.dumps(serializable, indent=2), encoding="utf-8")


def _matches(doc: dict[str, Any], filt: dict[str, Any]) -> bool:
    for key, want in filt.items():
        got = doc.get(key)
        if key == "_id":
            if str(got) != str(want):
                return False
        elif got != want:
            return False
    return True


class _InsertResult:
    __slots__ = ("inserted_id",)

    def __init__(self, inserted_id: str) -> None:
        self.inserted_id = inserted_id


class JsonCursor:
    def __init__(self, coll_name: str, filt: dict[str, Any]) -> None:
        self._coll_name = coll_name
        self._filt = filt
        self._sort_key: str | None = None
        self._sort_dir: int = -1
        self._lim: int | None = None
        self._items: list[dict[str, Any]] | None = None
        self._idx = 0

    def sort(self, key: str, direction: int) -> JsonCursor:
        self._sort_key = key
        self._sort_dir = direction
        return self

    def limit(self, n: int) -> JsonCursor:
        self._lim = n
        return self

    def __aiter__(self) -> JsonCursor:
        return self

    async def __anext__(self) -> dict[str, Any]:
        if self._items is None:
            async with _lock:
                data = _read_file()
                rows = [d.copy() for d in data[self._coll_name] if _matches(d, self._filt)]
            key = self._sort_key
            if key:
                def sort_key(row: dict[str, Any]) -> float:
                    v = row.get(key)
                    if isinstance(v, datetime):
                        return v.timestamp()
                    if isinstance(v, (int, float)):
                        return float(v)
                    if isinstance(v, str):
                        try:
                            return float(v)
                        except ValueError:
                            return float("-inf")
                    return float("-inf")

                rows.sort(key=sort_key, reverse=(self._sort_dir < 0))
            if self._lim is not None:
                rows = rows[: self._lim]
            self._items = rows
            self._idx = 0
        if self._idx >= len(self._items):
            raise StopAsyncIteration
        doc = self._items[self._idx]
        self._idx += 1
        return doc


class JsonCollection:
    def __init__(self, name: str) -> None:
        self.name = name

    def find(self, filt: dict[str, Any]) -> JsonCursor:
        return JsonCursor(self.name, filt)

    async def find_one(self, filt: dict[str, Any]) -> dict[str, Any] | None:
        async with _lock:
            data = _read_file()
            for doc in data[self.name]:
                if _matches(doc, filt):
                    return doc.copy()
        return None

    async def insert_one(self, doc: dict[str, Any]) -> _InsertResult:
        async with _lock:
            data = _read_file()
            new_doc = {**doc}
            if "_id" not in new_doc:
                new_doc["_id"] = _new_id()
            data[self.name].append(new_doc)
            _write_file(data)
            return _InsertResult(new_doc["_id"])

    async def count_documents(self, filt: dict[str, Any]) -> int:
        async with _lock:
            data = _read_file()
            if not filt:
                return len(data[self.name])
            return sum(1 for d in data[self.name] if _matches(d, filt))


class JsonDatabase:
    def __init__(self) -> None:
        self.organizations = JsonCollection("organizations")
        self.jobs = JsonCollection("jobs")
        self.screenings = JsonCollection("screenings")

    async def command(self, cmd: str) -> dict[str, Any]:
        if cmd == "ping":
            return {"ok": 1}
        raise NotImplementedError(cmd)


_json_singleton: JsonDatabase | None = None


def get_json_database() -> JsonDatabase:
    global _json_singleton
    if _json_singleton is None:
        _json_singleton = JsonDatabase()
    return _json_singleton
