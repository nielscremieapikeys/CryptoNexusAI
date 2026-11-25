# Bekende problemen en open vragen

- API-beschikbaarheid, actuele prijzen, voorwaarden en licenties uit de Claude-audit zijn niet onafhankelijk gecontroleerd.
- Cloudmodelkeuze niet bevestigd (standaard lokaal, geen gevoelige gegevens versturen).
- `.gitkeep`-bestanden in `logs/` worden door .gitignore genegeerd; force-add indien gewenst.
- Controleer of Obsidian-pluginconfiguraties en lokale datasets geen geheimen of persoonsgegevens naar Git sturen.
- GitHub-toegang voor de andere AI-programma's is niet geverifieerd.
- **Hardware-aandachtspunt:** C-schijf heeft 88 GB vrije ruimte; masterplan adviseert ≥ 200 GB voor Parquet-data (fase 1+). Fase 0 heeft geen grote datasets, maar opslagbeheer moet worden opgevolgd.
- **Python-versie:** geïnstalleerd is Python 3.14.6; masterplan specificeert 3.12+ (Freqtrade vereist ≥ 3.11). Mogelijke compatibiliteitsproblemen met Freqtrade en andere pakketten in latere fases moeten worden getest. Test `test_python_version_compatibility_warning` is overgeslagen tot verificatie.
- **Ontbrekende software:** Docker, WSL2, Ollama niet geïnstalleerd. Niet verplicht voor fase 0, maar wel genoemd in masterplan. Dockerfile is toegevoegd als skeleton maar kan niet lokaal worden gebouwd zonder Docker.
- **CI:** GitHub Actions workflow aangemaakt maar niet nog uitgevoerd (vereist push naar GitHub).
- **Container:** Dockerfile aanwezig maar Docker niet beschikbaar lokaal.
- Nog geen implementatie of praktische integratietests voor databronnen, ledger, backtests of agents.
- Beslissingslog-sjabloon aangemaakt maar nog geen daadwerkelijke beslissingen gelogd buiten DECISIONS.md.
