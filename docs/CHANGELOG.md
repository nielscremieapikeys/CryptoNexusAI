# Changelog

## 2026-11-25 — Grok phase-0-review
- Bevestigde tekortkomingen uit onafhankelijke review opgelost:
  - `pyproject.toml`: `[dependency-groups]` i.p.v. `optional-dependencies` zodat `uv sync --group dev` werkt.
  - CI: sterkere geheimenscan, correcte dependency-sync, triggers voor review-branch, offline tests.
  - Tests: geen `assert True`; kill-switch volledig geïsoleerd; scan op verboden financiële/signeerpatronen; check op secret-bestanden.
  - Dockerfile: installeert test-dependencies, paper-only flags, geen nutteloos vlagbestand.
  - `docs/DATA_LICENSES.md` toegevoegd (openstaande verificatie databronvoorwaarden).
- Branch: `grok/phase-0-review` (niet gemerged naar main).

## 2026-11-25 — fase 0 kwaliteitscontrole (kilo/phase-0 branch)
- Fase-0 acceptatiecriteria nagegaan en ontbrekende items toegevoegd.
- `uv.lock`, CI-workflow, kill-switch, Dockerfile, testuitbreidingen, beslissingslog-sjabloon.
- 7 passed, 1 skipped.

## 2026-11-25 — fase 0 basis
- Projectmappen, docs-plaatshouders, .gitignore, pyproject.toml, config/example.yaml, DEVELOPMENT.md.

## 2026-11-25 — voorbereiding
- Onafhankelijk project opgezet. Audit en documentatie voorbereid.
