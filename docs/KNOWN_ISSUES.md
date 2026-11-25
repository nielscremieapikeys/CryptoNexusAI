# Bekende problemen en open vragen

## Fase 0 validatie — resterende punten
- **GitHub push geblokkeerd**: GitHub-account geschorst (403). Commit `d999013` (kilo/phase-0) en validatiewijzigingen staan alleen lokaal op `kilo/phase-0-validation`. Push vereist accountherstel.
- **Python 3.12 niet lokaal beschikbaar**: ontwikkelmachine heeft Python 3.14.6; masterplan specificeert 3.12+. Dockerfile en pyproject.toml richten zich op 3.12+, maar lokale tests draaien op 3.14.6. `test_python_version_compatibility_warning` is overgeslagen.
- **SSD-ruimte**: 88 GB vrije ruimte; masterplan adviseert ≥ 200 GB voor latere Parquet-data (fase 1+).
- **Docker / WSL2 / Ollama**: niet geïnstalleerd op de gebruikersmachine. Dockerfile bestaat maar kan niet lokaal worden gebouwd.
- **CI nog niet uitgevoerd op GitHub Actions**: workflow is aangepast maar de autoritatieve run gebeurt pas na push (geblokkeerd door account schorsing).
- **Netwerk-isolatie**: conftest.py blokkeert `socket.connect` voor offline tests, maar geen OS-niveau netwerkblokkade (bijv. container `--network none`) is afgedwongen lokaal.

## Overige bekende problemen
- API-beschikbaarheid, actuele prijzen, voorwaarden en licenties uit de Claude-audit zijn **niet** onafhankelijk gecontroleerd (zie DATA_LICENSES.md).
- Cloudmodelkeuze niet bevestigd (standaard lokaal).
- Nog geen implementatie of integratietests voor databronnen, ledger, backtests of agents.
- Beslissingslog-sjabloon aanwezig; concrete beslissingen blijven in DECISIONS.md.

## Projectgrenzen (ongewijzigd)
- Uitsluitend crypto-onderzoek, backtesting en papertrading met fictief geld.
- Geen echte orders, exchange-accountkoppelingen, walletverbindingen, mining, transactiesignering of betaalfuncties.
- Geen betaalde diensten zonder expliciete toestemming.
- Geen secrets in Git, logs of prompts.
