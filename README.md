# claude-plugins

Marketplace Claude Code d'agaches : skills et plugins prêts à installer.

## Installation

```
/plugin marketplace add agaches/claude-plugins
/plugin install <plugin>@agaches
```

Mise à jour du catalogue : `/plugin marketplace update agaches`

## Plugins disponibles

| Plugin | Description |
|---|---|
| [archi-docs](plugins/archi-docs) | ADR et dossier d'architecture (DAT) page par page, schémas LikeC4 et Mermaid, à partir de vos modèles copiés dans le projet · [présentation](archi-docs.md) |
| [bento-mods](plugins/bento-mods) | Mods pour les decks Bento : garde-fous, audit du `#bento-doc`, panneau de plan du deck · [présentation](bento-mods.md) |
| [brain-build](plugins/brain-build) | Construire un produit avec des agents : besoin figé (`/brain`), puis un pilote orchestre analyste, testeur et développeurs en processus séparés jusqu'à la recette (`/build`) · [présentation](brain-build.md) |
| [idees-repas](plugins/idees-repas) | Idées de plats et menus de la semaine, selon la saison et les présences · [présentation](idees-repas.md) |
| [light-gtd](plugins/light-gtd) | Gestion des tâches GTD dans un Google Sheets : dictée, point du matin, succès, revue hebdo · [présentation](light-gtd.md) |
| [premiers-pas](plugins/premiers-pas) | Démarrer avec Claude sur un compte Team : un prompt guide le réglage de claude.ai, puis les apps utiles et un programme de formation · [présentation](premiers-pas.md) |
| [scaleway-tools](plugins/scaleway-tools) | Outils Scaleway : `ctrl+shift+enter` ouvre la console Scaleway depuis Claude Code, panneau FinOps de la dépense du jour et du mois · [présentation](scaleway-tools.md) |

## Ajouter un plugin

1. Créer `plugins/<nom>/` (kebab-case) :
   ```
   plugins/<nom>/
   ├── .claude-plugin/plugin.json
   ├── skills/<skill>/SKILL.md
   └── README.md
   ```
2. Déclarer l'entrée dans `.claude-plugin/marketplace.json` :
   ```json
   {
     "name": "<nom>",
     "source": "./plugins/<nom>",
     "description": "...",
     "version": "0.1.0"
   }
   ```
3. Valider : `claude plugin validate .`
4. Ajouter une ligne au tableau « Plugins disponibles ».

## Licence

MIT
