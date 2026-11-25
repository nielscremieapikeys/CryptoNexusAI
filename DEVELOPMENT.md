# CryptoNexusAI — Fase 0 (Fundament)

## Status
Fase 0 review: branch `grok/phase-0-review` bevat de fixes op de Kilo-implementatie.
Niet mergen naar main zonder expliciete goedkeuring.

## Vereisten
- Python 3.12+ (CI test 3.12 en 3.13)
- uv (aanbevolen)
- Git

## Scope
- Enkel onderzoek, backtesting en papertrading met **fictief geld**.
- Geen echte orders, walletkoppelingen, mining, transactiesignering of betaalfuncties.
- Geen betaalde diensten zonder expliciete toestemming.

## Lokaal ontwikkelen
```bash
uv sync --group dev
uv run pytest -m offline
```

## Branches
- `main`: stabiele basis
- `kilo/phase-0`: oorspronkelijke fase-0-implementatie
- `grok/phase-0-review`: review + fixes (huidige werkbranch)

## Belangrijke documenten
- docs/MASTERPLAN.md
- docs/AI_INSTRUCTIONS.md
- docs/DATA_LICENSES.md
- docs/PROGRESS.md
- docs/KNOWN_ISSUES.md
