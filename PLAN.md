# Plan — Renommer l'invocation CLI en `vibeyan`

## Context
- Le CLI principal est actuellement exposé par le script `vibe` dans `pyproject.toml`.
- La demande est de pouvoir lancer ce projet avec `vibeyan`.
- Le README contient de nombreux exemples et références à `vibe`; les commandes spécialisées `vibe-acp` et `vibe-app-server` sont distinctes.

## Approach
- Remplacer complètement le script CLI principal `vibe` par `vibeyan`; aucun alias `vibe` ne sera publié.
- Mettre à jour les instructions et l'installateur qui vérifient le binaire, sans toucher aux noms ACP/app-server ni aux identifiants internes (`vibe` comme package, répertoire de configuration, marque ou préfixe de branche).

## Files to modify
- `pyproject.toml` — renommer l'entrée `vibe` en `vibeyan`, en réutilisant le même launcher.
- `README.md` — remplacer uniquement les invocations de commande `vibe` par `vibeyan`; conserver les chemins `.vibe`, `VIBE_*` et autres références internes.
- `scripts/install.sh` — vérifier et afficher `vibeyan` au lieu de `vibe`; conserver `vibe-acp`.
- `docs/acp-setup.md` — mettre à jour l'invocation CLI utilisée pour la configuration, sans renommer `vibe-acp`.

Aucun test existant ne semble vérifier explicitement le nom du script; pas de nouveau test dédié pour ce simple changement de packaging.

## Reuse
- Réutiliser `vibe.cli.launcher:main` comme point d'entrée existant.
- Réutiliser le flux d'installation `uv tool install mistral-vibe` et les fonctions existantes de `scripts/install.sh`.

## Steps
- [x] Confirmer le remplacement complet et la portée limitée au CLI principal.
- [x] Renommer le script CLI principal vers `vibeyan`.
- [x] Adapter l'installateur et la documentation utilisateur en distinguant commandes et identifiants internes.
- [x] Vérifier l'installation/les scripts exposés et l'aide CLI.

## Follow-ups (hors périmètre, à décider)
- `docs/adr/0008` conserve `uv run vibe` (ADR = archive ; édition gatée par le skill `write-vibe-adr`).
- `vibe.spec` (binaire PyInstaller) reste nommé `vibe` : surface autonome, non cassée par le renommage.
- Le CLI Rust (`vibe/cli-rust/`) imprime encore `vibe --continue` / `Usage: vibe`.
- Pré-existant : `uv run pyright` (1.1.414, version verrouillée) signale 1 erreur de typage dans `vibe/acp/acp_logger.py` (fichier non modifié).

## Verification
- Contrôler que `[project.scripts]` contient `vibeyan` et ne contient plus `vibe =`.
- Exécuter `uv run vibeyan --help`.
- Vérifier que `vibe-acp` et `vibe-app-server` restent inchangés.
- Rechercher les invocations utilisateur obsolètes (`vibe --...`, `` `vibe` ``) hors chemins/configuration et identité interne.
