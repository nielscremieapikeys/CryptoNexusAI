# Dockerfile voor CryptoNexusAI (fase 0 skeleton)
# Alleen voor lokale ontwikkeling en testomgeving.
# Geen wallet-software, geen echte exchange-koppelingen, geen mining.

FROM python:3.12-slim

WORKDIR /app

# Geen wallet- of signeerbibliotheken installeren.
# Alleen leesbare publieke data en lokale simulaties.

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN python -m pip install --no-cache-dir --upgrade pip uv

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

COPY backend ./backend
COPY config ./config
COPY tests ./tests

# Kill-switch vlag (standaard uit)
RUN touch config/kill.switch.off

# Geen echte orders - enkel papertrading met fictief geld.
ENV CRYPTONEXUSAI_MODE=paper
ENV CRYPTONEXUSAI_REAL_TRADING=disabled

CMD ["uv", "run", "pytest"]
