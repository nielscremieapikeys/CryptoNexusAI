# Bekende problemen en open vragen

## Opgelost in grok/phase-0-review
- CI installeerde ontwikkelafhankelijkheden mogelijk fout (optional-dependencies vs dependency-groups) — opgelost.
- Geheimenscan was te zwak — aangescherpt.
- `assert True` en gedeelde kill-switch-config in tests — opgelost (geïsoleerd).
- Dockerfile installeerde geen pytest — opgelost.
- Ontbrekende datalicentiedocumentatie — `docs/DATA_LICENSES.md` toegevoegd (verificatie van terms nog open).

## Nog open
- API-beschikbaarheid, actuele prijzen, voorwaarden en licenties uit de Claude-audit zijn **niet** onafhankelijk gecontroleerd (zie DATA_LICENSES.md).
- Cloudmodelkeuze niet bevestigd (standaard lokaal).
- Hardware: 88 GB vrije SSD; masterplan adviseert ≥ 200 GB voor latere Parquet-data.
- Python 3.14 op de ontwikkelmachine van de gebruiker vs. aanbevolen 3.12-lijn; compatibiliteit met toekomstige backtest-libs onbekend.
- Docker / WSL2 / Ollama niet geïnstalleerd op de gebruikersmachine (niet verplicht voor fase 0).
- CI-workflow is aangepast maar de autoritatieve run gebeurt pas na push (deze branch).
- Geen netwerk-isolatie op OS-niveau in tests (alleen marker `offline` + geen netwerkcalls in de huidige tests). Echte netwerkblokkade (bijv. `pytest` met network-disabled of container `--network none`) is nog niet afgedwongen.
- Nog geen implementatie of integratietests voor databronnen, ledger, backtests of agents.
- Beslissingslog-sjabloon aanwezig; concrete beslissingen blijven in DECISIONS.md.
