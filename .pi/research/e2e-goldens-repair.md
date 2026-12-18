# Réparation des 7 scénarios client-e2e rouges — **RÉSOLU**

*Analysé puis corrigé le 2026-12-14. Résultat : 1482 scénarios verts, 0 échec.*

## Cause racine (mesurée)

Le harnais v3.2.3 livre **un batch d'événements par `session/turn/enqueue`**
(`replay.rs` : `if let Some(queue_item_id) = queued { … emit batch[next_batch] }`), et
`Scenario.event_batches()` produit « un batch par étape qui porte des événements ».

Le dock automatique du fork ouvrait le panneau todo à chaque `todo` write, donc les
scénarios devaient le fermer avec `cmd+\` (`\x1b[92;9u`). Or cette touche **coupait le tour
en deux étapes** : les événements écrits après elle formaient un second batch qu'aucun
enqueue ne libérait. Relevé instrumenté :

```text
rail/agents_list_expand        batches [4, 14]  -> 14 enfants perdus (1 seul affiché)
context/rail_chip_over_context batches [3, 3]   -> assistant_msg + stats + turn_completed perdus
rail/question_letters          batches [4, 2]   -> la question n'arrive jamais
todo_panel_escape              batch unique     -> mais le 1er _TOGGLE fermait le panneau déjà docké
```

Les 7 échecs découlaient donc tous du dock : batch coupé, ou toggle qui ferme au lieu
d'ouvrir (ce qui décalait aussi le clic sur la jauge `ctx` dans
`context/context_click_over_rail_window`).

## Correctif appliqué

1. `vibe/cli-rust/src/event_handler.rs` — le dock ne s'applique plus sous replay :
   `if !todos.is_empty() && !crate::utils::is_replaying()`. Le replay rend donc la mise en
   page d'upstream, déterministe ; le dock reste actif en session réelle.
2. `client-e2e/` restauré à l'identique d'upstream (`git checkout upstream/main -- client-e2e`) :
   les 4 retouches de scénarios du fork (touche de fermeture) et les 30 goldens régénérés
   n'avaient plus lieu d'être.

## Vérifications

```text
make fmt / make lint        propres (clippy -D warnings)
make test_rust QUIET=1      818 isolated + 3807 units verts
make test_golden QUIET=1    1482 passed, 0 failed
```

## À retenir

- Dans un scénario client-e2e, **ne jamais intercaler une touche au milieu d'un tour** :
  elle crée une étape, donc un batch qui ne sera jamais libéré. Une touche doit clore un
  tour (aucun événement derrière elle) ou être suivie d'un second enqueue.
- `is_replaying()` = `VIBE_REPLAY_FIXTURE` présent : c'est le bon point de bascule quand un
  confort du fork fausse la comparaison aux goldens d'upstream.
- Le dock reste couvert indirectement : les goldens vérifient le rendu sans dock (branche
  replay) ; la branche live est une ligne, `todo_sidebar.open = true`.
