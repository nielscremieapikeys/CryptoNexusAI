# Bekende problemen en open vragen

- API-beschikbaarheid, actuele prijzen, voorwaarden en licenties uit de Claude-audit zijn niet onafhankelijk gecontroleerd.
- Cloudmodelkeuze niet bevestigd (standaard lokaal, geen gevoelige gegevens versturen).
- Kilo meldt dat `logs/` genegeerd wordt; `.gitkeep`-bestanden wel in Git via force-add indien gewenst.
- Controleer of Obsidian-pluginconfiguraties en lokale datasets geen geheimen of persoonsgegevens naar Git sturen.
- GitHub-toegang voor de andere AI-programma's is niet geverifieerd.
- **Hardware-aandachtspunt:** C-schijf heeft 88 GB vrije ruimte; masterplan adviseert ≥ 200 GB voor Parquet-data. Fase 0 heeft geen grote datasets, maar fase 1+ kan problemen krijgen.
- **Python-versie:** geïnstalleerd is Python 3.14.6; masterplan specificeert 3.12 (Freqtrade vereist ≥ 3.11). Mogelijke compatibiliteitsproblemen met Freqtrade in latere fases moeten worden getest.
- **Ontbrekende software:** Docker, WSL2, Ollama niet geïnstalleerd. Niet verplicht voor fase 0, maar wel genoemd in masterplan (Docker Desktop/WSL2, Ollama voor lokale LLM).
- Nog geen implementatie of praktische integratietests voor databronnen, ledger, backtests of agents.
