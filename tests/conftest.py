"""Netwerkblokkade voor offline-fase-0 tests.

Tests gemarkeerd met @pytest.mark.offline mogen geen netwerktoegang hebben.
Deze fixture blokkeert socket.connect() voor dergelijke tests, zodat
onbedoelde externe calls direct falen in plaats van stil te slagen.
"""

from __future__ import annotations

import socket
from typing import Any

import pytest


def _block_connect(self: Any, address: Any, *args: Any, **kwargs: Any) -> None:
    raise OSError("Netwerktoegang geblokkeerd voor offline-fase-0 test")


@pytest.fixture(autouse=True)
def _block_network_for_offline_tests(request: pytest.FixtureRequest) -> None:
    """Blokkeert netwerktoegang voor tests met de 'offline' marker."""
    if "offline" in request.node.keywords:
        original_connect = socket.socket.connect
        socket.socket.connect = _block_connect  # type: ignore[method-assign]
        try:
            yield
        finally:
            socket.socket.connect = original_connect  # type: ignore[method-assign]
    else:
        yield
