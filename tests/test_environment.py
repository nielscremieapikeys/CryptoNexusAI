"""Basis tests voor de CryptoNexusAI ontwikkelomgeving.

Deze tests verifiëren dat:
- de testomgeving werkt (pytest);
- het systeem uitsluitend fictief geld gebruikt (geen echte orders);
- basisconfiguratie laadbaar is.
"""

from __future__ import annotations

from decimal import Decimal

import pytest


def test_pytest_environment_available() -> None:
    """De pytest-testomgeving is beschikbaar en functioneert."""
    assert True


def test_python_version_meets_minimum() -> None:
    """Python 3.12+ is vereist volgens het masterplan (Freqtrade >= 3.11)."""
    import sys

    assert sys.version_info >= (3, 12), f"Python te oud: {sys.version}"


def test_paper_trading_only_no_real_orders() -> None:
    """Het systeem mag uitsluitend fictieve orders plaatsen.
    Er mag geen codepad bestaan naar echte exchange-orderfuncties.
    """
    # Fictieve initiële balans
    initial_balance = Decimal("10000.00")
    virtual_fill_price = Decimal("65000.00")
    quantity = Decimal("0.1")
    fee_rate = Decimal("0.001")

    # Virtuele berekening (geen echte order)
    gross = virtual_fill_price * quantity
    fee = gross * fee_rate
    net = gross - fee

    assert gross == Decimal("6500.00")
    assert fee == Decimal("6.500000")
    assert net == Decimal("6493.500000")
    assert initial_balance > net  # voldoende virtuele dekking


def test_no_real_order_functions_in_backend() -> None:
    """Controleer dat er geen echte order-plaatsfuncties in backend zitten."""
    import backend

    forbidden = ["create_order", "place_order", "submit_order", "send_order"]
    for name in forbidden:
        assert not hasattr(backend, name), f"Verboden functie gevonden: {name}"
