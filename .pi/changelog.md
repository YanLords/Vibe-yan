# CHANGELOG DU FORK MISTRAL VIBE CLI

## 2026-12-14 — [Initialisation Pi]

- Création de `agent.md` : contexte du fork, architecture 4 couches réelle, divergences upstream (8 commits, base v3.2.1), invariants Rust, env de test `yan123`.
- Création de `.pi/INDEX.md` : cartographie des modules statuée Origine/Fork, tableau des crates réel, backlog de fiches `research/`, dettes identifiées.
- Création de `.pi/changelog.md` et de `.pi/research/`.
- Audit lecture seule : mesures de volume (vibe-rs 119 k l., app-server 151 k l.), `git diff upstream/main` (2 fichiers Rust touchés par le fork), vérification de l'historique du reducer.
- **Constats** : (a) le motif `Action -> reduce -> Vec<Effect>` d'ADR 0016 n'existe pas dans le code ; (b) Blaze/Mocha/Rig/Hyper absents et non justifiés ; (c) 6 fichiers Rust dépassent la limite de 300 lignes.
- Aucun code applicatif modifié. Aucun test exécuté (rien à valider).
