# FASTLIFE AI — Plan d'exécution (02/12/2026)

Règle : un module est « fait » seulement avec tests verts sur GitHub Actions ET essai réel.

## Architecture
iPhone (Safari, PWA) -> API Python -> modules indépendants :
`conversation`, `marche` (connecteurs), `trading`, `risque`, `recherche`, `memoire`,
`documents`, `assistant`, `integrations` (Nuance, optionnel).
Chaque service externe passe par une interface remplaçable. Aucun module ne sait passer un ordre.

## Étapes (dans l'ordre)
| # | Module | Contenu | Preuve attendue | Dépendances |
|---|---|---|---|---|
| 0 | Publication | dépôt privé, CI, build Docker | CI verte, SHA | dépôt créé |
| 1 | Socle | passage à FastAPI, versions épinglées, authentification, limite de débit, audit | tests API | accès paquets (CI) |
| 2 | Interface iPhone | PWA : chat, risque, mémoire, documents | test navigateur mobile + essai sur ton iPhone | hébergement |
| 3 | Conversation FR | LLM interchangeable, historique, mémoire validée par toi, outils (le calcul reste en code) | jeu de phrases FR familières, faux LLM en CI + essai réel | clé LLM |
| 4 | Données de marché | connecteurs avec source, horodatage, refus si donnée périmée | tests + comparaison avec ton graphique VT Markets | clés |
| 5 | Analyse | H4/H1/M15/M5, displacement, order blocks, premium/discount, scénarios, invalidation | bougies annotées à la main | étape 4 |
| 6 | Macro | FRED (taux, inflation, emploi), calendrier Fed | valeurs comparées à la source | clé FRED |
| 7 | Journal et risque | journal, drawdown, statistiques | calculs vérifiés | base persistante |
| 8 | Recherche web | recherche + lecture, citations, 2 sources minimum | chaque affirmation liée à une URL | API de recherche |
| 9 | Assistant | tâches, rappels (export .ics d'abord), projets, apprentissage | tests | base persistante |
| 10 | Automatisations / Nuance | selon doc ; évaluation FastMCP, Docling, Firecrawl, OpenClaw (licence, sécurité) | test réel | clés |

## Dépendances
Actuelles : starlette, uvicorn, pydantic, requests, pypdf, python-docx, openpyxl, pytest.
Prévues (à valider) : fastapi, un pilote PostgreSQL, un client LLM via HTTP.

## Limites réelles
- Hébergement gratuit Render : mise en veille après 15 min (environ 1 min au réveil), 750 h/mois,
  PostgreSQL gratuit supprimé après 30 jours (+14 jours de grâce). Mémoire et journal durables :
  il faut une base externe gratuite (à étudier) ou un plan payant (ton accord requis).
- Pas de rappels ni de surveillance fiables sur un service qui s'endort.
- LLM : un « moteur français » signifie s'appuyer sur un modèle existant, pas en entraîner un.
  Offres gratuites limitées et changeantes. Mistral en mode gratuit peut entraîner sur tes données
  sauf désactivation dans Admin > Privacy (source tierce, à vérifier chez Mistral).
- Or : le plan gratuit Twelve Data (8 crédits/min, 800/jour) n'inclut pas les données de marché
  « commodities ». Couverture de XAUUSD NON confirmée ; à tester avec une clé.
- NAS100 : aucune source gratuite confirmée. Un ETF comme QQQ n'est pas le NAS100.
- BTC : API publiques d'exchanges probables ; conditions et accès depuis l'hébergeur à vérifier.
- Les prix d'une API diffèrent de ceux de VT Markets (spread, flux).
- ICT/SMC : les règles codées sont des définitions choisies. Aucune rentabilité démontrée.
- Nuance Live : preview, anglais uniquement.
- Safari iPhone : notifications web seulement si l'app est ajoutée à l'écran d'accueil.
  (connaissance générale, à tester)

## Sources
- https://render.com/articles/platforms-with-a-real-free-tier-for-developers-in-2026
- https://twelvedata.com/pricing
- https://www.aifreeapi.com/en/posts/mistral-api-free-tier
- https://docs.nuancelabs.ai/limits-and-errors
