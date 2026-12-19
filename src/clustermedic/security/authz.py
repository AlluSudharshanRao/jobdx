"""API keys and roles. Keys are stored only as SHA-256 digests."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
from enum import IntEnum

from pydantic import BaseModel


class Role(IntEnum):
    INGEST = 0  # webhooks only: may create incidents, may not read them
    VIEWER = 1
    APPROVER = 2
    ADMIN = 3


class Principal(BaseModel):
    name: str
    role: Role


def hash_key(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


class KeyRing:
    """Loaded from ``CLUSTERMEDIC_API_KEYS``: ``{"<sha256>": {"name": "ana", "role": "approver"}}``."""

    def __init__(self, entries: dict[str, Principal]) -> None:
        self._entries = entries

    @classmethod
    def from_env(cls) -> KeyRing:
        raw = json.loads(os.environ.get("CLUSTERMEDIC_API_KEYS") or "{}")
        return cls({d: Principal(name=v["name"], role=Role[v["role"].upper()]) for d, v in raw.items()})

    @classmethod
    def from_plain(cls, keys: dict[str, Principal]) -> KeyRing:
        return cls({hash_key(k): p for k, p in keys.items()})

    def lookup_digest(self, digest: str) -> Principal | None:
        found: Principal | None = None
        for known, principal in self._entries.items():
            if hmac.compare_digest(known, digest):
                found = principal
        return found
