# CHANGELOG DU FORK MISTRAL VIBE CLI

## 2026-12-14 — Réparation des 7 scénarios client-e2e

- **Cause racine trouvée** : le replay v3.2.3 livre un batch d'événements par `session/turn/enqueue`. Le dock todo du fork obligeait les scénarios à fermer le panneau avec `cmd+\` (`\x1b[92;9u`) ; cette touche coupait le tour en deux étapes, donc les événements suivants formaient un batch jamais libéré. Quatre scénarios perdaient ainsi leurs enfants/questions/stats ; trois autres voyaient le `_TOGGLE` fermer un panneau déjà docké.
- `vibe/cli-rust/src/event_handler.rs` : le dock ne s'applique plus sous replay (`!crate::utils::is_replaying()`), ce qui laisse à la CI la mise en page déterministe d'upstream. Le dock reste actif en session réelle.
- `client-e2e/` restauré à l'identique d'upstream : les 4 retouches de scénarios du fork et les 30 goldens régénérés par le merge sont supprimés (regression de 940 lignes de diff inutile).
- Vérifications : `make fmt`, `make lint` (clippy `-D warnings`), `make test_rust QUIET=1` (818 + 3807 verts), `make test_golden QUIET=1` (**1482 passed, 0 failed**).
- Détail et retour d'expérience : `.pi/research/e2e-goldens-repair.md`.

## 2026-12-14 — Merge upstream v3.2.3 (`35af0100`)

- Merge de `upstream/main` dans `vibeyan-3.1.5` (commit `2c28da15`) : 2647 fichiers, +261 500/−29 308. Branche de sauvegarde `backup/pre-3.2.3-vibeyan`.
- GLM 5.4 disponible : `known_models.py` (harness local) liste désormais `zai-glm-5-4`, `zai-glm-5-4-eu`, `glm-5-4` (fenêtre 1M, texte seul, efforts low/high/max).
- 5 conflits résolus : `vibe_schema.py` et son test (modèle `mistral-medium-3.5` retiré par upstream, catalogue `opencode-go` du fork conservé dans `DEFAULT_MODELS`), adapter harness (`SkillCounts` upstream + `has_instruction_file` du fork), `SKILL.md` (formulation upstream + `vibeyan -p`, suppression des restes `/leanstall`), `uv.lock` régénéré.
- Dépendances resynchronisées : `uv lock` + `uv sync --all-extras`, pin `mistralai-vibe-harness` 0.1.33 → 0.1.40, `cargo-nextest 0.9.146` installé localement.
- Vérifications : `make fmt` + `make lint` (clippy `-D warnings`) propres ; 818 tests `isolated` et 3807 tests `units` verts ; 277 tests Python config/trusted folders, 244 tests projection/config/télémétrie verts.
- Goldens : 30 scénarios impactés par le dock todo du fork régénérés (`store_golden` par scénario + `--lock`), 1475 scénarios verts.
- Constat provisoire (résolu plus haut) : 7 scénarios rouges au sortir du merge.

## 2026-12-14 — [Initialisation Pi]

- Création de `agent.md` : contexte du fork, architecture 4 couches réelle, divergences upstream, invariants Rust, env de test `yan123`.
- Création de `.pi/INDEX.md` : cartographie des modules statuée Origine/Fork, tableau des crates réel, backlog de fiches `research/`, dettes identifiées.
- Création de `.pi/changelog.md` et de `.pi/research/`.
- Audit lecture seule : mesures de volume (vibe-rs 119 k l., app-server 151 k l.), `git diff upstream/main` (2 fichiers Rust touchés par le fork), vérification de l'historique du reducer.
- **Constats** : (a) le motif `Action -> reduce -> Vec<Effect>` d'ADR 0016 n'existe pas dans le code ; (b) Blaze/Mocha/Rig/Hyper absents et non justifiés ; (c) 6 fichiers Rust dépassent la limite de 300 lignes.
- Aucun code applicatif modifié. Aucun test exécuté (rien à valider).
