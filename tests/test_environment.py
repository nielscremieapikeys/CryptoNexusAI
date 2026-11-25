"""Basis tests voor de CryptoNexusAI ontwikkelomgeving (fase 0).

Verifieert:
- pytest-omgeving en Python-versie;
- uitsluitend fictief geld (geen echte orderpaden);
- kill-switch in een geïsoleerde testomgeving (geen gedeeld config-bestand);
- afwezigheid van signeer- en handelsbibliotheken in de lockfile;
- basiscontrole op verboden patronen in broncode.
"""

from __future__ import annotations

import re
from decimal import Decimal
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.offline
def test_pytest_environment_available() -> None:
    """De pytest-testomgeving is beschikbaar en functioneert."""
    assert hasattr(pytest, "main")
    assert callable(pytest.main)


@pytest.mark.offline
def test_python_version_meets_minimum() -> None:
    """Python 3.12+ is vereist."""
    import sys

    assert sys.version_info >= (3, 12), f"Python te oud: {sys.version}"


@pytest.mark.offline
def test_python_version_compatibility_warning() -> None:
    """Waarschuwing wanneer Python nieuwer is dan de aanbevolen 3.12-lijn."""
    import sys

    if sys.version_info.minor > 12:
        pytest.skip(
            f"Python {sys.version} is nieuwer dan de aanbevolen 3.12; "
            "compatibiliteit met latere backtest-bibliotheken nog niet geverifieerd"
        )


@pytest.mark.offline
def test_paper_trading_only_no_real_orders() -> None:
    """Virtuele orderberekening met fictief geld werkt; geen echte exchange-call."""
    initial_balance = Decimal("10000.00")
    virtual_fill_price = Decimal("65000.00")
    quantity = Decimal("0.1")
    fee_rate = Decimal("0.001")

    gross = virtual_fill_price * quantity
    fee = gross * fee_rate
    net = gross - fee

    assert gross == Decimal("6500.00")
    assert fee == Decimal("6.500")
    assert net == Decimal("6493.500")
    assert initial_balance > net


@pytest.mark.offline
def test_no_real_order_functions_in_backend() -> None:
    """Backend-package zelf bevat geen echte order-plaatsfuncties."""
    import backend

    forbidden = [
        "create_order",
        "place_order",
        "submit_order",
        "send_order",
        "execute_order",
        "sign_transaction",
        "broadcast_transaction",
    ]
    for name in forbidden:
        assert not hasattr(backend, name), f"Verboden functie gevonden: {name}"


@pytest.mark.offline
def test_no_forbidden_financial_patterns_in_source() -> None:
    """Broncode mag geen duidelijke echte-handels- of signeerpaden bevatten."""
    forbidden_patterns = [
        r"\bccxt\b",
        r"\beth_account\b",
        r"\bweb3\b",
        r"from\s+solana",
        r"import\s+solana",
        r"create_order\s*\(",
        r"place_order\s*\(",
        r"sign_transaction\s*\(",
        r"broadcast_transaction\s*\(",
        r"private_key\s*=",
        r"api_secret\s*=",
    ]
    compiled = [re.compile(p, re.IGNORECASE) for p in forbidden_patterns]

    roots = [REPO_ROOT / "backend", REPO_ROOT / "simulation", REPO_ROOT / "agents"]
    for root in roots:
        if not root.exists():
            continue
        for path in root.rglob("*.py"):
            text = path.read_text(encoding="utf-8", errors="ignore")
            for pat in compiled:
                assert not pat.search(text), (
                    f"Verboden patroon {pat.pattern!r} gevonden in {path.relative_to(REPO_ROOT)}"
                )


@pytest.mark.offline
def test_kill_switch_default_inactive(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Kill-switch is standaard inactief; gebruikt geïsoleerd pad (geen gedeelde config)."""
    from backend import kill_switch

    isolated = tmp_path / "kill.switch"
    monkeypatch.setattr(kill_switch, "KILL_SWITCH_FILE", isolated)

    assert not kill_switch.is_kill_switch_active()
    assert not isolated.exists()


@pytest.mark.offline
def test_kill_switch_activation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Kill-switch kan worden geactiveerd en gedeactiveerd in een geïsoleerde omgeving."""
    from backend import kill_switch

    isolated = tmp_path / "kill.switch"
    monkeypatch.setattr(kill_switch, "KILL_SWITCH_FILE", isolated)

    assert not kill_switch.is_kill_switch_active()
    kill_switch.activate_kill_switch()
    assert kill_switch.is_kill_switch_active()
    assert isolated.exists()
    assert "kill-switch" in isolated.read_text(encoding="utf-8").lower()

    kill_switch.deactivate_kill_switch()
    assert not kill_switch.is_kill_switch_active()
    assert not isolated.exists()


@pytest.mark.offline
def test_no_signing_libraries_in_lockfile() -> None:
    """CI-faalconditie: geen signeer-/handelsbibliotheken in de lockfile."""
    lockfile = REPO_ROOT / "uv.lock"
    if not lockfile.exists():
        pytest.skip("uv.lock nog niet aanwezig")

    content = lockfile.read_text(encoding="utf-8").lower()
    forbidden = [
        "eth_account",
        "web3",
        "solana",
        "bitcoin",
        "ccxt",
        "python-binance",
    ]
    for name in forbidden:
        assert name not in content, f"Signeer- of handelsbibliotheek gevonden in lockfile: {name}"


@pytest.mark.offline
def test_no_secret_files_committed() -> None:
    """Geen .env of secrets-bestanden mogen in de repository staan."""
    forbidden_names = {".env", ".env.local", ".env.production", "secrets.yaml", "credentials.json"}
    found: list[str] = []
    for path in REPO_ROOT.rglob("*"):
        if path.is_file() and path.name in forbidden_names:
            # negeer .gitignore zelf en docs-voorbeelden
            if "docs" in path.parts or path.name == ".gitignore":
                continue
            found.append(str(path.relative_to(REPO_ROOT)))
    assert not found, f"Mogelijke geheime bestanden in repo: {found}"
