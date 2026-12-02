# FASTLIFE AI — EMMA EDITION

Personal AI copilot for trading research, market analysis, web research, business projects, and everyday organization.

## Safety principles

- Capital protection comes first.
- No fabricated market data or unsupported live signals.
- No real trade execution by default.
- No paid service or subscription without explicit approval.
- Keep this project independent from other FASTLIFE repositories.


## Ce qui existe
- `POST /risk` : taille de position, R:R, limite de perte journalière
- `POST /analyze` : BOS/CHoCH, sweeps, liquidité, FVG ouverts, sur TES bougies clôturées
- `GET|PUT|DELETE /memory` : mémoire consultable et supprimable
- `POST /documents/{nom}` : extraction de texte PDF/DOCX/XLSX/CSV/TXT
- `POST /nuance/token` : jeton de session Nuance Live
- `GET /audit` : 100 dernières requêtes (sans contenu)
- Limites : 60 requêtes/min avec jeton, 10 échecs d'authentification/min

Aucune exécution d'ordre.

## Interface
Ouvre l'adresse du serveur dans Safari, saisis ton jeton, puis Partager > « Sur l'écran d'accueil ».
Pas de mode hors ligne, pas encore de chat.

## Lancer
    pip install -r requirements-dev.txt
    EMMA_API_TOKEN=<24+ caractères> uvicorn --factory emma.api:create_app
    python -m pytest -q

Authentification : en-tête `Authorization: Bearer <EMMA_API_TOKEN>`.
