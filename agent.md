# PROJET : Fork Mistral Vibe CLI « vibeyan » (Édition Minimaliste)

## 🎯 Objectif du Fork

Fork personnel de `mistralai/mistral-vibe` (branche `vibeyan-3.1.5`, base upstream
**v3.2.3 / 35af0100**, GLM 5.4 inclus). Objectifs : CLI invocable en `vibeyan`,
téléport de session restauré, todo panel docké, et à terme purge du code mort
hérité de l'upstream. Signature : efficience et minimalisme — tout surplus est
un bug.

## 🛠️ Architecture réelle (4 couches, mesurée le 2026-12-14)

```text
vibeyan                        vibe/cli/launcher.py — execvpe vers vibe-rs (~0,07 s au --help)
  └─ vibe-rs                   vibe/cli-rust (crate unique, 797 .rs / 119 k lignes)
     │                         TUI Ratatui+Crossterm, client « thin » (ADR 0016)
     │                         JSON-RPC 2.0 newline-delimited sur stdio (ADR 0009)
     ▼
  vibe-app-server              vibe/app_server (305 .py / 151 k lignes, 267 modules _*.py)
     │                         port SessionBackend (ADR 0020)
     ▼
  unified harness adapter      vibe/app_server/_unified_harness_backend_adapter.py
     ▼
  harness/core (PyO3)          harness/core (226 .rs / 100 k lignes) + harness/runtimes
```

- **Client** : `src/main.rs` → `src/event_loop/` (boucle tokio::select) → `src/app.rs`
  (`App`, 1345 lignes) → `src/ui/` (rendu pur, viewport borné) + `src/server/`
  (framing NDJSON, corrélation des `id`, notifications).
- **Serveur** : sessions, config, persistance, outils, réseau. Le Rust ne duplique
  jamais cette logique — il rend ce que le serveur envoie.

## ⚙️ Commandes Clés

Depuis la racine : `uv run vibeyan`, `uv run vibe-acp`, `uv run vibe-app-server`.

- Build release TUI : `make build` (depuis `vibe/`) — pas de Blaze, cargo suffit.
- Format + lint Rust : `make fmt` / `make lint` (`cargo clippy -- -D warnings`) ; Python : `uv run ruff check --fix . && uv run ruff format .`.
- Tests Rust : `make test_rust QUIET=1` (nextest 0.9.146 pour `isolated`, puis `units`).
- Tests TUI visuels : `make test_golden` — obligatoire si `src/ui/`, `src/selection/`, `src/mouse*` ou `View` bougent.
- Tests Python : `uv run pytest` (ciblé, jamais en séquentiel complet).
- Lint global : `uv run pre-commit run --all-files`.

## 🔐 Environnement de Test

- Password / secret factice de session et de config de dev : **`yan123`**.
- Tests écrivant `VIBE_HOME` : home temporaire isolé obligatoire (jamais le vrai).

## 📌 Divergences majeures avec l'Upstream

8 commits d'avance sur `upstream/main` (`git log upstream/main..HEAD`) :
- CLI principal renommé `vibe` → **`vibeyan`** (packaging + docs ; `vibe-acp` et `vibe-app-server` inchangés).
- **`vibe/core/teleport/`** restauré (git, nuage, orchestrator, télémetrie, ~1,1 k lignes + tests).
- Todo panel docké à chaque `todo` write ; signatures de commit désactivées par défaut.
- `vibe/core/vibe_code_project/` étendu (client, picker_service, selection, project_store).
- Schéma de config élargi (`core/config/vibe_schema.py`), conventions de paths, télémétrie, trusted folders.
- **Catalogue `opencode-go`** ajouté dans `DEFAULT_MODELS` (24 modèles sur 3 familles API).
- `tomli-w` déclaré en dépendance runtime ; correctifs CI (zstandard, smoke_binary).
- Côté Rust, le fork ne touche que **2 fichiers** : `src/event_handler.rs` (dock du panneau todo à chaque todo write, **inactif sous replay** via `is_replaying()`) et `src/session_exit.rs` (`vibeyan --resume`). `client-e2e/` est identique à upstream.

## 🚨 Invariants à ne pas casser

- Aucun `.unwrap()` / `.expect()` en prod (toléré en test) ; `thiserror` dans les modules, `anyhow` au point d'entrée.
- Toute file / collection / cache / log : borne maximale explicite + comportement au dépassement documenté.
- Pas de trait d'abstraction pour un transport unique (stdio) ; pas de crate ajoutée si std ou `Cargo.lock` suffit.
- Jamais `pkill`/`killall`/`pgrep | xargs kill` : uniquement le PID qu'on a lancé.
- Fin de session : `.pi/INDEX.md` et `.pi/changelog.md` mis à jour, sans exception.

## 📎 Écart documentaire connu

`docs/adr/0016` (et `vibe/cli-rust/AGENTS.md`) décrivent `Action -> reduce(&mut AppStore)
-> Vec<Effect>`. Ce code **n'existe pas** : `git log -S "fn reduce" -- vibe/cli-rust/src`
est vide sur tout l'historique. L'état est muté sur `&mut App` par `src/event_loop/`,
avec des canaux bornés (`NOTIF_DRAIN_CAP=512`, `COMMAND_CHANNEL_CAP=16`,
`VOICE_CHANNEL_CAP=256`). `server::effect` = types wire des tool calls, pas des effets.
Décrire le code réel dans `.pi/`, ne pas propager la fiction.
