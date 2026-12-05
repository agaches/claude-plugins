# archi-docs

Documentation d'architecture avec Claude : ADR (`/adr`) et dossier d'architecture technique, DAT
(`/dat`).

Les modèles ne sont pas dans le plugin : ils viennent d'un repo de modèles, ou du vôtre, et sont
copiés dans le projet au premier usage (`docs/adr/modeles/`, `docs/dat/modeles/`). Toute l'équipe
écrit avec les mêmes modèles, visibles en revue.

## Prérequis

- Claude Code, `git`, Python 3 (les scripts n'utilisent que la bibliothèque standard).
- Node.js (`npx`) pour `/dat` : les schémas structurels sont générés par
  [LikeC4](https://likec4.dev), lancé par `npx` sans installation par le plugin.
- Accès réseau à github.com pour copier les modèles depuis un repo GitHub (et au registre npm pour
  le premier lancement de LikeC4).
- Repo de modèles privé : `GH_TOKEN` défini (par exemple `GH_TOKEN=$(gh auth token)`).
- Facultatif : `pandoc`, pour convertir le DAT livrable en Word ou PDF.

## Installation

```
/plugin marketplace add agaches/claude-plugins
/plugin install archi-docs@agaches
```

## Usage

| Skill | Rôle |
|---|---|
| `/adr` | ADR dans `docs/adr/NNN-<sujet>.md`, modèle choisi selon la décision ; numérotation, statut et remplacement gérés |
| `/dat` | doc d'architecture dans `docs/dat/`, page par page : niveaux entreprise, solution et socle technique, types Diataxis |

## ADR

1. Premier `/adr` dans un projet : Claude propose la source des modèles
   ([agaches/adr](https://github.com/agaches/adr), un autre repo `owner/repo[@ref]`, ou un dossier
   local), les copie dans `docs/adr/modeles/` et y écrit `SOURCE.md` : source, commit, date, et un
   tableau « quand utiliser chaque modèle » que vous validez.
2. Ensuite : décrivez la décision, Claude choisit le modèle, rédige `docs/adr/NNN-<sujet>.md`, vous
   relisez, il committe.
3. « Mets à jour les modèles ADR » : nouvelle copie depuis la source, tableau conservé, diff à
   relire.

## DAT

| Étape | Demande type | Ce qui se passe |
|---|---|---|
| Démarrer | « démarre la doc d'architecture » | copie des modèles dans `docs/dat/modeles/`, choix des niveaux, pages squelettes à consignes, `index.md`, modèle LikeC4 dans `architecture/` |
| Rédiger une page | « rédige la page exigences non fonctionnelles » | une page, depuis le code, l'IaC, les docs ou vos propos ; `non renseigné` là où les sources se taisent ; index et vérification |
| Ajouter un schéma | « ajoute le schéma des conteneurs » | structure : Claude écrit le modèle LikeC4 et insère la vue ; séquence, états ou planning : Mermaid dans la page |
| Infographie | « fais une infographie de la solution » | un SVG autonome dans `infographies/`, tiré des pages écrites, lié depuis la page source |
| Livrable | « assemble le DAT » | un seul Markdown dans `livrable/`, régénéré depuis les pages |
| Mettre à jour les modèles | « mets à jour les modèles DAT » | nouvelle copie, diff à relire, sections et vues manquantes signalées ; pages modifiées seulement avec votre accord |

Conversion du livrable, à lancer vous-même :

```
pandoc docs/dat/livrable/dat-<date>.md -o dat.docx
```

### Source des modèles

Par défaut `agaches/dat/modeles@dat-v1` (ref épinglée). Vous pouvez donner un repo maison
(`owner/repo/chemin[@ref]` ou son URL GitHub) ou un dossier local.

## Scripts

Ils se lancent aussi seuls, depuis la racine du projet, en donnant leur chemin (dans un clone de ce
repo : `plugins/archi-docs/scripts/`) :

```
python3 <scripts>/recuperer_modeles.py <source> docs/dat/modeles [--maj]
python3 <scripts>/initialiser_dat.py docs/dat --niveaux solution,socle
python3 <scripts>/initialiser_dat.py docs/dat --page <modele> --nom <nom>
python3 <scripts>/indexer_dat.py docs/dat
python3 <scripts>/inserer_vues.py docs/dat
python3 <scripts>/verifier_dat.py docs/dat
python3 <scripts>/assembler_dat.py docs/dat
```

`recuperer_modeles.py` copie les `*.md` et `*.c4` du dossier source (sans ses sous-dossiers), sauf
`README*`, `exemple*` et `SOURCE.md`. Il refuse d'écrire dans un dossier qui contient des fichiers
sans `SOURCE.md` : vos modèles maison ne sont jamais écrasés.

## Exemple

Une ADR :

```
> fais une ADR : on garde PostgreSQL plutôt que MongoDB pour les commandes, c'est tranché
Modèles absents : je propose agaches/adr (copie dans docs/adr/modeles/). On y va ?
> oui
[copie, tableau d'usage validé]
Modèle avancé (deux options sérieuses). docs/adr/001-postgresql-pour-les-commandes.md, statut accepté.
```

Un DAT :

```
> démarre la doc d'architecture
Je propose les modèles agaches/dat/modeles@dat-v1 (copie dans docs/dat/modeles/). On y va ?
> oui
Niveaux proposés : solution, socle. Ça convient ?
> oui
[pages squelettes, index et modèle LikeC4 créés]
> rédige la page exigences non fonctionnelles
Modèle : solution, référence ; texte depuis les sources du repo.
[page écrite, SLA « non renseigné », rapport de vérification]
```
