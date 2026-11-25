# Testresultaten

## 2026-11-25 — fase 0, branch kilo/phase-0, commit (nog niet gedaan)

| Test | Status | Bewijs | Datum | Branch/Commit |
|---|---|---|---|---|
| Mappenstructuur | Geslaagd | filesystemcontrole via tree | 2026-11-25 | kilo/phase-0 |
| Documenten gelezen | Geslaagd | 9 docs + Welkom.md gecontroleerd | 2026-11-25 | kilo/phase-0 |
| Hardware-inventarisatie | Geslaagd | Get-ComputerInfo, Get-PSDrive | 2026-11-25 | kilo/phase-0 |
| Dev-software check | Geslaagd | python/git/node/pytest/mypy/pandas versies | 2026-11-25 | kilo/phase-0 |
| .gitignore beveiliging | Geslaagd | secrets/.env/logs/db/Obsidian uitgesloten | 2026-11-25 | kilo/phase-0 |
| Fictief-geld-controle | Geslaagd | tests/test_environment.py (4/4) | 2026-11-25 | kilo/phase-0 |
| pytest testrun | Geslaagd | 4 passed in 0.05s | 2026-11-25 | kilo/phase-0 |

### Testdetails: tests/test_environment.py
- `test_pytest_environment_available` — PASSED
- `test_python_version_meets_minimum` — PASSED (Python 3.14.6 >= 3.12)
- `test_paper_trading_only_no_real_orders` — PASSED (virtuele berekening, geen echte order)
- `test_no_real_order_functions_in_backend` — PASSED (geen create_order/place_order/submit_order/send_order)

### Opmerking
Registreer per test datum, branch/commit, commando, verwacht en werkelijk resultaat, en eventuele fouten. Geen externe databronnen nog getest (Contract- en datakwaliteitstests vereist voor fase 1).
