#!/usr/bin/env python3
"""Réécrit le bloc d'index de <racine_dat>/index.md à partir des pages et des ADR."""

import argparse
import os
import re
import sys
from pathlib import Path

import dat_commun

MARQUE_DEBUT = "<!-- index:debut -->"
MARQUE_FIN = "<!-- index:fin -->"
INDEX_DEFAUT = f"# Documentation d'architecture\n\n{MARQUE_DEBUT}\n{MARQUE_FIN}\n"

_NOM_ADR = re.compile(r"[0-9]{3}-.*\.md")


def _lire(chemin):
    # En octets : aucune conversion de fin de ligne.
    return chemin.read_bytes().decode("utf-8")


def _lien(libelle, chemin, racine):
    return f"- [{libelle}]({Path(os.path.relpath(chemin, racine)).as_posix()})"


def _titre_adr(chemin):
    for ligne in dat_commun.analyser(_lire(chemin)):
        if ligne.sorte == "titre" and ligne.niveau == 1:
            return ligne.titre
    return chemin.name


def construire_bloc(racine: Path, dossier_adr: Path) -> str:
    racine, dossier_adr = Path(racine), Path(dossier_adr)
    groupes = {}
    for page in dat_commun.lister_pages(racine):
        champs = dat_commun.lire_frontmatter(_lire(page))[0] or {}
        niveau, type_ = champs.get("niveau"), champs.get("type")
        if niveau in dat_commun.NIVEAUX and type_ in dat_commun.TYPES:
            libelle = champs.get("titre") or page.stem
            groupes.setdefault((niveau, type_), []).append(_lien(libelle, page, racine))

    lignes = []
    for niveau in dat_commun.NIVEAUX:
        types = [type_ for type_ in dat_commun.TYPES if (niveau, type_) in groupes]
        if types:
            lignes += ["", f"## {dat_commun.LIBELLES_NIVEAU[niveau]}"]
        for type_ in types:
            lignes += ["", f"### {dat_commun.LIBELLES_TYPE[type_]}", ""]
            lignes += groupes[niveau, type_]

    decisions = []
    if dossier_adr.is_dir():
        decisions = sorted(
            (c for c in dossier_adr.iterdir() if c.is_file() and _NOM_ADR.fullmatch(c.name)),
            key=lambda c: c.name,
        )
    if decisions:
        lignes += ["", "## Décisions", ""]
        lignes += [_lien(_titre_adr(adr), adr, racine) for adr in decisions]

    return "".join(f"{ligne}\n" for ligne in lignes + [""]) if lignes else ""


def remplacer_bloc(texte: str, bloc: str) -> str:
    """Rend le texte avec le contenu entre marqueurs remplacé ; ValueError sans les marqueurs."""
    reperes = {MARQUE_DEBUT: None, MARQUE_FIN: None}
    for ligne in dat_commun.analyser(texte):
        marque = ligne.texte.strip()
        # La sorte écarte les marqueurs cités dans un bloc de code.
        if ligne.sorte == "commentaire" and marque in reperes and reperes[marque] is None:
            reperes[marque] = ligne.numero
    debut, fin = reperes[MARQUE_DEBUT], reperes[MARQUE_FIN]
    if debut is None or fin is None or fin < debut:
        raise ValueError(f"index.md sans bloc {MARQUE_DEBUT} / {MARQUE_FIN}")
    lignes = texte.split("\n")
    return "\n".join(lignes[:debut]) + "\n" + bloc + "\n".join(lignes[fin - 1:])


def main(argv: "list[str]") -> int:
    analyseur = argparse.ArgumentParser(prog="indexer_dat.py", description=__doc__)
    analyseur.add_argument("racine_dat", type=Path)
    analyseur.add_argument("--adr", type=Path, default=Path(dat_commun.DOSSIER_ADR),
                           help="dossier des ADR (défaut : %(default)s)")
    try:
        options = analyseur.parse_args(argv)
    except SystemExit as sortie:
        return sortie.code
    index = options.racine_dat / "index.md"
    try:
        ancien = _lire(index) if index.exists() else None
        nouveau = remplacer_bloc(
            INDEX_DEFAUT if ancien is None else ancien,
            construire_bloc(options.racine_dat, options.adr),
        )
        if nouveau == ancien:
            print("index inchangé : index.md")
            return 0
        index.parent.mkdir(parents=True, exist_ok=True)
        index.write_bytes(nouveau.encode("utf-8"))
    except (OSError, ValueError) as erreur:
        print(f"erreur : {erreur}", file=sys.stderr)
        return 1
    print("index mis à jour : index.md")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
