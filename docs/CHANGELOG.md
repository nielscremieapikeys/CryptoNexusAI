# Changelog

## 2026-11-25 — fase 0 kwaliteitscontrole (kilo/phase-0 branch)
- Fase-0 acceptatiecriteria uit MASTERPLAN §10.17 nagegaan en ontbrekende items toegevoegd.
- `uv.lock` dependency lockfile gegenereerd met `uv lock` (14 packages, requires-python >=3.12).
- `.github/workflows/ci.yml` toegevoegd: test-run op Python 3.12 en 3.13, secret scan, signeerbibliotheek-check (CI faalt bij detectie), pytest-run.
- `backend/kill_switch.py` toegevoegd: kill-switch skelet met vlagbestand `config/kill.switch`.
- `Dockerfile` toegevoegd: container skeleton (Python 3.12-slim, geen wallet/signeer-libs, papertrading-only).
- `config/secrets.scan` toegevoegd: geheimenscan-configuratie en scan-patronen.
- `docs/DECISIONS_LOG_TEMPLATE.md` toegevoegd: beslissingslog-sjabloon.
- `tests/test_environment.py` uitgebreid met kill-switch tests en signing-library lockfile check (8 tests totaal).
- Python 3.14 compatibiliteitswaarschuwing toegevoegd (masterplan specificeert 3.12+; Freqtrade compatibiliteit nog onbekend).
- Alle 8 tests uitgevoerd: 7 passed, 1 skipped.

## 2026-11-25 — fase 0 basis (vorige commit)
- Projectmappen aangemaakt: backend, frontend, agents, simulation, data, tests, config, logs (elk met .gitkeep).
- 9 docs-bestanden aangemaakt als lege plaatshouders.
- .gitignore uitgebreid met CryptoNexusAI-specifieke uitsluitingen.
- pyproject.toml, config/example.yaml, backend/__init__.py, DEVELOPMENT.md toegevoegd.
- 4/4 tests geslaagd.
- Git-branch kilo/phase-0 aangemaakt vanuit main.

## 2026-11-25 — voorbereiding (nog geen release)
- Onafhankelijk project opgezet volgens gebruikersmeldingen.
- Audit en gedeelde projectdocumentatie voorbereid.
- Geen werkende applicatie of gevalideerde koppelingen opgeleverd.
