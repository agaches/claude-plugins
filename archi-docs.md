# archi-docs

> Vos décisions et votre dossier d'architecture, tenus dans le repo avec vos propres modèles.

Plugin Claude Code de la marketplace [agaches/claude-plugins](README.md) : écrire des ADR et tenir
le dossier d'architecture (DAT) page par page avec Claude, à partir de modèles qui restent les vôtres.

Les modèles ne sont pas figés dans le plugin. Au premier usage dans un projet, Claude les copie
depuis un repo de modèles, par défaut [agaches/adr](https://github.com/agaches/adr) et
[agaches/dat](https://github.com/agaches/dat/tree/main/modeles), ou depuis le vôtre, dans
`docs/adr/modeles/` et `docs/dat/modeles/`. Ils sont versionnés avec le projet : toute l'équipe écrit avec les
mêmes, et une mise à jour se relit comme n'importe quel diff.

## Ce que fait le plugin

| Skill | Ce qui se passe |
|---|---|
| `/adr` | choix du modèle selon la décision (simple, avancé, exhaustif pour agaches/adr), numérotation `ADR-NNN`, statut, liens, remplacement d'une ADR acceptée par une nouvelle |
| `/dat` | doc d'architecture rangée par niveau (entreprise et données, solution, socle technique) puis par type Diataxis ; pages à consignes rédigées une à une ; schémas structurels tirés d'un modèle LikeC4 unique, Mermaid pour les séquences ; infographies SVG ; vérification de l'index et des liens ; DAT livrable en un fichier |

## Les garde-fous

- Rien d'inventé : une rubrique sans matière s'écrit « non renseigné ».
- Une ADR acceptée ne se réécrit pas, elle est remplacée.
- Une page du DAT à la fois, vérifiée par script (index, liens, écarts au modèle).
- Les modèles ne sont copiés qu'avec votre accord, et la mise à jour conserve vos réglages.

## Installation

```
/plugin marketplace add agaches/claude-plugins
/plugin install archi-docs@agaches
```

Détails et prérequis : [plugins/archi-docs](plugins/archi-docs/README.md).
