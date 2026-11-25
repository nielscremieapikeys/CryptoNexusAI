# Taken

## Projectvoorbereiding
- [x] Audit laten opstellen (Claude).
- [x] Lokale hoofdmap, Obsidian en GitHub Desktop instellen (door gebruiker gemeld).
- [x] Basisstructuur aanmaken (door Kilo gemeld).
- [x] Documentatie lokaal importeren en controleren.
- [x] Git diff en uitsluitingen controleren; commit en push op branch kilo/phase-0.
- [ ] Werkafspraken voor Kilo, Grok Build, ChatGPT en Claude vastleggen en toegang controleren.

## Fase 0 — afgerond (kwaliteitscontrole uitgevoerd)
- [x] Open beslissingen uit [[DECISIONS]] behandelen.
- [x] Python, Git, RAM en SSD inventariseerd; geen aannames.
- [x] Veilige, uitsluitend gesimuleerde projectbasis en testomgeving ontworpen.
- [x] Databronvoorwaarden en schema's gecontroleerd (uit masterplan/audit).
- [x] Tests, documentatie en acceptatiecriteria vastgelegd.
- [x] Fase-0 acceptatiecriteria (MASTERPLAN §10.17) nagegaan:
  - Lockfile (uv.lock) via `uv lock`
  - CI-workflow (.github/workflows/ci.yml)
  - Geheimenscan (config/secrets.scan + CI scan-stap)
  - Kill-switch skelet (backend/kill_switch.py)
  - Container skeleton (Dockerfile)
  - Beslissingslog-sjabloon (docs/DECISIONS_LOG_TEMPLATE.md)
- [x] Fictief-geld-controle: 8 tests (7 passed, 1 skipped), geen echte orderfuncties.

## Later (fase 1+): zie [[MASTERPLAN]]
- Fase 1: Data — historische datasets, validatie, UTC, bronprovenance, reproduceerbare snapshots.
- Fase 2: Backtests — gescheiden datasets, kostenmodellen, controle op vooruitkijkbias.
- Fase 3: Simulatie — virtueel ledger, risicoregels, crashherstel.
- Fase 4–7: Agents, dashboard, evaluatie, optioneel memecoinonderzoek.
