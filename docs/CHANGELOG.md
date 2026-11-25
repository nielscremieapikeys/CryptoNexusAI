# Changelog

## 2026-11-25 — Fase 0 validatie (kilo/phase-0-validation)
- `uv.lock` opnieuw gegenereerd met `uv lock` (komt overeen met pyproject.toml `[dependency-groups]`)
- Dockerfile gecorrigeerd: `README.md` wordt gekopieerd, juiste installatievolgorde (eerst pyproject/uv.lock, dan deps, dan broncode)
- Geheimenscan verbeterd: CI-workflow sluit `ci.yml` en `secrets.scan` uit om zelfdetectie te voorkomen
- Netwerkblokkade toegevoegd via `tests/conftest.py`: `socket.connect` geblokkeerd voor `@pytest.mark.offline` tests
- CI-configuratie gecontroleerd: secret scan, signing-library check, offline test-run op Python 3.12/3.13
- Alle tests lokaal uitgevoerd: 9 passed, 1 skipped
- Projectdocumentatie geactualiseerd

## 2026-11-25 — Grok phase-0-review (branch grok/phase-0-review)
- `pyproject.toml`: `[dependency-groups]` i.p.v. `optional-dependencies` zodat `uv sync --group dev` werkt.
- CI: sterkere geheimenscan, correcte dependency-sync, triggers voor review-branch, offline tests.
- Tests: geen `assert True`; kill-switch volledig geïsoleerd; scan op verboden financiële/signeerpatronen; check op secret-bestanden.
- Dockerfile: installeert test-dependencies, paper-only flags, geen nutteloos vlagbestand.
- `docs/DATA_LICENSES.md` toegevoegd (openstaande verificatie databronvoorwaarden).

## 2026-11-25 — Fase 0 kwaliteitscontrole (kilo/phase-0 branch)
- Fase-0 acceptatiecriteria nagegaan en ontbrekende items toegevoegd.
- `uv.lock`, CI-workflow, kill-switch, Dockerfile, testuitbreidingen, beslissingslog-sjabloon.
- 7 passed, 1 skipped.

## 2026-11-25 — Fase 0 basis
- Projectmappen, docs-plaatshouders, .gitignore, pyproject.toml, config/example.yaml, DEVELOPMENT.md.

## 2026-11-25 — Voorbereiding
- Onafhankelijk project opgezet. Audit en documentatie voorbereid.
