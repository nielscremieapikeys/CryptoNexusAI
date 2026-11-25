# Changelog

## 2026-11-25 — fase 0 (kilo/phase-0 branch)
- Projectmappen aangemaakt: backend, frontend, agents, simulation, data, tests, config, logs (elk met .gitkeep).
- 9 docs-bestanden aangemaakt als lege plaatshouders: MASTERPLAN.md, CLAUDE_AUDIT.md, PROGRESS.md, TASKS.md, DECISIONS.md, CHANGELOG.md, TEST_RESULTS.md, KNOWN_ISSUES.md, AI_INSTRUCTIONS.md.
- .gitignore uitgebreid met CryptoNexusAI-specifieke uitsluitingen: .env/*.env, secrets/, credentials/, api_keys/, *.key, *.pem, config/secrets.*, *.db/*.sqlite*/*.sqlite3, data/*.db, *.tmp/*.temp/*.bak/*.swp, ~*, *.log, logs/, .DS_Store, Thumbs.db, .obsidian/personal-bestanden.
- pyproject.toml toegevoegd (projectmetadata, pytest/ruff/mypy config, dev-dependencies).
- config/example.yaml toegevoegd (voorbeeldconfiguratie, geen geheimen).
- backend/__init__.py toegevoegd.
- tests/test_environment.py toegevoegd (4 tests: pytest-omgeving, Python-versie, fictief-geld-berekening, geen echte orderfuncties).
- DEVELOPMENT.md toegevoegd (ontwikkelaarshandleiding, scope, vereisten).
- Git-branch kilo/phase-0 aangemaakt vanuit main.
- 4/4 tests geslaagd.

## 2026-11-25 — voorbereiding (nog geen release)
- Onafhankelijk project opgezet volgens gebruikersmeldingen.
- Audit en gedeelde projectdocumentatie voorbereid.
- Geen werkende applicatie of gevalideerde koppelingen opgeleverd.
