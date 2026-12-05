"""Module commun des scripts DAT : réglages, frontmatter, lignes, sections, marqueurs, liens."""

import re
from dataclasses import dataclass
from pathlib import Path

# Réglages (seul endroit du code où figurent ces valeurs).
RACINE_DAT = "docs/dat"
DOSSIER_ADR = "docs/adr"
MODELES_DAT = "agaches/dat/modeles@dat-v1"
VERSION_LIKEC4 = "1.61.1"
NIVEAUX_DEFAUT = ("solution", "socle")
LIGNES_MAX_BLOC = 5
BLOCS_MAX_INFOGRAPHIE = 6

# Vocabulaire.
NIVEAUX = ("entreprise", "solution", "socle")
TYPES = ("tutoriel", "guide", "reference", "explication")
DOSSIERS_TYPE = {
    "tutoriel": "tutoriels",
    "guide": "guides",
    "reference": "reference",
    "explication": "explications",
}
LIBELLES_NIVEAU = {"entreprise": "Entreprise", "solution": "Solution", "socle": "Socle technique"}
LIBELLES_TYPE = {
    "tutoriel": "Tutoriels",
    "guide": "Guides",
    "reference": "Référence",
    "explication": "Explications",
}


@dataclass
class Ligne:
    numero: int
    sorte: str
    texte: str  # ligne brute
    visible: str = ""  # ligne sans ses parties en commentaire (vide pour code et frontmatter)
    langue: str = ""  # sorte code
    niveau: int = 0  # sorte titre
    titre: str = ""  # sorte titre


@dataclass
class Section:
    titre: str
    ligne: int
    lignes: list  # list[Ligne]


@dataclass
class BlocVue:
    vue: str
    ligne_ouverture: int
    ligne_fermeture: int


_CLOTURE = re.compile(r"\s*(`{3,}|~{3,})(.*)")
_TITRE = re.compile(r"(#{1,6}) (.*)")
_LISTE = re.compile(r"(?:[-*+]|[0-9]+[.)]) ")
_SPAN = r"(?<!`)(`+)(?!`).+?(?<!`)\1(?!`)"
_SPAN_OU_COMMENTAIRE = re.compile(_SPAN + r"|<!--")
_MARQUEUR = re.compile(r"<!--\s*(likec4:[A-Za-z_][A-Za-z0-9_]*|/likec4|index:debut|index:fin)\s*-->")
# ponytail: repère "](cible)" sans apparier le "[", suffit pour liens et images imbriqués.
_LIEN = re.compile(
    r"\]\(\s*(<[^<>]*>|(?:[^()\s]|\([^()\s]*\))*)(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^()]*\)))?\s*\)"
)


def _decouper(texte):
    lignes = texte.split("\n")
    if lignes[-1] == "":
        lignes.pop()
    return [ligne.rstrip("\r") for ligne in lignes]


def lire_frontmatter(texte: str) -> "tuple[dict[str, str] | None, int, list[str]]":
    lignes = _decouper(texte)
    if not lignes or lignes[0] != "---":
        return None, 0, []
    if "---" not in lignes[1:]:
        return None, 0, ["frontmatter non fermé"]
    fin = lignes.index("---", 1)
    champs, erreurs = {}, []
    for numero, ligne in enumerate(lignes[1:fin], start=2):
        if not ligne.strip():
            continue
        cle, separateur, valeur = ligne.partition(":")
        if separateur:
            champs[cle.strip()] = valeur.strip()
        else:
            erreurs.append(f"frontmatter, ligne invalide {numero}")
    return champs, fin + 1, erreurs


def controler_frontmatter(champs: dict, requis: "tuple[str, ...]") -> "list[str]":
    erreurs = []
    admis = {"niveau": NIVEAUX, "type": TYPES, "schema": ("1",)}
    for champ in requis:
        valeur = champs.get(champ, "")
        if not valeur:
            erreurs.append(f"frontmatter, {champ} manquant")
        elif champ in admis and valeur not in admis[champ]:
            erreurs.append(f"frontmatter, {champ} invalide : {valeur}")
    if "lignes_max" in champs and not re.fullmatch(r"[0-9]+", champs["lignes_max"]):
        erreurs.append(f"frontmatter, lignes_max invalide : {champs['lignes_max']}")
    return erreurs


def ecrire_frontmatter(champs: dict) -> str:
    return "---\n" + "".join(f"{cle}: {valeur}\n" for cle, valeur in champs.items()) + "---\n"


def _hors_commentaires(ligne, ouvert):
    """Rend (partie visible, commentaire touché, commentaire encore ouvert)."""
    visible, touche, position = [], ouvert, 0
    while position < len(ligne):
        if ouvert:
            fin = ligne.find("-->", position)
            if fin < 0:
                break
            position, ouvert = fin + 3, False
            continue
        trouve = _SPAN_OU_COMMENTAIRE.search(ligne, position)
        if not trouve:
            visible.append(ligne[position:])
            break
        if trouve.group() == "<!--":
            visible.append(ligne[position:trouve.start()])
            touche, ouvert = True, True
            position = trouve.start() + 2  # "<!-->" est un commentaire complet
        else:  # span de code : conservé tel quel
            visible.append(ligne[position:trouve.end()])
            position = trouve.end()
    return "".join(visible), touche, ouvert


def _classer(ligne):
    """Complète une Ligne hors frontmatter, code et commentaire seul."""
    brut = ligne.visible
    if not brut.strip():
        ligne.sorte = "vide"
        return
    if brut.startswith("\t") or brut.startswith("  "):
        ligne.sorte = "indente"
        return
    debut = brut.lstrip(" ")
    titre = _TITRE.match(debut)
    if titre:
        ligne.sorte = "titre"
        ligne.niveau = len(titre.group(1))
        ligne.titre = titre.group(2).strip()
    elif _LISTE.match(debut):
        ligne.sorte = "liste"
    elif debut.startswith("|"):
        ligne.sorte = "tableau"
    elif debut.startswith(">"):
        ligne.sorte = "citation"
    else:
        ligne.sorte = "texte"


def analyser(texte: str) -> "list[Ligne]":
    nb_frontmatter = lire_frontmatter(texte)[1]
    resultat = []
    cloture, langue, commentaire = "", "", False
    for numero, brut in enumerate(_decouper(texte), start=1):
        ligne = Ligne(numero, "", brut)
        resultat.append(ligne)
        if numero <= nb_frontmatter:
            ligne.sorte = "frontmatter"
            continue
        trouve = None if commentaire else _CLOTURE.fullmatch(brut)
        if cloture:
            ligne.sorte, ligne.langue = "code", langue
            if (trouve and trouve.group(1).startswith(cloture)
                    and not trouve.group(2).strip()):
                cloture = ""
            continue
        if trouve and not (trouve.group(1)[0] == "`" and "`" in trouve.group(2)):
            cloture = trouve.group(1)
            mots = trouve.group(2).split()
            langue = mots[0] if mots else ""
            ligne.sorte, ligne.langue = "code", langue
            continue
        ligne.visible, touche, commentaire = _hors_commentaires(brut, commentaire)
        if touche and not ligne.visible.strip():
            ligne.sorte = "commentaire"
        else:
            _classer(ligne)
    return resultat


def blocs(texte: str) -> "list[tuple[int, int]]":
    resultat = []
    for ligne in analyser(texte):
        if ligne.sorte != "texte":
            continue
        if resultat and sum(resultat[-1]) == ligne.numero:
            resultat[-1] = (resultat[-1][0], resultat[-1][1] + 1)
        else:
            resultat.append((ligne.numero, 1))
    return resultat


def sections(texte: str) -> "list[Section]":
    resultat, courante = [], None
    for ligne in analyser(texte):
        if ligne.sorte == "titre" and ligne.niveau <= 2:
            courante = None
            if ligne.niveau == 2:
                courante = Section(ligne.titre, ligne.numero, [])
                resultat.append(courante)
        elif courante:
            courante.lignes.append(ligne)
    return resultat


def a_consigne(section: Section) -> bool:
    for ligne in section.lignes:
        debut = ligne.texte.strip()
        if debut:
            return debut.startswith("<!--") and not _MARQUEUR.fullmatch(debut)
    return False


def est_vide(section: Section) -> bool:
    return all(ligne.sorte == "commentaire" or not ligne.texte.strip() for ligne in section.lignes)


def blocs_likec4(texte: str) -> "list[BlocVue]":
    resultat, ouvert = [], None  # ouvert : (vue, ligne)
    for ligne in analyser(texte):
        if ligne.sorte != "commentaire":
            continue
        trouve = _MARQUEUR.fullmatch(ligne.texte.strip())
        if not trouve:
            continue
        marqueur = trouve.group(1)
        if marqueur.startswith("likec4:"):
            if ouvert:
                raise ValueError(f"{ouvert[1]} : marqueur likec4 non fermé")
            ouvert = (marqueur[len("likec4:"):], ligne.numero)
        elif marqueur == "/likec4":
            if not ouvert:
                raise ValueError(f"{ligne.numero} : marqueur likec4 non fermé")
            resultat.append(BlocVue(ouvert[0], ouvert[1], ligne.numero))
            ouvert = None
    if ouvert:
        raise ValueError(f"{ouvert[1]} : marqueur likec4 non fermé")
    return resultat


def liens(texte: str) -> "list[tuple[int, str]]":
    resultat = []
    for ligne in analyser(texte):
        sans_code = re.sub(_SPAN, "code", ligne.visible)
        for trouve in _LIEN.finditer(sans_code):
            cible = trouve.group(1)
            if cible.startswith("<"):
                cible = cible[1:-1]
            resultat.append((ligne.numero, cible))
    return resultat


def est_relatif(cible: str) -> bool:
    return not (not cible or cible.startswith(("#", "/"))
                or re.match(r"[A-Za-z][A-Za-z0-9+.-]*:", cible))


def lister_pages(racine: Path) -> "list[Path]":
    racine = Path(racine)
    pages = []
    for chemin in racine.rglob("*.md"):
        relatif = chemin.relative_to(racine)
        if (chemin.is_file() and relatif.as_posix() != "index.md"
                and relatif.parts[0] not in ("modeles", "livrable")):
            pages.append(chemin)
    return sorted(pages, key=lambda chemin: chemin.relative_to(racine).as_posix())
