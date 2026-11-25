# Dockerfile voor CryptoNexusAI (fase 0 skeleton)
# Alleen voor lokale ontwikkeling en testomgeving.
# Geen wallet-software, geen echte exchange-koppelingen, geen mining.
# Papertrading only met fictief geld.

FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
# Expliciete paper-only vlaggen
ENV CRYPTONEXUSAI_MODE=paper
ENV CRYPTONEXUSAI_REAL_TRADING=disabled

# Installeer pakketbeheerder
RUN python -m pip install --no-cache-dir --upgrade pip uv

# Kopieer dependency-bestanden eerst voor cachable dependency-installatie
COPY pyproject.toml uv.lock README.md ./

# Installeer dependencies (inclusief dev-groep voor pytest) --frozen gebruikt uv.lock
RUN uv sync --frozen --group dev

# Kopieer broncode en tests
COPY backend ./backend
COPY config ./config
COPY tests ./tests

# Standaard: run de offline testen. Geen netwerk nodig voor deze fase-0 tests.
CMD ["uv", "run", "pytest", "-m", "offline", "--tb=short"]
