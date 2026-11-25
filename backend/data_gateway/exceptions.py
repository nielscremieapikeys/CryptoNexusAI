"""Aangepaste uitzonderingen voor de Data Gateway & Store."""

from __future__ import annotations


class GatewayError(Exception):
    """Basis-exceptie voor Data Gateway fouten."""

    def __init__(self, message: str, source: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.source = source

    def __str__(self) -> str:
        if self.source:
            return f"{self.message} (bron: {self.source})"
        return self.message


class SourceUnavailableError(GatewayError):
    """De databron is tijdelijk niet beschikbaar."""

    def __init__(self, source: str, detail: str | None = None) -> None:
        msg = f"Databron '{source}' is niet beschikbaar"
        if detail:
            msg += f": {detail}"
        super().__init__(msg)
        self.source = source
        self.detail = detail


class RateLimitExceededError(GatewayError):
    """Rate-limit van de bron is bereikt."""

    def __init__(
        self, source: str, retry_after_seconds: int | None = None
    ) -> None:
        msg = f"Rate-limit bereikt voor bron '{source}'"
        if retry_after_seconds is not None:
            msg += f", probeer opnieuw over {retry_after_seconds}s"
        super().__init__(msg)
        self.source = source
        self.retry_after_seconds = retry_after_seconds


class InvalidDataError(GatewayError):
    """Ontvangen data voldoet niet aan het verwachte schema."""

    def __init__(
        self,
        message: str,
        source: str | None = None,
        row: int | None = None,
    ) -> None:
        msg = message
        if row is not None:
            msg += f" (rij {row})"
        super().__init__(msg)
        self.source = source
        self.row = row


class StorageError(GatewayError):
    """Fout bij lezen/schrijven naar lokale opslag."""

    def __init__(self, message: str, operation: str | None = None) -> None:
        msg = message
        if operation:
            msg += f" (bewerking: {operation})"
        super().__init__(msg)
        self.operation = operation


__all__ = [
    "GatewayError",
    "SourceUnavailableError",
    "RateLimitExceededError",
    "InvalidDataError",
    "StorageError",
]
