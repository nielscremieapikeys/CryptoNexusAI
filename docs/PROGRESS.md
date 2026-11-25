# Voortgang

## 25 november 2026 — Grok phase-0-review
- Branch `grok/phase-0-review` aangemaakt vanuit `kilo/phase-0`.
- Onafhankelijke controle van ChatGPT-bevindingen uitgevoerd; bevestigde problemen opgelost:
  - `pyproject.toml`: overgeschakeld op `[dependency-groups]` zodat `uv sync --group dev` in CI correct werkt.
  - Geheimenscan in CI aangescherpt (bestandsnamen + strengere regex, private-key headers).
  - Tests versterkt: `assert True` verwijderd, kill-switch tests volledig geïsoleerd via `tmp_path` + monkeypatch, broncode-scan op verboden financiële/signeerpatronen, check op geheime bestanden.
  - Dockerfile: installeert nu de dev-groep (pytest beschikbaar), nutteloze `kill.switch.off` verwijderd, duidelijker paper-only intent.
  - `docs/DATA_LICENSES.md` toegevoegd met openstaande verificatie van databronvoorwaarden.
  - CI-triggers uitgebreid met de review-branch; offline marker gebruikt.
- Geen merge naar main. Fase 1 niet gestart.
- Tests lokaal in deze omgeving: statische analyse + syntactische correctheid; volledige pytest-run vereist uv + lockfile-sync op een machine met de juiste Python.

## 25 november 2026 — fase 0 afgerond (Kilo)
- Alle projectdocumenten gelezen.
- Hardware en software geïnventariseerd.
- Lockfile, CI, kill-switch, Dockerfile, testomgeving en documentatie toegevoegd.
- 7/8 tests geslaagd (1 skipped voor Python 3.14-waarschuwing).

## Exacte volgende stap
ChatGPT of gebruiker reviewt branch `grok/phase-0-review`. Na goedkeuring eventueel mergen naar een stabilisatie-branch of main. Fase 1 (data) start pas na expliciete opdracht.
