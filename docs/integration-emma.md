# Intégration Emma / Nuance Live (doc consultée le 02/12/2026)

- Preview : routes et événements peuvent changer.
- Anglais uniquement (voix et reconnaissance). Le français vocal est impossible côté Nuance.
- Les personas API documentés sont `sam`, `sonia`, `mira` : pas « Emma ». Emma est le produit grand public.
- Clé `nk_` côté serveur ; jeton `st_` à usage unique (60 s pour démarrer).
- Outils possibles via délégation `client` ou `responses` (16 outils max).

## État
Seul le mint du jeton est codé, avec délégation `none`, et testé avec un faux serveur.
Emma n'est PAS connectée. Reste : test réel avec clé, page web avec @nuancelabs/js-sdk, outils.

Sources : https://docs.nuancelabs.ai/ , /keys-and-tokens , /delegation , /limits-and-errors , /openapi.json
