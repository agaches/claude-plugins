---
name: dat
description: Tient la documentation d'architecture (DAT, dossier d'architecture technique) d'un projet, page par page dans le repo, à partir de modèles copiés dans le projet. À utiliser pour démarrer la doc d'architecture, rédiger ou mettre à jour une page du DAT (« rédige la page exigences non fonctionnelles », architecture, flux, réseau, IAM, exploitation, données, catalogue, lineage), ajouter un schéma d'architecture (« ajoute le schéma des conteneurs de la solution », contexte, déploiement), décrire une séquence, des états ou un planning de migration (« décris la séquence de connexion d'un utilisateur »), produire une infographie, assembler le DAT livrable, ou « mets à jour les modèles DAT ».
---

# DAT

La doc d'architecture vit dans le repo, une page par sujet, rangée par niveau (entreprise, solution,
socle technique) puis par type Diataxis (tutoriel, guide, référence, explication). Les schémas
structurels sortent d'un seul modèle LikeC4.

## Réglages et scripts

Les réglages sont dans `<dossier de la skill>/../../scripts/dat_commun.py` : le lire avant d'agir et
prendre ses valeurs (`RACINE_DAT`, la racine de la doc, notée `<racine_dat>` ci-dessous ;
`MODELES_DAT` ; `NIVEAUX_DEFAUT` ; `BLOCS_MAX_INFOGRAPHIE`).

Les scripts se lancent depuis la racine du projet :

```
python3 <dossier de la skill>/../../scripts/<script>.py <arguments>
```

Code `1` : montrer le message tel quel et corriger la cause, sans contourner le script.

## Règles communes

- **Rien d'inventé** : aucun chiffre, nom de composant, propriétaire, SLA ou lien absent des sources
  (code, IaC, docs, propos de l'utilisateur). Une rubrique sans matière s'écrit `non renseigné`.
- **Une page à la fois.**
- **Sans question quand la demande suffit** : doc initialisée et page ou schéma désigné → agir
  directement, sans demander de confirmation (la demande peut venir d'un `claude -p` non
  interactif). Ne poser une question que si la page visée est indéterminable.
- Ne pas committer sans que l'utilisateur le demande.
- Pages courtes : suivre la longueur donnée par chaque consigne.

## 1. Démarrer (`<racine_dat>/modeles/` absent)

1. Proposer la source des modèles : `MODELES_DAT` (défaut), un autre repo `owner/repo/chemin[@ref]`
   (ou son URL), ou un dossier local. Les modèles sont copiés dans le projet, versionnés avec lui.
2. Accord → `recuperer_modeles.py <source> <racine_dat>/modeles` (repo privé : `GH_TOKEN`, par
   exemple `GH_TOKEN=$(gh auth token)`). Refus → s'arrêter sans rien écrire.
3. Demander les niveaux en proposant `NIVEAUX_DEFAUT`, avec `entreprise` en plus quand le repo
   documente le SI ou un domaine.
4. `initialiser_dat.py <racine_dat> --niveaux <liste séparée par des virgules>`. Aucun fichier
   existant n'est réécrit.

## 2. Choisir le modèle et le moyen

Sur une demande de page ou de schéma, annoncer **en une ligne** le modèle (niveau, type) et le moyen.

| La demande porte sur | Moyen |
|---|---|
| la structure : qui existe, qui parle à qui, où ça tourne | vue LikeC4 |
| le dynamique : séquence d'appels, états, planning de migration | Mermaid dans la page |
| une synthèse pour un public non technique | infographie (point 4) |

### Structure : vue LikeC4

1. Écrire ou compléter `<racine_dat>/architecture/*.c4` d'après les sources et les propos de
   l'architecte, qui n'a pas à connaître le DSL. Remplacer les éléments `a_remplacer` que les
   sources renseignent, avec leurs relations. Garder les noms des vues : les pages s'y réfèrent.
2. Dans la page, poser sous la section concernée (s'il n'y est pas déjà) :

   ```
   <!-- likec4:<vue> -->
   <!-- /likec4 -->
   ```

3. `inserer_vues.py <racine_dat>` remplit les blocs (Node.js et `npx` requis). Ne rien écrire à la
   main entre les marqueurs.
4. Puis `indexer_dat.py` et `verifier_dat.py` (point 3).

Jamais de Mermaid `graph` ou `flowchart` : il doublerait le modèle LikeC4.

### Dynamique : Mermaid

Écrire dans la page un bloc ```` ```mermaid ```` en `sequenceDiagram`, `stateDiagram-v2` (ou
`stateDiagram`) ou `gantt`, depuis les sources, hors marqueurs `likec4`. Ne pas modifier le `.c4`.
Puis `indexer_dat.py` et `verifier_dat.py` (point 3).

## 3. Rédiger une page

1. Lire les sources désignées par l'utilisateur ; à défaut, celles que nomment les consignes.
2. Page absente → `initialiser_dat.py <racine_dat> --page <modele> [--nom <nom-kebab>]`, où
   `<modele>` est un fichier de `<racine_dat>/modeles/` (`--nom` pour une cible avec `{nom}`).
3. Remplir la page : conserver le frontmatter, les titres `##` et les consignes `<!-- … -->`, écrire
   sous chaque consigne. Rubrique sans matière dans les sources : `non renseigné`.
4. Une décision qui engage (coûteuse à défaire, avec un vrai choix) : la renvoyer vers une skill ADR
   si une est disponible (`archi-docs:adr`), sinon la signaler à l'utilisateur.
5. `indexer_dat.py <racine_dat>`, puis `verifier_dat.py <racine_dat>`, et montrer le rapport.

Ne modifier aucune autre page que celle demandée (l'index peut changer). Les corrections que le
rapport suggère sur d'autres pages sont proposées, pas faites.

Dans un repo de solution, la page des données de la solution cite les objets du catalogue
d'entreprise par lien, sans le recopier.

## 4. Infographie

Sur demande :

1. Lire `<dossier de la skill>/references/infographie.md` et les pages sources déjà rédigées. Pages
   vides ou absentes : le dire, ne rien dessiner.
2. Écrire `<racine_dat>/infographies/<sujet-kebab>.svg` selon la charte, à partir de son gabarit.
3. Ajouter dans la page source un lien relatif vers le SVG.
4. `verifier_dat.py <racine_dat>` et montrer le rapport.

## 5. Livrable

`assembler_dat.py <racine_dat>` écrit `<racine_dat>/livrable/dat-<date>.md` depuis les pages, dans
l'ordre de l'index. Il se régénère et ne se modifie pas à la main. Rappeler la conversion, que le
plugin ne lance pas :

```
pandoc <racine_dat>/livrable/dat-<date>.md -o dat.docx
```

## 6. Mettre à jour les modèles

1. `recuperer_modeles.py <source> <racine_dat>/modeles --maj`, avec la source lue dans
   `<racine_dat>/modeles/SOURCE.md` (ligne `Source`). Si l'utilisateur veut une autre version, il
   donne la nouvelle ref.
2. Montrer le diff git de `<racine_dat>/modeles/` (et les nouveaux fichiers).
3. `verifier_dat.py <racine_dat>` et montrer le rapport.
4. Pour chaque ligne `vue du modèle absente`, proposer d'ajouter la vue au `.c4` du projet.

Les pages et `<racine_dat>/architecture/*.c4` ne sont modifiés qu'après accord, page par page.
