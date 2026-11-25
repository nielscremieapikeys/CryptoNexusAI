"""Simpele in-memory cache met TTL voor API-responsen.

Voorkomt onnodige herhaalde calls naar dezelfde databron binnen een korte
tijdspanne. Geen externe dependencies.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class CacheEntry:
    """Eén cache-entry met vervaltijdstip."""

    value: Any
    expires_at: float

    def is_expired(self) -> bool:
        return time.time() > self.expires_at


class Cache:
    """Thread-unsafe in-memory cache met TTL per entry."""

    def __init__(self, default_ttl_seconds: int = 60) -> None:
        self._store: dict[str, CacheEntry] = {}
        self._default_ttl = default_ttl_seconds

    def get(self, key: str) -> Optional[Any]:
        """Retourneert de gecachete waarde of None wanneer niet aanwezig/vervallen."""
        entry = self._store.get(key)
        if entry is None:
            return None
        if entry.is_expired():
            del self._store[key]
            return None
        return entry.value

    def set(self, key: str, value: Any, ttl_seconds: Optional[int] = None) -> None:
        """Slaat een waarde op in de cache."""
        ttl = ttl_seconds if ttl_seconds is not None else self._default_ttl
        self._store[key] = CacheEntry(
            value=value, expires_at=time.time() + ttl
        )

    def delete(self, key: str) -> None:
        """Verwijdert een entry uit de cache."""
        self._store.pop(key, None)

    def clear(self) -> None:
        """Wis de volledige cache."""
        self._store.clear()

    def size(self) -> int:
        """Retourneert het aantal actuele (niet-vervallen) entries."""
        now = time.time()
        expired = [k for k, v in self._store.items() if v.is_expired()]
        for k in expired:
            del self._store[k]
        return len(self._store)

    def keys(self) -> list[str]:
        """Retourneert alle actuele cache-keys."""
        self.size()  # schoonmaken van verlopen entries
        return list(self._store.keys())
