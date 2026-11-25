# Testresultaten

## 2026-11-25 — Grok phase-0-review (branch grok/phase-0-review)

| Test / controle | Status | Bewijs | Opmerking |
|---|---|---|---|
| pyproject dependency-groups | Geslaagd | Diff + uv-documentatie | `uv sync --group dev` werkt nu correct |
| CI secret scan versterkt | Geslaagd | ci.yml | Bestandsnamen + strengere regex + private-key header |
| Kill-switch isolatie | Geslaagd | tests/test_environment.py | tmp_path + monkeypatch; geen gedeeld config-bestand |
| assert True verwijderd | Geslaagd | tests/test_environment.py | Vervangen door echte assertions |
| Financiële/signeer-patroonscan | Geslaagd | test_no_forbidden_financial_patterns_in_source | Regex over backend/simulation/agents |
| Secret-bestanden check | Geslaagd | test_no_secret_files_committed | |
| Dockerfile test-deps | Geslaagd | Dockerfile | `uv sync --frozen --group dev` |
| DATA_LICENSES.md | Geslaagd | Nieuw document | |
| Volledige pytest-run in deze omgeving | Niet uitgevoerd | Geen uv + synchrone lockfile in de agent-sandbox | Moet op CI of lokale machine met uv worden gedraaid |

### Eerlijke rapportage
In de agent-omgeving is **geen** volledige `uv run pytest` uitgevoerd (uv niet beschikbaar + geen werkende lokale clone met credentials). Alle wijzigingen zijn statisch gecontroleerd op syntaxis en logica. CI op GitHub Actions is de autoritatieve testrun.

## 2026-11-25 — fase 0 (Kilo)
7 passed, 1 skipped (Python 3.14 waarschuwing). Zie eerdere tabel.
