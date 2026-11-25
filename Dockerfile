# Dockerfile voor CryptoNexusAI (fase 0 skeleton)
# Alleen voor lokale ontwikkeling en testomgeving.
# Geen wallet-software, geen echte exchange-koppelingen, geen mining.
# Bedoeld om offline / met netwerkbeperkingen te draaien (papertrading only).

FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
# Expliciete paper-only vlaggen
ENV CRYPTONEXUSAI_MODE=paper
ENV CRYPTONEXUSAI_REAL_TRADING=disabled

RUN python -m pip install --no-cache-dir --upgrade pip uv

COPY pyproject.toml uv.lock ./
# Installeer inclusief de dev-groep zodat pytest beschikbaar is voor de standaard CMD.
RUN uv sync --frozen --group dev

COPY backend ./backend
COPY config ./config
COPY tests ./tests

# Standaard: run de offline testen. Geen netwerk nodig voor deze fase-0 tests.
CMD ["uv", "run", "pytest", "-m", "offline", "--tb=short"]
