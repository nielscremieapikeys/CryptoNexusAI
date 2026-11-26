"""Netwerkblokkade voor offline-fase-0 tests.

Tests gemarkeerd met @pytest.mark.offline mogen geen netwerktoegang hebben.
Deze fixture blokkeert socket.connect() voor dergelijke tests, zodat
onbedoelde externe calls direct falen in plaats van stil te slagen.

Let op: localhost/loopback verbindingen worden toegestaan omdat asyncio
op Windows socket.socketpair() gebruikt voor de event loop.
"""

from __future__ import annotations

import socket
from typing import Any

import pytest

# Sla de originele connect op vóór patching
_original_socket_connect = socket.socket.connect


def _is_local_address(address: Any) -> bool:
    """Check of adres lokaal is (localhost/loopback)."""
    if isinstance(address, tuple) and len(address) >= 2:
        host = address[0]
        return host in ("127.0.0.1", "::1", "localhost", "0.0.0.0")
    return False


def _block_connect(self: Any, address: Any, *args: Any, **kwargs: Any) -> None:
    if _is_local_address(address):
        # Toestaan voor localhost (nodig voor asyncio event loop op Windows)
        return _original_socket_connect(self, address, *args, **kwargs)
    raise OSError("Netwerktoegang geblokkeerd voor offline-fase-0 test")


@pytest.fixture(autouse=True)
def _block_network_for_offline_tests(request: pytest.FixtureRequest) -> None:
    """Blokkeert netwerktoegang voor tests met de 'offline' marker."""
    if "offline" in request.node.keywords:
        socket.socket.connect = _block_connect  # type: ignore[method-assign]
        try:
            yield
        finally:
            socket.socket.connect = _original_socket_connect  # type: ignore[method-assign]
    else:
        yield
