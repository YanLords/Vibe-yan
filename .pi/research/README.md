# `.pi/research/` — fiches d'analyse du fork

Une fiche par sujet, écrite après lecture du code (jamais de mémoire) :

| Fiche | Sujet |
| :--- | :--- |
| `vibe-rs-loop.md` | Boucle d'événements, deadlines, canaux bornés, mutation `&mut App` |
| `vibe-rs-server-rpc.md` | Framing NDJSON, corrélation `pending`, multiplex, erreurs |
| `app-server-ports.md` | `SessionBackend` → adapter harness → `harness/core` |
| `harness-core.md` | Compaction, checkpoint, features du moteur PyO3 |
| `fork-teleport.md` | Téléport fork vs upstream v3.1.1 |

Format : ce que fait le composant, qui l'appelle, bornes déclarées, ce qui casse
si on y touche, extrait de code cité avec `fichier:ligne`.
