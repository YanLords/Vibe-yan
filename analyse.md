# Mistral

# Analyse comparative — vibeyan vs mini-swe-agent

**Date :** 2026-12-09 · **Auteur :** Mistral (analyse demandée par Yannick)
**Objets :** ce dépôt (`/Users/yannicks/Documents/DEv/Vibe-yan`, fork « vibeyan » de mistral-vibe v3.1.5) vs [`SWE-agent/mini-swe-agent`](https://github.com/SWE-agent/mini-swe-agent) v2.4.6 (clone frais dans `/tmp/mini-swe/mini-swe-agent`)
**Méthode :** lecture complète des deux codebases (deux rapports de recherche délégués + vérifications directes), mesures locales (`wc -l`, `time vibeyan --help`/`--version`), aucune modification de code.

---

## 1. Résumé exécutif

mini-swe-agent tient **> 74 % sur SWE-bench Verified** (README.md:28 ; actu : Gemini 3 Pro à 74 %, docs/index.md:216) avec **~5 300 lignes de Python**, **un seul outil (bash)** et une boucle agent qui tient en une ligne : `step() = execute_actions(query())` (`agents/default.py:126`). Sa performance ne vient pas de features, mais de **quatre choix radicaux** : historique 100 % linéaire (= trajectoire), un processus jetable par action (`subprocess.run`, jamais de session shell persistante), un prompt déclaratif en YAML avec troncature d'observation intégrée, et des limites strictes (steps / coût / wall-clock) suivies à chaque appel LLM.

vibeyan est un produit d'une tout autre échelle : **~610 000 lignes** au total (176 k Python `vibe/` + 162 k Python runtime harness + 109 k Rust TUI + 87 k Rust moteur harness), ~100 dépendances Python, **14 outils builtins** + MCP + connecteurs, et une architecture en 4 couches (TUI Rust → JSON-RPC stdio → app-server Python 202 modules → moteur « Unified Harness » natif Rust via PyO3). C'est un agent **interactif généraliste** avec sessions persistantes, permissions, rewind, compaction — pas un harnais de benchmark.

**Verdict :** les primitives nécessaires pour être « tout aussi performant » que mini en batch existent **déjà** dans vibeyan (mode headless `vibeyan -p`, limites `--max-turns/--max-price/--max-tokens/--time-limit`, export `cost_usd`/`steps`, sandbox `--agent-socket`, pool `run-server`). Ce qui manque : **(a) un runner d'évaluation SWE-bench publié** (l'équivalent de `mini-extra swebench`) et **(b) un profil « minimal / bash-only »** avec prompt, sentinelle de soumission et troncature d'observation calibrés comme ceux de mini. La différence structurelle (4 couches, 14 outils) a un coût réel en latence et en tokens de tools, mais achète des fonctions que mini n'a pas. L'objectif réaliste n'est pas de copier mini, mais d'offrir un **mode batch « mini-like »** à côté du mode interactif.

---

## 2. Fiches d'identité

| Critère | mini-swe-agent v2.4.6 | vibeyan (vibe v3.1.5 + fork) |
|---|---|---|
| Taille code source | **5 349 l.** Python, 55 fichiers (`src/`) | **~610 k l.** au total : 176 k Py `vibe/`, 162 k Py runtime harness, 109 k Rust `cli-rust/`, 87 k Rust `harness/core/` |
| Tests | 9 636 l., 41 fichiers, trajectoires `.traj.json` rejouées sans API | 591 fichiers `tests/` (~270 k l.), 524 `test_*.py`, e2e PTY + goldens `client-e2e/` |
| Dépendances runtime | ~15 (pyyaml, jinja2, pydantic, litellm, typer, rich, textual…) `pyproject.toml:33-48` | ~100 épinglées (`pyproject.toml:29-133`) : harness natif, mcp, pydantic, OTel, sentry, httpx… + ~35 crates Rust |
| Processus | **1 process Python** | binaire Rust (TUI) + process app-server Python + extension native `.so` (harness) |
| Démarrage mesuré | ~1–2 s (un process Python, claim « starts much faster than Claude Code », README.md:28) | `vibeyan --help` : **0,072 s** ; `uv run vibeyan --version` : **0,49 s** ; cold start complet mesuré en interne (`StartupRecorder` `main.rs:36-467`, `init_duration_ms` télémétrie, budgets d'import `scripts/check_startup_import_cost.py`) |
| Outils exposés au modèle | **1** : `bash(command)` via tool-calling (`models/utils/actions_toolcall.py:9-28`) ; v1 = parsing regex d'un bloc de code, zéro tool-calling | **14 builtins** (`vibe/core/tools/builtins/`: bash, experimental_bash, git_bash, windows_shell, read_file, write_file, edit, grep, web_search, web_fetch, ask_user_question, todo, skill, task) + MCP + connecteurs + outils distants |
| Historique | **linéaire** : `messages` = trajectoire = input du prochain appel | journal JSONL par session + projections paginées + compaction (appel LLM de résumé) + rewind/checkpoints (`harness/core/src/core/features/compaction/`, `core/checkpoint/` 13 k l.) |
| Exécution shell | `subprocess.Popen(shell=True)` **jetable par action**, `killpg` au timeout (`environments/local.py:72-92`) ; docker = `docker exec` par action (`docker.py:101-137`) | session shell/PTY managée côté runtime, analyse statique de chaque commande (`_shell_command_policy.py` 1 069 l.), sandbox via `--agent-socket` |
| Limites de run | `step_limit`, `cost_limit` (défaut **3 $**, `default.py:25`), `wall_time_limit_seconds`, `max_consecutive_format_errors=3`, limites globales thread-safe | `--max-turns`, `--max-price`, `--max-tokens`, `--time-limit` (docs/programmatic-mode.md) ; outcome `price_limit`/`token_limit` |
| Suivi du coût | `litellm.cost_calculator` à **chaque** réponse, même en cas d'échec de parsing (`litellm_model.py:108-125`, `default.py:100-101`) ; `instance_cost` dans chaque `.traj.json` | prix catalogue → `vibe/utils/pricing.py:session_token_cost()` → `session_cost()` (`app_server/models.py:492`) → `cost_usd` dans `export.json` (`run_export.py`) |
| Soumission / fin de tâche | sentinelle shell : 1ʳᵉ ligne `COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT` + rc 0 → `Submitted` (`local.py:45-56`) | stop par limites/outcome ; pas de sentinelle de soumission reconnue côté harness |
| Trajectoire exportée | `.traj.json` **réécrit à chaque étape** (`finally: save`, `default.py:118-121`), format versionné `mini-swe-agent-1.1`, rejouable en test | `export.json` + journal copié via `--output-dir` (fin de run) ; goldens e2e rejouables côté client |
| Benchmark intégré | **`mini-extra swebench`** : batch docker par instance, ThreadPoolExecutor, `--workers`, `preds.json` compatible `sb-cli` (`run/benchmarks/swebench.py`, 275 l.) + ProgramBench | **aucun runner SWE-bench** ; micro-benchmarks internes seulement (`harness/core/src/benchmark.rs` = create/inspect/checkpoint) ; batch via `vibeyan -p` ou `vibeyan run-server` (`cli-rust/src/run_server.rs`, pool d'app-servers) |
| Config | YAML + Jinja2 `StrictUndefined`, fusion récursive `-c a.b=v`, templates system/instance/observation/format_error | `config.toml` en couches (user/projet/admin), schéma pydantic `vibe_schema.py`, agents/profils TOML, `--system-prompt-file` |
| Métriques publiées | **> 74 % SWE-bench Verified** ; « beats Claude Code and Codex on DeepSWE » ; « powers Ramp SWE-Bench » (README.md:7-8,28 ; docs/index.md:35,212-218) | **aucun score SWE-bench publié** dans le dépôt ; télémétrie interne (datalake/Sentry/OTel) |

---

## 3. Architectures comparées

### mini-swe-agent — un pipeline linéaire à 3 rôles interchangeables

```
run/mini.py (CLI typer, 109 l.)
   │  config = recursive_merge(YAML, -c a.b=v, CLI overrides)
   ▼
DefaultAgent (agents/default.py, 190 l.) ──messages linéaires──▶ Model (LitellmModel, 164 l.)
   │  step() = execute_actions(query())                                      │ 1 outil bash, retry×10, coût/call
   ▼                                                                           ▼
Environment.execute(action) ◀──────────────────────────────────────────── observation (tronquée head/tail 10 k chars)
   local: subprocess jetable · docker/singularity/bwrap/modal: exec par action
```

Contrats par *protocols* (duck typing) : `Model` / `Environment` / `Agent` sont interchangeables sans héritage (`get_model/get_environment/get_agent` par importlib). Le contrôle d'erreur passe par **exceptions qui portent leurs messages** (`InterruptAgentFlow` → `Submitted`, `LimitsExceeded`, `TimeExceeded`, `FormatError`, `exceptions.py`), ce qui rend `run()` une simple boucle `while True` extensible par sous-classement (`InteractiveAgent`).

### vibeyan — 4 couches, moteur déterministe externe

```
vibeyan (launcher.py:43 → execvpe vibe-rs, 0,07 s au --help)
 └─ vibe-rs : TUI Ratatui, client « thin » (ADR 0016), reducer pur Action→State→Vec<Effect>
     │ spawn + JSON-RPC 2.0 NL/stdio (ADR 0009)
     ▼
 vibe-app-server (Python 3.12, server.py + 202 modules _*.py, ADR 0018/0019)
     │ port SessionBackend (_session_backend_port.py:452)
     ▼
 _unified_harness_backend_adapter.py (20 843 l.)
     ▼
 mistralai_vibe_local_harness : runtime Python (~162 k l.) + _native.abi3.so
     ▼
 harness/core (Rust, 87 k l.) : HarnessEngine.apply() (engine.rs:111) → turn.rs:110 dispatch()
     machine à états déterministe : llm_call / tool_call / approval / hook / filesystem (action.rs:97)
     + journal JSONL, checkpoints/rewind, compaction, permissions Core (policy.rs:254)
```

La boucle agent elle-même a quitté `vibe/core` (`agent_loop/`, `compaction/`, `llm/backend/` ne contiennent plus que des `__pycache__`) : elle vit dans le **Unified Harness** (moteur Rust déterministe + runtime Python), conformément à l'ADR 0002 (« `vibe.core` n'est pas un second owner d'exécution »).

---

## 4. La boucle agent, côte à côte

| Étape | mini-swe-agent | vibeyan |
|---|---|---|
| Entrée tâche | `agent.run(task)` → rend `system_template` + `instance_template` (Jinja2) | `turn/start` JSON-RPC → dispatch (`server.py:1954`) → `SessionBackend.start_turn` → `engine.apply()` |
| Appel LLM | `model.query(messages)` : retry tenacity ×10 (backoff 4→60 s), coût calculé, toolcall `bash` parsé strictement (`FormatError` si 0 action) | `_completion.py` (HTTP, streaming, budget, retries) planifié par `plan_agent_completion` (`turn/completion/mod.rs:35`) ; événements `TurnEvent::Completion` réinjectés dans Core |
| Exécution action | `env.execute({"command"})` → **processus neuf** (`subprocess.Popen`, `killpg` au timeout) | outil builtin côté runtime (shell PTY managé) ou callback MCP/client ; **analyse statique de la commande** + policy de permission Core à chaque action |
| Observation | template Jinja2, **troncature déclarative** : > 10 000 chars → head 5 000 + tail 5 000 + `elided_chars` (`config/mini.yaml:113-124`) | sortie streamée aux clients via file bornée (max 64, `_streaming.py:14`) ; troncature/cap côté harness (`_effect_output_cap.py`, `_error_message_cap.py`) |
| Fin de boucle | `messages[-1].role == "exit"` (soumission par sentinelle shell, limites, ou erreur) | outcome du run (`price_limit`, `token_limit`, stop, erreur) ; journal + export |
| Persistance | `.traj.json` réécrit **à chaque étape** (`finally: save`) | journal JSONL à chaque message + index de sessions + checkpoints |

**Lecture :** mini optimise la boucle elle-même (une ligne, zéro état caché) ; vibeyan optimise le *système autour* de la boucle (résilience, streaming, multi-clients, reprise). Ce sont deux définitions de « performant ».

---

## 5. Pourquoi mini-swe-agent est performant (les leçons mesurables)

1. **Un seul outil bash, zéro scaffold custom** — toute la puissance est déléguée au LM + au shell ; compatible avec n'importe quel modèle via litellm ; testable (leaderboard « SWE-bench bash only »).
2. **Historique linéaire = trajectoire = ground truth** — debug, fine-tuning et rejeu gratuits ; sérialisé en JSON à chaque étape.
3. **Processus jetable par action** — pas de session shell persistante : détection de fin fiable, `killpg` propre au timeout, sandboxing = remplacer `subprocess.run` par `docker exec`, parallélisme trivial. La contrainte (`cd`/`export` non persistants) est documentée **dans le prompt**, pas dans le code.
4. **Limites en triple gatling + coût à chaque appel** — `step_limit` / `cost_limit` (3 $ défaut) / `wall_time_limit_seconds`, erreurs de format consécutives (sortie propre après 3), limites globales thread-safe ; le coût est conservé **même si le parsing échoue**.
5. **Prompts = templates YAML Jinja2 `StrictUndefined`** (fail-fast), troncature d'observation déclarative dans le template, message d'erreur de format pédagogique qui distingue troncature (`finish_reason=length`) et vrai mauvais format.
6. **Sentinelle de soumission côté shell** (`echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT`) découplée du parsing — fin de tâche fiable en batch.
7. **Tests rejouables sans API** : modèles déterministes + fixtures `.traj.json` rejouées bout-en-bout.
8. **Taille comme feature** : ~100 lignes d'agent rendent le système auditable et idéal comme baseline de recherche (évite l'overfit du scaffold en FT/RL).

---

## 6. vibeyan : forces et frictions mesurées pour un usage « autonome performant »

**Forces (déjà là, souvent meilleures que mini sur le papier) :**
- Mode batch natif : `vibeyan -p "…" --auto-approve --output json --output-dir out/ --max-turns N --max-price P --time-limit T` avec `export.json` = {usage, **cost_usd**, steps, outcome, warnings} et codes de sortie sémantiques (docs/programmatic-mode.md, 365 l.) — l'équivalent fonctionnel de `cost_limit`/`step_limit`/`wall_time_limit` + trajectoire exportée.
- `vibeyan run-server` : pool d'app-servers, protocole `run/start` → `run/ended {outcome, sessionId, exportPath}` (`cli-rust/src/run_server.rs`) — **la surface la plus proche d'un harness SWE-bench** (évite les cold starts répétés).
- Sandbox sans Docker : `--agent-socket PATH` (fichiers/shell dans le sandbox, modèle sur l'hôte).
- Coût suivi de bout en bout : catalogue de prix → `session_cost()` → `cost_usd` export → arrêt `price_limit`.
- Démarrage binaire 0,072 s ; budgets d'import surveillés en CI (`check_startup_import_cost.py`).
- Sécurité/permissions très au-dessus de mini : grants dérivés côté serveur, anti-glob, anti-symlink (`vibe/permissions.py`, `_approval_permissions.py:30`).
- Observabilité : datalake + Sentry + OTel, `StartupRecorder`, benchmarks internes.

**Frictions (coût réel vs un agent minimal en batch) :**
1. **4 couches entre le prompt et le LLM** (TUI → JSON-RPC → app-server 202 modules → adapter 20 843 l. → runtime → Core natif) : latence par étape + sérialisations JSON à chaque `apply`.
2. **14+ outils + MCP/connecteurs** dans le system prompt = plus de tokens de déclaration d'outils et plus de chemins d'erreur qu'un unique `bash`.
3. **Surcouche permissions** à chaque action (policy Core + analyse statique shell), même en `--auto-approve`.
4. **Sessions persistantes lourdes** (journal + index + checkpoints + projections) : ouvrir/resumer une session coûte plus cher qu'un process neuf par instance.
5. **Config riche au démarrage** (org config, catalogue modèles, experiments, MCP, skills, AGENTS.md multi-noms côté fork) → latence de premier tour.
6. **Aucun benchmark publié** : pas de score SWE-bench, pas de runner batch dédié, pas de sentinelle de soumission, pas de profil « bash-only ».

---

## 7. Pour que vibeyan soit « tout aussi performant » que mini — plan d'action

| # | Levier | Déjà présent ? | Action concrète |
|---|---|---|---|
| 1 | **Runner SWE-bench vibeyan** (équivalent `mini-extra swebench`) : boucle sur le dataset, une instance = une session fraîche, `--output-dir` par instance pour `export.json` + patch, `--workers` parallèles via `run-server` ou `--agent-socket`/docker, `preds.json` compatible `sb-cli submit` | ❌ non | nouveau script `scripts/benchmarks/swebench.py` qui pilote `vibeyan run-server` (pool) ou `vibeyan -p --auto-approve` par instance ; scoring via `git diff` + `sb-cli` |
| 2 | **Profil agent « mini-like »** : `--enabled-tools bash` + `--system-prompt-file` avec le workflow 6 étapes de mini + règle « une action par réponse » + troncature d'observation head/tail | 🟡 part. (`--enabled-tools`, `--system-prompt-file` existent) | livrer un profil `agents/swebench.toml` + un template de prompt dans le dépôt, testé en golden |
| 3 | **Sentinelle de soumission** reconnue côté harness (`echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT` → fin de run propre avec soumission), comme `Submitted` chez mini | ❌ non | feature Core (harness) : détecter la sentinelle dans la sortie shell → `TurnEvent` de soumission, exposé en batch |
| 4 | **Limites de run** comme gatling triple | ✅ `--max-turns/--max-price/--max-tokens/--time-limit` + outcome `price_limit`/`token_limit` | rien à ajouter ; brancher dans le runner (1) et documenter les valeurs par défaut type mini (ex. 250 turns / 3 $ / 30 min) |
| 5 | **Historique linéaire exportable/rejouable** (format trajectoire versionné, rejouable sans API) | 🟡 journal JSONL + goldens e2e existent | ajouter un export « trajectoire plate » (liste de messages) par run, rejouable par un modèle déterministe de test côté harness (mini a `DeterministicModel`) |
| 6 | **Troncature d'observation déclarative** head/tail + `elided_chars` configurable | 🟡 caps existent (`_effect_output_cap.py`) | exposer un réglage type `output_max_chars=10000, head=5000, tail=5000` dans la config agent, appliqué aux observations shell |
| 7 | **Cold start batch** : court-circuiter le TUI (`run-server` poolé), session fraîche par instance, télémétrie/Sentry off en batch, MCP/connecteurs non chargés si non utilisés | 🟡 `run-server` existe ; `StartupRecorder` + budgets d'import existent | objectif chiffré : < 2–3 s du spawn au premier appel LLM en mode batch ; mesurer via `init_duration_ms` |
| 8 | **Publier les scores** : SWE-bench Verified/Lite avec le profil (2), coût moyen et % résolu par modèle, comme le leaderboard « bash-only » | ❌ non | campagne de eval + entrée dans le rapport/leaderboard ; c'est la preuve « tout aussi performant » |

**Priorisation :** 1 → 2 → 3 rendent vibeyan *capable* d'être évalué comme mini ; 4 est déjà fait ; 5–7 optimisent le coût/latence ; 8 est la preuve publique.

---

## 8. Verdict

- Sur la **performance brute mesurée** (score SWE-bench, coût/tâche, latence), mini-swe-agent a aujourd'hui l'avantage de la preuve (>74 % Verified, ~3 $ max/tâche, démarrage ~1 s) et de la simplicité (5 k lignes, 1 outil, boucle linéaire).
- vibeyan n'est pas en retard structurellement : il possède déjà **toutes les primitives batch** (headless, limites, export coût, sandbox, pool de serveurs). Ce qui lui manque pour être « tout aussi performant » se résume à un **harnais d'évaluation publié**, un **profil minimal bash-only** et une **sentinelle de soumission** — trois ajouts ciblés, pas une refonte.
- Attention au piège : copier mini à l'identique (1 outil, pas de permissions, pas de persistance) détruirait la proposition de valeur de vibeyan (interactivité, sécurité, reprise). La bonne cible est un **mode batch « mini-like »** qui réutilise le moteur harness existant, pas un agent séparé.

---

## 9. Sources principales

**mini-swe-agent** (`/tmp/mini-swe/mini-swe-agent`, v2.4.6) : `README.md:7-8,21,27-28,44-54` ; `docs/index.md:27-35,212-218` ; `docs/usage/swebench.md` ; `src/minisweagent/agents/default.py` (190 l., cœur) ; `agents/interactive.py` ; `environments/local.py:45-56,72-92`, `docker.py:101-137` ; `models/litellm_model.py:51-125`, `models/utils/actions_toolcall.py:9-28`, `actions_text.py`, `utils/retry.py` ; `run/mini.py`, `run/hello_world.py`, `run/benchmarks/swebench.py` ; `config/default.yaml`, `config/mini.yaml:113-124`, `config/benchmarks/swebench.yaml` ; `exceptions.py` ; `pyproject.toml:33-48` ; `tests/` (41 fichiers, `test_data/*.traj.json`).

**vibeyan** (`/Users/yannicks/Documents/DEv/Vibe-yan`) : `pyproject.toml:2-3,29-133,151-177` ; `AGENTS.md` ; `docs/adr/0001,0002,0009,0016,0018,0019` ; `docs/programmatic-mode.md` (365 l.) ; `vibe/cli/launcher.py:8,43,74` ; `vibe/cli-rust/src/main.rs:36-467`, `run_server.rs`, `headless_run.rs` ; `vibe/app_server/server.py:430,838,1241,1954`, `_session_backend_port.py:452,496`, `_unified_harness_backend_adapter.py` (20 843 l.), `_streaming.py:14`, `_approval_permissions.py:30`, `run_export.py:32-149`, `models.py:453-492` ; `vibe/core/tools/builtins/` (14 outils), `vibe/core/tools/manager.py`, `vibe/permissions.py:36-100`, `vibe/core/loop.py` ; `vibe/utils/pricing.py:4` ; `vibe/core/telemetry/send.py:55,437,469,724,757` ; `harness/core/src/engine.rs:61-127`, `benchmark.rs`, `core/turn.rs:53-110`, `core/step_protocol/action.rs:97`, `core/features/compaction/`, `core/checkpoint/` ; `mistralai_vibe_local_harness/` (runtime ~162 k l., `_native.abi3.so`) ; `scripts/check_startup_import_cost.py`.

*Mesures locales : `wc -l` (mini src = 5 349 l. ; vibeyan total ≈ 610 k l.), `time ~/.local/bin/vibeyan --help` = 0,072 s, `time uv run --no-sync vibeyan --version` = 0,49 s.*

# Pi
