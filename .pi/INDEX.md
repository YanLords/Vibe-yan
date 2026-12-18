# INDEX DES CONNAISSANCES & ARCHITECTURE : FORK MISTRAL VIBE

*Dernière mise à jour : 2026-12-18*

## 1. État du Fork

- **Phase actuelle :** Merge upstream **v3.2.4 + v3.2.5** intégré (`367b6926c`) + modèles `mistral-5-flash` / `mistral-5-nano` (`830e85b35`) : `client-e2e` 1579 verts (1 skipped), 4110 tests `units` + 7 `isolated` session_exit verts, tests Python ciblés verts.
- **Dernière action :** Merge v3.2.5 (11 conflits) ; découverte multi-fichiers d'instructions (`AGENTS.override.md`, `CLAUDE.md`…) ré-appliquée sur la nouvelle API harness 0.1.49 ; `SKILL.md` du fork réaligné sur upstream ; `vibeyan` réinstallé depuis `/Volumes/SSD/Dev/Vibe-yan` ; caches de build déplacés sur APFS (volume exFAT corrupteur).
- **Prochaine étape logique :** rejouer la suite `isolated` complète et `make lint` ; puis `.pi/research/vibe-rs-loop.md` et purge des dettes §5.
- **Base upstream :** v3.2.5 (`36bdc8d1b`) · 15 commits d'avance · sauvegarde pré-merge : `backup/pre-3.2.5-vibeyan`.

## 2. Cartographie des modules (Upstream vs Fork)

```text
Vibe-yan/
├── agent.md                      # [Fork] Contexte, divergences, invariants
├── AGENTS.md                     # [Origine] Conventions upstream — ne pas fusionner avec agent.md
├── .pi/                          # [Fork] Cerveau externe (ce dossier)
├── docs/adr/0001..0022           # [Origine] Décisions de référence ; 0016 = drift (voir §5)
├── vibe/cli/launcher.py          # [Modifié] Renommage d'invocation → vibeyan
├── vibe/cli-rust/                # [Origine, 2 fichiers forkés] Crate vibe-rs : TUI + client JSON-RPC
│   ├── src/main.rs               #   entrée : runtime tokio, clipboard, startup, run()
│   ├── src/event_loop.rs + dir/  #   boucle (steady/deadlines/keys/notifications/suspend/handoff)
│   ├── src/app.rs (1345 l.)      #   état UI `App`, mutations par méthodes
│   ├── src/ui/                   #   rendu pur Ratatui, borné au viewport, thème centralisé
│   ├── src/server/               #   transport : frames/lines/reader/pending/multiplex + proto_*
│   ├── src/event_handler.rs      #   [Modifié fork]
│   ├── src/session_exit.rs       #   [Modifié fork]
│   ├── tests/units.rs            #   1 binaire libtest, logique pure
│   ├── tests/isolated/main.rs    #   1 process/test, nextest uniquement
│   └── vendor/crossterm/         #   patché, voir vendor/crossterm/VIBE.md
├── vibe/app_server/              # [Origine] Serveur Python : sessions, RPC, capacités (ADR 0018/0019)
├── vibe/core/teleport/           # [Fork] Restauré : git, nuage, orchestrator, télémetrie
├── vibe/core/vibe_code_project/  # [Fork] Étendu : client, picker_service, selection, project_store
├── vibe/core/config/vibe_schema.py # [Modifié] Schéma de config élargi + catalogue opencode-go + Mistral 5 Flash/Nano
├── harness/core/                 # [Origine] Moteur déterministe Rust (PyO3) : compaction, checkpoint
├── harness/runtimes/             # [Origine] Runtime unifié
├── client-e2e/                   # [Origine] Scénarios déclaratifs + goldens SVG/RPC
└── tests/                        # [Origine] 740 fichiers, pytest --import-mode=importlib
```

Volumes mesurés : `vibe/` 697 .py / 243 686 l. · `vibe/app_server` 305 / 150 767 ·
`vibe/cli-rust/src` 797 .rs / 119 096 · `harness/core` 226 .rs / 99 805 · `tests` 740 / 409 198.

## 3. Dépendances & Crates du Fork

Déjà dans `vibe/cli-rust/Cargo.toml` — rien à ajouter pour l'instant.

| Crate | Version | Statut | Rôle & fiche de recherche |
| :--- | :--- | :--- | :--- |
| tokio | 1 | Conservée | Runtime async, canaux bornés, process serveur |
| ratatui / crossterm | 0.30 / `=0.29.0` (vendored) | Conservée | TUI immediate-mode ; crossterm patché localement |
| serde / serde_json | 1 | Conservée | Protocole JSON-RPC, configs TOML |
| reqwest / tokio-tungstenite | 0.13 / 0.24 | Conservée | HTTP (modèles, télémétrie) et WebSocket |
| anyhow / thiserror-absent | 1 / — | À trancher | `anyhow` partout aujourd'hui ; `thiserror` exigé par la règle fork pour les erreurs typées des nouveaux modules |
| syntect / two-face | 5 / 0.5 | Conservée | Coloration du code |
| nucleo-matcher / ignore | 0.3 / 0.4 | Conservée | Pickers, index de fichiers |
| — Blaze, Mocha, Rig, Hyper | — | **Rejetées** | Redondantes : cargo, std, reqwest/tokio, `Cargo.lock` couvrent déjà |

Dépendances Python notables : `mistralai-vibe-harness==0.1.40` (moteur externe, bumpé par v3.2.3), `tomli-w` et `zstandard` (ajouts fork).

## 4. Analyses & Recherches (`.pi/research/`)

| Fiche | Sujet | État |
| :--- | :--- | :--- |
| `vibe-rs-loop.md` | Boucle d'événements, deadlines, canaux bornés, mutation `&mut App` | À écrire |
| `vibe-rs-server-rpc.md` | Framing NDJSON, corrélation `pending`, multiplex, erreurs de requête | À écrire |
| `app-server-ports.md` | `SessionBackend` → adapter harness → harness/core | À écrire |
| `harness-core.md` | Compaction, checkpoint, features du moteur PyO3 | À écrire |
| `fork-teleport.md` | Différence du téléport fork vs upstream v3.1.1 | À écrire |
| `e2e-goldens-repair.md` | Cause racine et correctif des 7 scénarios rouges (réglé) | **Écrit** (2026-12-14) |

## 5. Code mort & Dettes techniques identifiées

1. **Fiction documentaire** : `docs/adr/0016` + `vibe/cli-rust/AGENTS.md` annoncent `Action -> reduce -> Vec<Effect>` ; aucun `fn reduce`, aucun `enum Action` global dans tout l'historique git. À traiter soit en corrigeant l'ADR, soit en introduisant réellement le reducer (décision non prise).
2. **Dock todo sous replay** (corrigé) : le panneau s'ouvre à chaque todo write, mais la touche `cmd+\` qu'ajoutaient les scénarios du fork coupait les batches d'événements du replay v3.2.3. Dock désormais inactif quand `is_replaying()` ; les scénarios sont ceux d'upstream, non retouchés.
3. **Violations de la règle 300 LOC** (upstream) : `app.rs` 1345, `event_handler.rs` 1136, `transcript.rs` 1004, `input.rs` 1004, `server/types.rs` 999, `bin/replay.rs` 687.
4. **`thiserror` absent** alors que la règle fork l'exige pour les erreurs typées : `anyhow` seul aujourd'hui. À appliquer aux nouveaux modules uniquement, pas de refactor massif.
5. **`ruff` local (0.17.7) vs pre-commit (0.15.13)** : la règle `context-manager-iterator` sort 10 erreurs sur du code upstream intact ; autorité = pre-commit, ne pas « corriger » sans rebuild du pin.
6. **`src/lib.rs`** expose ~160 modules racine sans regroupement : dette de navigation, pas de bug.
7. **Volume exFAT `/Volumes/SSD`** : caches de build corrompus (fichier source tronqué, `.rmeta` cargo invalides) et fichiers `._*` AppleDouble qui cassent les tests Rust qui scannent les sources. Les target dirs (`vibe/cli-rust/target`, `.native-build/harness-target`, `.native-build/vibe-rs-target`) sont des symlinks vers `~/Library/Caches/vibe-yan/`, le venv vers `~/.venvs/vibe-yan` (via `UV_PROJECT_ENVIRONMENT`). Ne pas recréer ces dossiers sur exFAT.
