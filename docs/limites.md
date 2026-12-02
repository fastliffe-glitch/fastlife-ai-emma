# Non réalisé
Moteur de français, recherche web, macro/calendrier, données de marché en direct, order blocks,
premium/discount, scénarios, journal et statistiques, drawdown, assistant de vie, résumé de documents,
PostgreSQL, évaluation OpenClaw/FastMCP/Firecrawl/Docling.
Limite de débit en mémoire, globale (pas par appareil) : remise à zéro au redémarrage. Un attaquant peut épuiser le quota d'échecs, sans bloquer le jeton valide.
Le journal d'audit est en SQLite : perdu sans disque persistant. Les refus 429 n'y sont pas inscrits.
Versions figées sans empreintes (hashes) ; image de base Docker non figée par digest. La mémoire SQLite est perdue au redéploiement Render sans disque persistant.
Le filtre de secrets est heuristique.
Interface : testée dans WebKit émulant un iPhone, pas sur un appareil réel. « Rester connecté » stocke
le jeton dans le navigateur (localStorage). Pas de mode hors ligne, pas d'icône d'application, pas de chat.
