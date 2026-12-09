#!/usr/bin/env python3
"""Crée la documentation d'un projet à partir des modèles de <racine_dat>/modeles/."""

import argparse
import re
import sys
from pathlib import Path, PurePosixPath

import dat_commun
import indexer_dat

MODELES_ABSENTS = "modèles absents : lancer d'abord la récupération des modèles"
_HORS_MODELES = ("index.md", "SOURCE.md")
_KEBAB = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")


def _lire(chemin):
    return chemin.read_bytes().decode("utf-8")


def _cible(champs, modele):
    """Chemin de la page, relatif à racine_dat, sans possibilité d'en sortir."""
    erreurs = dat_commun.controler_frontmatter(champs, ("cible",))
    if erreurs:
        raise ValueError(f"{modele} : {erreurs[0]}")
    cible = PurePosixPath(champs["cible"])
    if cible.is_absolute() or ".." in cible.parts:
        raise ValueError(f"{modele} : cible invalide : {champs['cible']}")
    return cible.as_posix()


def _marquer(texte, modele):
    """Ajoute (ou remplace) `modele:` en dernier champ du frontmatter, le reste à l'identique."""
    fin = dat_commun.lire_frontmatter(texte)[1] - 1
    lignes = texte.split("\n")
    champs = [l for l in lignes[1:fin] if l.partition(":")[0].strip() != "modele"]
    retour = "\r" if lignes[0].endswith("\r") else ""
    return "\n".join([lignes[0], *champs, f"modele: {modele}{retour}", *lignes[fin:]])


def _creer(racine, chemin, contenu):
    """Écrit un fichier seulement s'il n'existe pas."""
    destination = racine / chemin
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        with destination.open("xb") as fichier:
            fichier.write(contenu)
    except FileExistsError:
        print(f"conservé : {chemin}")
    else:
        print(f"créé : {chemin}")


def _initialiser_niveaux(racine, niveaux):
    modeles = racine / "modeles"
    pages = []
    for modele in sorted(modeles.glob("*.md")):
        if modele.name in _HORS_MODELES:
            continue
        texte = _lire(modele)
        champs = dat_commun.lire_frontmatter(texte)[0] or {}
        if champs.get("niveau") not in niveaux or "{nom}" in champs.get("cible", ""):
            continue
        pages.append((_cible(champs, modele.name), _marquer(texte, modele.name).encode("utf-8")))
    vues = [(f"architecture/{c.name}", c.read_bytes()) for c in sorted(modeles.glob("*.c4"))]

    index = racine / "index.md"
    base = None
    if not index.exists():
        source = modeles / "index.md"
        base = _lire(source) if source.is_file() else indexer_dat.INDEX_DEFAUT
        indexer_dat.remplacer_bloc(base, "")  # marqueurs contrôlés avant toute création

    for chemin, contenu in sorted(pages) + vues:
        _creer(racine, chemin, contenu)
    if base is None:
        print("conservé : index.md")
    else:
        bloc = indexer_dat.construire_bloc(racine, Path(dat_commun.DOSSIER_ADR))
        _creer(racine, "index.md", indexer_dat.remplacer_bloc(base, bloc).encode("utf-8"))


def _initialiser_page(racine, modele, nom):
    source = racine / "modeles" / modele
    texte, champs = "", None
    if (Path(modele).name == modele and modele.endswith(".md")
            and modele not in _HORS_MODELES and source.is_file()):
        texte = _lire(source)
        champs = dat_commun.lire_frontmatter(texte)[0]
    if champs is None:
        raise ValueError(f"modèle inconnu : {modele}")
    if "{nom}" in champs.get("cible", ""):
        if nom is None:
            raise ValueError(f"--nom requis pour {modele}")
        if not _KEBAB.fullmatch(nom):
            raise ValueError(f"nom invalide : {nom}")
        texte = texte.replace("{nom}", nom)
        champs = dat_commun.lire_frontmatter(texte)[0]
    _creer(racine, _cible(champs, modele), _marquer(texte, modele).encode("utf-8"))


def main(argv: "list[str]") -> int:
    analyseur = argparse.ArgumentParser(prog="initialiser_dat.py", description=__doc__)
    analyseur.add_argument("racine_dat", type=Path)
    mode = analyseur.add_mutually_exclusive_group(required=True)
    mode.add_argument("--niveaux", help="niveaux séparés par des virgules")
    mode.add_argument("--page", help="nom d'un fichier modèle")
    analyseur.add_argument("--nom", help="nom en kebab-case, pour une cible avec {nom}")
    try:
        options = analyseur.parse_args(argv)
    except SystemExit as sortie:
        return sortie.code
    try:
        niveaux = []
        if options.niveaux is not None:
            niveaux = [n.strip() for n in options.niveaux.split(",")]
            for niveau in niveaux:
                if niveau not in dat_commun.NIVEAUX:
                    attendus = ", ".join(dat_commun.NIVEAUX)
                    raise ValueError(f"niveau inconnu : {niveau} (attendu : {attendus})")
        if not (options.racine_dat / "modeles").is_dir():
            raise ValueError(MODELES_ABSENTS)
        if options.page is None:
            _initialiser_niveaux(options.racine_dat, niveaux)
        else:
            _initialiser_page(options.racine_dat, options.page, options.nom)
    except (OSError, ValueError) as erreur:
        print(f"erreur : {erreur}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
