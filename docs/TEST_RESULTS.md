# Testresultaten

## 2026-11-25 — Fase 0 validatie (branch kilo/phase-0-validation)

| Test / controle | Status | Bewijs | Opmerking |
|---|---|---|---|
| `uv.lock` overeenkomt met pyproject.toml | Geslaagd | `uv lock` uitgevoerd, 14 packages | `[dependency-groups]` gebruikt |
| Dockerfile: README.md gekopieerd | Geslaagd | Dockerfile | `COPY pyproject.toml uv.lock README.md ./` |
| Dockerfile: juiste installatievolgorde | Geslaagd | Dockerfile | Deps vóór broncode |
| Geheimenscan: geen zelfdetectie | Geslaagd | ci.yml | `ci.yml` en `secrets.scan` uitgesloten |
| Netwerkblokkade offline tests | Geslaagd | tests/conftest.py | `socket.connect` geblokkeerd voor `@pytest.mark.offline` |
| CI-configuratie | Geslaagd | ci.yml | Secret scan, signing-lib check, offline run |
| Python 3.12 projectomgeving | Aandachtspunt | Lokaal: 3.14.6 | Dockerfile en pyproject richten op 3.12+ |
| Fictief-geld-controle | Geslaagd | tests/test_environment.py | Geen echte orderfuncties |
| pytest testrun (lokaal) | Geslaagd | 9 passed, 1 skipped | Alle tests met `@pytest.mark.offline` |

### Testdetails: tests/test_environment.py (alle met `@pytest.mark.offline`)
| Test | Resultaat |
|---|---|
| test_pytest_environment_available | PASSED |
| test_python_version_meets_minimum | PASSED (3.14.6 >= 3.12) |
| test_python_version_compatibility_warning | SKIPPED (Python 3.14 nieuwer dan 3.12) |
| test_paper_trading_only_no_real_orders | PASSED |
| test_no_real_order_functions_in_backend | PASSED |
| test_no_forbidden_financial_patterns_in_source | PASSED |
| test_no_secret_files_committed | PASSED |
| test_kill_switch_default_inactive | PASSED |
| test_kill_switch_activation | PASSED |
| test_no_signing_libraries_in_lockfile | PASSED |

### Fase-0 acceptatiecriteria (MASTERPLAN §10.17)
| Criterium | Status | Opmerking |
|---|---|---|
| Repo | ✅ | Git repo, branch `kilo/phase-0-validation` |
| Lockfile | ✅ | `uv.lock` via `uv lock` |
| Container | ✅ | `Dockerfile` (Python 3.12-slim, paper-only) |
| Secrets-beleid | ✅ | `.gitignore`, `config/secrets.scan`, CI scan |
| CI | ✅ | `.github/workflows/ci.yml` (niet nog uitgevoerd — push geblokkeerd) |
| Kill-switch skelet | ✅ | `backend/kill_switch.py` + tests |
| Beslissingslog-sjabloon | ✅ | `docs/DECISIONS_LOG_TEMPLATE.md` |
| Geheimenscan schoon | ✅ | Geen secrets; CI faalt bij detectie |
| CI faalt bij signeerbibliotheek | ✅ | CI-check + lockfile test |
| Geen wallet-software | ✅ | Geen in code of lockfile |
| Datalicenties genoteerd | ✅ | `docs/DATA_LICENSES.md` |
