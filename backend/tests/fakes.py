"""In-memory async Mongo-like fakes for unit tests (no real MongoDB)."""

import copy
from datetime import datetime, timezone
from types import SimpleNamespace

from bson import ObjectId
from pymongo.errors import DuplicateKeyError


def _norm(value):
    """Normalize datetimes for comparison like MongoDB does server-side:
    naive values are treated as UTC."""
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)
    return value


def _match(doc: dict, query: dict) -> bool:
    for key, condition in (query or {}).items():
        if key == "$or":
            if not any(_match(doc, q) for q in condition):
                return False
            continue
        if key == "$and":
            if not all(_match(doc, q) for q in condition):
                return False
            continue
        actual = _norm(doc.get(key))
        if isinstance(condition, dict):
            for op, val in condition.items():
                val = _norm(val)
                if op == "$exists":
                    if (key in doc) != bool(val):
                        return False
                elif op == "$gt":
                    if not (actual is not None and actual > val):
                        return False
                elif op == "$gte":
                    if not (actual is not None and actual >= val):
                        return False
                elif op == "$lt":
                    if not (actual is not None and actual < val):
                        return False
                elif op == "$lte":
                    if not (actual is not None and actual <= val):
                        return False
                elif op == "$ne":
                    if actual == val:
                        return False
                elif op == "$in":
                    if actual not in val:
                        return False
                else:
                    raise ValueError(f"unsupported op {op}")
        elif actual != _norm(condition):
            return False
    return True


def _apply_update(doc: dict, update: dict) -> None:
    for field, value in update.get("$set", {}).items():
        doc[field] = copy.deepcopy(value)
    for field, delta in update.get("$inc", {}).items():
        doc[field] = doc.get(field, 0) + delta
    for field, value in update.get("$setOnInsert", {}).items():
        if field not in doc:
            doc[field] = copy.deepcopy(value)


class FakeCursor:
    def __init__(self, docs):
        self._docs = list(docs)

    def sort(self, key, direction=1):
        # Accepts "field" or [(field, direction), ...]; missing values sort last.
        specs = key if isinstance(key, list) else [(key, direction)]
        for field, direction in reversed(specs):
            present = [d for d in self._docs if d.get(field) is not None]
            missing = [d for d in self._docs if d.get(field) is None]
            present.sort(key=lambda d: _norm(d.get(field)), reverse=direction < 0)
            self._docs = present + missing
        return self

    def skip(self, n):
        self._docs = self._docs[n:]
        return self

    def limit(self, n):
        self._docs = self._docs[:n]
        return self

    async def to_list(self, length=None):
        docs = self._docs[:length] if length else list(self._docs)
        return [copy.deepcopy(d) for d in docs]

    def __aiter__(self):
        return self

    async def __anext__(self):
        if not self._docs:
            raise StopAsyncIteration
        return copy.deepcopy(self._docs.pop(0))


class FakeCollection:
    def __init__(self):
        self.docs = []
        self.indexes = {}
        self._next_id = 0

    # -- reads -----------------------------------------------------------
    def find(self, query=None, projection=None):
        return FakeCursor(
            [d for d in self.docs if _match(d, query or {})]
        )

    async def find_one(self, query, projection=None):
        for d in self.docs:
            if _match(d, query or {}):
                return copy.deepcopy(d)
        return None

    async def count_documents(self, query):
        return len([d for d in self.docs if _match(d, query or {})])

    # -- writes ----------------------------------------------------------
    async def insert_one(self, doc):
        stored = copy.deepcopy(doc)
        stored.setdefault("_id", ObjectId())
        # Enforce unique indexes like MongoDB does.
        for spec in self.indexes.values():
            if not spec.get("unique"):
                continue
            keys = [k for k, _ in spec["key"]]
            if any(
                all(d.get(k) == stored.get(k) for k in keys) for d in self.docs
            ):
                raise DuplicateKeyError(
                    f"E11000 duplicate key error for index on {keys}"
                )
        self.docs.append(stored)
        return SimpleNamespace(inserted_id=stored["_id"])

    async def update_one(self, query, update, upsert=False, **kwargs):
        for d in self.docs:
            if _match(d, query or {}):
                _apply_update(d, update)
                return SimpleNamespace(matched_count=1, modified_count=1)
        if upsert:
            new = dict(query)
            # strip operator keys from query for the inserted doc
            new = {k: v for k, v in new.items() if not k.startswith("$")}
            _apply_update(new, update)
            await self.insert_one(new)
            return SimpleNamespace(matched_count=0, modified_count=0, upserted_id=new.get("_id"))
        return SimpleNamespace(matched_count=0, modified_count=0)

    async def find_one_and_update(
        self, query, update, upsert=False, return_document=None, **kwargs
    ):
        for d in self.docs:
            if _match(d, query or {}):
                _apply_update(d, update)
                return copy.deepcopy(d)
        if upsert:
            new = {k: v for k, v in (query or {}).items() if not k.startswith("$")}
            _apply_update(new, update)
            await self.insert_one(new)
            return copy.deepcopy(new)
        return None

    async def delete_one(self, query):
        for i, d in enumerate(self.docs):
            if _match(d, query or {}):
                del self.docs[i]
                return SimpleNamespace(deleted_count=1)
        return SimpleNamespace(deleted_count=0)

    # -- indexes ---------------------------------------------------------
    async def create_index(self, keys, unique=False, **kwargs):
        name = "_".join(f"{k}_{v}" for k, v in keys)
        self.indexes[name] = {"key": list(keys), "unique": unique}
        return name

    async def index_information(self):
        return {name: {"key": spec["key"]} for name, spec in self.indexes.items()}

    async def drop_index(self, name):
        self.indexes.pop(name, None)


class FakeDB:
    def __init__(self):
        self._collections = {}

    def __getitem__(self, name):
        if name not in self._collections:
            self._collections[name] = FakeCollection()
        return self._collections[name]

    def collection(self, name):
        return self[name]
