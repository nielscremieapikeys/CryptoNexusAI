# README voor ontwikkelaars

# CryptoNexusAI — Fase 0 (Fundament)

## Status
Fase 0 actief: inspectie, veilige configuratie, testomgeving, documentatie.

## Vereisten (uit MASTERPLAN.md)
- Python 3.12+ (geïnstalleerd: 3.14.6 — let op compatibiliteit met Freqtrade)
- Git, Node.js (geïnstalleerd)
- RAM ≥ 16 GB (geïnstalleerd: 16 GB)
- SSD ≥ 200 GB vrij (huidig: 88 GB — aandachtspunt)
- Docker, WSL2, Ollama: niet geïnstalleerd (niet verplicht voor fase 0)

## Scope (vastgelegd in DECISIONS.md)
- Enkel onderzoek, backtesting en papertrading met fictief geld.
- Geen echte orders, walletkoppelingen, mining, transactiesignering of betaalfuncties.
- Geen betaalde diensten zonder expliciete toestemming.

## Testen uitvoeren
```bash
python -m pytest
```

## Branches
- `main`: stabiele basis
- `kilo/phase-0`: fase-0-ontwikkeling (niet mergen zonder toestemming)
