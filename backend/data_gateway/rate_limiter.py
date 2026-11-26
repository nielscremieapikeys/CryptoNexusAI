"""Rate-limitbeheer per databron.

Houdt bij hoeveel requests/weight per bron zijn gebruikt, zodat de
toegestane limieten niet worden overschreden. Geen externe dependencies.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Optional

from .models import DataSource, RateLimitInfo
from .exceptions import RateLimitExceededError


@dataclass
class RateLimitState:
    """Huidige rate-limit status voor één bron."""

    source: DataSource
    max_requests_per_minute: int
    max_weight_per_minute: Optional[int] = None
    request_count: int = 0
    weight_used: int = 0
    window_start: float = field(default_factory=time.time)
    retry_after_seconds: Optional[int] = None
    retry_after_until: Optional[float] = None  # Unix timestamp wanneer retry_after verloopt

    def reset_window_if_needed(self) -> None:
        """Reset de teller wanneer het venster van 1 minuut is verstreken."""
        now = time.time()
        if now - self.window_start >= 60.0:
            self.window_start = now
            self.request_count = 0
            self.weight_used = 0
            # retry_after verloopt niet automatisch met window reset
            # die heeft eigen expiry
        # Check of retry_after verlopen is
        if self.retry_after_until is not None and now >= self.retry_after_until:
            self.retry_after_seconds = None
            self.retry_after_until = None

    def can_proceed(self, weight: int = 1) -> bool:
        """Controleert of een request met gegeven weight kan worden gedaan."""
        self.reset_window_if_needed()
        # Check retry_after eerst
        if self.retry_after_seconds is not None and self.retry_after_until is not None:
            if time.time() < self.retry_after_until:
                return False
        if self.request_count >= self.max_requests_per_minute:
            return False
        if self.max_weight_per_minute is not None:
            if self.weight_used + weight > self.max_weight_per_minute:
                return False
        return True

    def record(self, weight: int = 1) -> None:
        """Registreert een uitgevoerd request."""
        self.request_count += 1
        self.weight_used += weight

    def set_retry_after(self, seconds: int) -> None:
        """Stelt een wachtijd in na een rate-limit fout."""
        self.retry_after_seconds = seconds
        self.retry_after_until = time.time() + seconds

    def to_info(self) -> RateLimitInfo:
        """Converteert naar een RateLimitInfo model."""
        return RateLimitInfo(
            source=self.source,
            requests_remaining=max(0, self.max_requests_per_minute - self.request_count),
            reset_after_seconds=(
                max(0, int(60.0 - (time.time() - self.window_start)))
                if self.window_start
                else None
            ),
            weight_used=self.weight_used,
            weight_limit=self.max_weight_per_minute,
        )


class RateLimiter:
    """Beheert rate-limits voor meerdere databronnen."""

    # Bekende limieten (openbaar gedocumenteerd):
    # Binance: 1200 weight units per minute voor publieke endpoints
    # CoinGecko Free: ~10-30 calls per minute (conservatief 10)
    DEFAULTS: dict[DataSource, dict[str, object]] = {
        DataSource.BINANCE_PUBLIC: {
            "max_requests_per_minute": 1200,
            "max_weight_per_minute": 1200,
        },
        DataSource.COINGECKO_FREE: {
            "max_requests_per_minute": 10,
            "max_weight_per_minute": None,
        },
    }

    def __init__(self, custom_limits: dict[DataSource, dict[str, object]] | None = None) -> None:
        self._states: dict[DataSource, RateLimitState] = {}
        limits = dict(self.DEFAULTS)
        if custom_limits:
            for src, cfg in custom_limits.items():
                limits[src] = cfg
        for source, cfg in limits.items():
            self._states[source] = RateLimitState(
                source=source,
                max_requests_per_minute=int(cfg["max_requests_per_minute"]),  # type: ignore[arg-type]
                max_weight_per_minute=(
                    int(cfg["max_weight_per_minute"])  # type: ignore[arg-type]
                    if cfg.get("max_weight_per_minute") is not None
                    else None
                ),
            )

    def acquire(self, source: DataSource, weight: int = 1) -> None:
        """Reserveert rate-limit ruimte voor een request.

        Raises RateLimitExceededError wanneer de limiet is bereikt.
        """
        state = self._states[source]
        if not state.can_proceed(weight=weight):
            retry_after = state.retry_after_seconds
            if retry_after is None:
                retry_after = max(0, int(60.0 - (time.time() - state.window_start)))
            raise RateLimitExceededError(
                source=source.value, retry_after_seconds=retry_after
            )
        state.record(weight=weight)

    def record_response_weight(self, source: DataSource, weight: int) -> None:
        """Werkt de weight bij op basis van een antwoordheader (bijv. Binance)."""
        state = self._states[source]
        state.weight_used = max(state.weight_used, weight)

    def get_info(self, source: DataSource) -> RateLimitInfo:
        """Retourneert de huidige rate-limit status voor een bron."""
        return self._states[source].to_info()

    def set_retry_after(self, source: DataSource, seconds: int) -> None:
        """Stelt een wachtijd in na een 429/rate-limit respons."""
        self._states[source].set_retry_after(seconds)

    def all_info(self) -> list[RateLimitInfo]:
        """Retourneert de status van alle bronnen."""
        return [state.to_info() for state in self._states.values()]
