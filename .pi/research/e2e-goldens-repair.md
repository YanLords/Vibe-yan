# Réparation des 7 scénarios client-e2e rouges après le merge v3.2.3

*Analyse du 2026-12-14. Aucun code applicatif modifié par ce document.*

## 1. Ce qui échoue exactement

| Scénario | Assertion qui casse | Ce que la capture montre |
| :--- | :--- | :--- |
| `context/context_click_over_rail_window` | `screen is missing 'auto-compact at'` | clic sur la jauge `ctx` n'ouvre pas la fenêtre de contexte |
| `context/rail_chip_over_context` | `screen is missing 'Todo 0/1'` | clic sur `≡ 0/1` n'ouvre pas la fenêtre todo ; aucun rail en colonne |
| `conversation/todo_panel_escape` | `screen is missing 'Esc/Ctrl+C to interrupt'` | panneau todo non ouvert au moment de l'attente |
| `conversation/todo_panel_question` | `screen is missing 'Todos · 1/3 done'` | idem, le titre du panneau n'existe pas |
| `rail/agents_list_expand` | `screen is missing 'Explore (Explore 15)'` | fenêtre Subagents ouverte mais **1 seul enfant** listé et non dépliée |
| `rail/question_click` | `screen is missing 'Todo 1/3'` | clic sur la puce todo sans effet |
| `rail/question_letters` | `screen is missing 'Which color scheme do you prefer?'` | la boîte de question n'apparaît pas ; des lettres du scénario sont peintes à travers le footer |

Symptôme commun : **les fenêtres/puces de la rail ne s'ouvrent pas**, et la rail n'est pas rendue en colonne à droite — les puces vivent dans la ligne de footer (`◐ 1 agent · ▪ 2 tasks · ▶ goal · ≡ 1/3 · ⌕ search`), alors que les scénarios cliquent à des coordonnées de colonne (`(107, 23)`, `(105, 30)`).

## 2. Ce qui est écarté (mesuré, pas supposé)

| Hypothèse | Expérience | Résultat |
| :--- | :--- | :--- |
| Le merge v3.2.3 a cassé le client | `git checkout b753a6dc -- vibe/cli-rust/src vibe/cli-rust/tests` puis rebuild + mêmes 7 scénarios | **les 7 échouent à l'identique** → le merge n'est pas la cause |
| Le dock todo du fork masque la rail | dock désactivé dans `record_todos` + rebuild | 8 rouges (dont 1 de plus) → le dock n'est pas la cause |
| La touche de fermeture du fork (`\x1b[92;9u`) désynchronise l'entrée | `_fixtures.py` du fork remplacé par celui d'upstream | `rail/agents_list_expand` et `rail/question_letters` échouent encore |
| crossterm vendored du fork est périmé | `git diff upstream/main -- vibe/cli-rust/Cargo.toml vibe/cli-rust/vendor` | vide : pin `=0.29.0` + patch identiques à upstream |
| Le protocole RPC a changé | comparaison `live.requests` vs `goldens/.../requests.json` sur `rail_chip_over_context` | identiques (`session/turn/enqueue`, `feedback/shouldShow`) |

**Conclusion dure :** `git diff upstream/main -- vibe/cli-rust` = 3 fichiers, 13 lignes, qui ne touchent que le texte du hint de reprise (`vibeyan --resume`). Le binaire est donc, fonctionnellement, upstream v3.2.3. Ces 7 échecs existaient **avant** le merge (le commit fork `0a6f111c` dit lui-même « goldens not regenerated yet »).

## 3. Hypothèses restantes, par ordre de probabilité

**H1 — La rail a changé de géométrie en v3.2.3 (la plus probable).**
Les 7 scénarios cliquent des puces de rail en colonne (`(107,23)`, `(105,30)`) et attendent des fenêtres. La capture montre les puces en footer, aucune colonne. Soit v3.2.3 rend la rail en colonne seulement au-delà d'une largeur seuil (120 est peut-être la limite), soit elle a été déplacée en footer et les scénarios (écrits pour 3.2.1) sont périmés — y compris les 4 scénarios non modifiés par le fork.

**H2 — L'état initial de la rail vient de l'app-server, pas du client.**
L'app-server du fork (opencode-go, télémétrie, `has_instruction_file`, téléport) diffère d'upstream. Si la liste des puces/la hiérarchie de session qui alimente la rail vient du serveur, un écart de contrat y produit une rail incomplète. Non testé : exige un worktree upstream pour l'app-server.

**H3 — Les notifications post-`SETUP` ne sont pas appliquées.**
`rail/agents_list_expand` affiche 1 enfant sur 15, `rail/question_letters` n'affiche pas la boîte de question : les `session/childSessionUpdated` et `ask_user_question` envoyés après le setup semblent ignorés. Le handler existe (`event_handler.rs:988`), donc suspecter le framing/replay plutôt que le handler.

## 4. Plan de réparation

Ordre imposé : H1 (5 min) → H3 (15 min) → H2 (1 h, seulement si nécessaire).

### Étape 0 — boucle de debug (à garder sous la main)

```bash
# dump des 40 lignes de l'écran final d'un scénario
uv run --no-project --with "pyte==0.8.2" --with "rich==15.0.0" python -c "
import sys; sys.path.insert(0,'client-e2e')
from e2e.app_server.capture import capture_scenario
from e2e.app_server.scenario import load_scenario
c = capture_scenario(load_scenario('rail/agents_list_expand'))
print('\n'.join(f'{i:02d}|{r}' for i,r in enumerate(c.final.rows) if r.strip()))"
```

### Étape 1 — trancher H1 (géométrie de la rail)

1. Ajouter temporairement un `resize` large dans le scénario (`Scenario.steps` accepte `resize`) ou lancer `vibe-replay` avec `COLUMNS=160` pour voir si la rail passe en colonne.
2. Chercher le seuil dans `src/ui/`: `git grep -n "MIN_.*WIDTH\|rail.*width\|chips" -- vibe/cli-rust/src/ui`.
3. Décision :
   - **seuil de largeur** → les scénarios doivent utiliser une géométrie suffisante (ou le harnais doit passer `COLUMNS` plus grand) ; corriger les coordonnées de clic en conséquence ;
   - **rail déplacée en footer par upstream** → réécrire les 4 scénarios du fork et adapter les 3 scénarios `rail/*` aux nouvelles coordonnées, puis régénérer leurs goldens.

### Étape 2 — trancher H3 (notifications ignorées)

```bash
VIBE_LOG=debug RUST_LOG=debug uv run --no-project --with "pyte==0.8.2" \
  --with "rich==15.0.0" python -c "
import sys; sys.path.insert(0,'client-e2e')
from e2e.app_server.capture import capture_scenario
from e2e.app_server.scenario import load_scenario
capture_scenario(load_scenario('rail/question_letters'))"
```
Chercher dans les logs de la session replay les lignes `session/childSessionUpdated` / `ask_user_question` (méthode inconnue, JSON invalide, canal plein). Si le handler ne voit rien, instrumenter `event_handler.rs:988` avec un `tracing::info!` temporaire et relancer.

### Étape 3 — H2 seulement si 1 et 2 sont écartées

Créer un worktree upstream (`git worktree add /tmp/up-v323 upstream/main`), y lancer les 7 scénarios avec le *même* binaire client mais l'app-server upstream. Une différence isole le fork Python.

### Étape 4 — fermeture

```bash
# régénérer uniquement les scénarios touchés, puis le manifeste
uv run --no-project --with "pyte==0.8.2" --with "rich==15.0.0" python client-e2e/store_golden.py <scenario>
uv run --no-project python client-e2e/store_golden.py --lock

make build_test && make test_golden QUIET=1     # 1482 scénarios
make test_rust QUIET=1                          # 818 + 3807
uv run pytest tests/app_server -q               # si l'app-server a bougé
```

Gate de sortie : `0 failed` sur `make test_golden`, et `.pi/INDEX.md` §5 privé de la ligne « 7 scénarios rouges ».

## 5. Décision produit à prendre

Le dock automatique du panneau todo (`event_handler.rs:528`, fork) reste voulu : upstream ne l'a pas (`git grep "todo_sidebar.open = true" upstream/main` ne renvoie qu'un test). Il faut donc **adapter les scénarios**, pas retirer le dock.
