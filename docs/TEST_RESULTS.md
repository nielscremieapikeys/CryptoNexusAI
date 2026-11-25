# Testresultaten

## 2026-11-25 — fase 0 kwaliteitscontrole, branch kilo/phase-0, commit (nog niet gedaan)

| Test | Status | Bewijs | Datum | Branch |
|---|---|---|---|---|
| Mappenstructuur | Geslaagd | filesystemcontrole via tree | 2026-11-25 | kilo/phase-0 |
| Documenten gelezen | Geslaagd | 9 docs + Welkom.md gecontroleerd | 2026-11-25 | kilo/phase-0 |
| Hardware-inventarisatie | Geslaagd | Get-ComputerInfo, Get-PSDrive | 2026-11-25 | kilo/phase-0 |
| Dev-software check | Geslaagd | python/git/node/pytest/mypy/pandas/uv versies | 2026-11-25 | kilo/phase-0 |
| .gitignore beveiliging | Geslaagd | secrets/.env/logs/db/Obsidian uitgesloten | 2026-11-25 | kilo/phase-0 |
| Lockfile (uv.lock) | Geslaagd | `uv lock` gegenereerd, 14 packages | 2026-11-25 | kilo/phase-0 |
| CI-workflow | Geslaagd | .github/workflows/ci.yml aangemaakt | 2026-11-25 | kilo/phase-0 |
| Geheimenscan | Geslaagd | config/secrets.scan + CI scan-stap | 2026-11-25 | kilo/phase-0 |
| Kill-switch | Geslaagd | backend/kill_switch.py + tests | 2026-11-25 | kilo/phase-0 |
| Container skeleton | Geslaagd | Dockerfile aangemaakt | 2026-11-25 | kilo/phase-0 |
| Fictief-geld-controle | Geslaagd | tests/test_environment.py | 2026-11-25 | kilo/phase-0 |
| pytest testrun | Geslaagd | 7 passed, 1 skipped | 2026-11-25 | kilo/phase-0 |

### Testdetails: tests/test_environment.py
| Test | Resultaat |
|---|---|
| test_pytest_environment_available | PASSED |
| test_python_version_meets_minimum | PASSED (Python 3.14.6 >= 3.12) |
| test_python_version_compatibility_warning | SKIPPED (Python 3.14 nieuwer dan aanbevolen 3.12) |
| test_paper_trading_only_no_real_orders | PASSED |
| test_no_real_order_functions_in_backend | PASSED |
| test_kill_switch_default_inactive | PASSED |
| test_kill_switch_activation | PASSED |
| test_no_signing_libraries_in_lockfile | PASSED |

### Opmerking
Registreer per test datum, branch/commit, commando, verwacht en werkelijk resultaat, en eventuele fouten. Geen externe databronnen nog getest (Contract- en datakwaliteitstests vereist voor fase 1).
