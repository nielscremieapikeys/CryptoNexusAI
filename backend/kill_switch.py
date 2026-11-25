"""Kill-switch skelet voor CryptoNexusAI.

Een enkele vlag die alle cycli stopt. Geen echte orders, geen wallet-toegang,
geen transactiesignering. Alleen fictief geld (papertrading).
"""

from __future__ import annotations

from pathlib import Path

KILL_SWITCH_FILE = Path(__file__).resolve().parent.parent / "config" / "kill.switch"


def is_kill_switch_active() -> bool:
    """Retourneert True wanneer de kill-switch actief is.

    De kill-switch wordt geactiveerd door het aanmaken van het bestand
    config/kill.switch. Elke cyclus controleert deze vlag voordat er
    actie wordt ondernomen.
    """
    return KILL_SWITCH_FILE.exists()


def activate_kill_switch() -> None:
    """Activeert de kill-switch (maakt de vlagbestand aan)."""
    KILL_SWITCH_FILE.parent.mkdir(parents=True, exist_ok=True)
    KILL_SWITCH_FILE.write_text("kill-switch actief: alle cycli gestopt\n", encoding="utf-8")


def deactivate_kill_switch() -> None:
    """Deactiveert de kill-switch (verwijdert het vlagbestand)."""
    if KILL_SWITCH_FILE.exists():
        KILL_SWITCH_FILE.unlink()


__all__ = ["is_kill_switch_active", "activate_kill_switch", "deactivate_kill_switch"]
