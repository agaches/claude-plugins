# Charte d'infographie

Une infographie résume un sujet en une image, pour un public non technique. Elle est écrite dans
`<racine_dat>/infographies/<sujet-kebab>.svg` depuis les pages déjà rédigées, et la page source
reçoit un lien vers elle.

## Règles

- **SVG autonome** : aucune ressource externe (image, police, feuille de style), aucun script, aucun
  `foreignObject`, aucun `@import`.
- **Titre** : un `<title>` qui nomme le sujet.
- **Source** : un `<desc>` qui cite le chemin de la page source.
- **Blocs** : au plus `blocs_max_infographie` éléments `<g class="bloc …">` (valeur du réglage :
  `dat_commun.BLOCS_MAX_INFOGRAPHIE`). Au-delà, regrouper ou faire deux infographies.
- **Couleurs** : une par niveau, par les classes `niveau-entreprise`, `niveau-solution` et
  `niveau-socle` du `<style>` interne ; chaque bloc porte la classe de son niveau.
- **Texte** : court, en mots courants, sans sigle non expliqué. Il doit tenir dans son bloc.
- **Fidélité** : aucune donnée (chiffre, nom, propriétaire, lien) absente des pages. Une information
  manquante n'est pas dessinée.

## Espace de noms

Un fichier SVG a besoin de l'attribut `xmlns` pour s'afficher. Le recopier tel que dans le gabarit,
avec `&#58;` à la place du deux-points : c'est un identifiant, rien n'est téléchargé, mais
`verifier_dat.py` refuse toute adresse web écrite en clair dans le fichier. Même précaution inutile
ailleurs : le reste du SVG ne contient aucune adresse.

## Gabarit

Remplacer les textes entre crochets, garder un bloc par idée, ajuster `height` et `viewBox` au nombre
de blocs.

```svg
<svg xmlns="http&#58;//www.w3.org/2000/svg" width="640" height="360" viewBox="0 0 640 360" role="img">
  <title>[Sujet de l'infographie]</title>
  <desc>Source : [chemin de la page source]</desc>
  <style>
    text { font-family: sans-serif; fill: #ffffff; text-anchor: middle; }
    .titre { fill: #1f2933; font-size: 22px; font-weight: bold; }
    .nom { font-size: 18px; font-weight: bold; }
    .detail { font-size: 14px; }
    .fond { fill: #ffffff; }
    .niveau-entreprise { fill: #5b2a86; }
    .niveau-solution { fill: #1d5fa7; }
    .niveau-socle { fill: #2f6b3a; }
  </style>
  <rect class="fond" width="640" height="360"/>
  <text class="titre" x="320" y="40">[Sujet de l'infographie]</text>
  <g class="bloc niveau-entreprise">
    <rect x="40" y="70" width="560" height="70" rx="8"/>
    <text class="nom" x="320" y="100">[Besoin métier]</text>
    <text class="detail" x="320" y="124">[Qui en profite, en une phrase]</text>
  </g>
  <g class="bloc niveau-solution">
    <rect x="40" y="165" width="560" height="70" rx="8"/>
    <text class="nom" x="320" y="195">[Solution]</text>
    <text class="detail" x="320" y="219">[Ce qu'elle fait, en une phrase]</text>
  </g>
  <g class="bloc niveau-socle">
    <rect x="40" y="260" width="560" height="70" rx="8"/>
    <text class="nom" x="320" y="290">[Socle technique]</text>
    <text class="detail" x="320" y="314">[Où elle tourne, en une phrase]</text>
  </g>
</svg>
```

Le `fill:` d'un bloc vient de sa classe de niveau, héritée par son `rect` ; les textes restent blancs.
