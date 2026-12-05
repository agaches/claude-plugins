#!/usr/bin/env python3
"""Assemble le DAT livrable : un seul fichier Markdown dans <racine_dat>/livrable/."""

import argparse
import os
import re
import subprocess
import sys
from datetime import date
from pathlib import Path
from urllib.parse import unquote

import dat_commun


def _commit(racine):
    def git(*arguments):
        return subprocess.run(
            ["git", *arguments], cwd=racine, capture_output=True, text=True, check=True
        ).stdout.strip()

    try:
        commit = git("rev-parse", "--short", "HEAD")
        # Pathspecs relatifs à racine : tout le dépôt, sauf <racine>/livrable/.
        etat = git("status", "--porcelain", "--untracked-files=all",
                   "--", ":/", ":(exclude)livrable")
    except (OSError, subprocess.CalledProcessError):
        return "non versionné"
    return commit + (" + modifications" if etat else "")


def _titre(index):
    for ligne in dat_commun.analyser(index):
        if ligne.sorte == "titre" and ligne.niveau == 1:
            return ligne.titre
    raise ValueError("titre absent : index.md")


def _viser(dossier, cible):
    """Rend (chemin absolu visé, chemin écrit, '#ancre' ou '') d'un lien relatif."""
    chemin, diese, ancre = cible.partition("#")
    return os.path.normpath(os.path.join(dossier, unquote(chemin))), chemin, diese + ancre


def _pages(racine, index):
    connues = {str(page) for page in dat_commun.lister_pages(racine)}
    ordre = {}  # dict : ordre d'insertion, première occurrence seule
    for _, cible in dat_commun.liens(index):
        if dat_commun.est_relatif(cible):
            vise = _viser(racine, cible)[0]
            if vise in connues:
                ordre.setdefault(vise, len(ordre) + 1)
    return ordre


def _reecrire_liens(texte, dossier, livrable, rangs):
    # Les spans de code sont masqués à longueur égale : les positions restent valables.
    masque = re.sub(dat_commun._SPAN, lambda m: "x" * len(m.group()), texte)
    morceaux, fin = [], 0
    for trouve in dat_commun._LIEN.finditer(masque):
        debut, suite = trouve.span(1)
        cible = texte[debut:suite]
        chevrons = cible.startswith("<")
        if chevrons:
            cible = cible[1:-1]
        if not dat_commun.est_relatif(cible):
            continue
        vise, chemin, ancre = _viser(dossier, cible)
        if vise in rangs:
            nouvelle, chevrons = f"#page-{rangs[vise]}", False
        else:
            # Calcul sur le chemin tel qu'écrit, pour garder son encodage (%20).
            brut = os.path.normpath(os.path.join(dossier, chemin))
            nouvelle = Path(os.path.relpath(brut, livrable)).as_posix()
            nouvelle += ("/" if chemin.endswith("/") else "") + ancre
            chevrons = chevrons or " " in nouvelle
        morceaux += [texte[fin:debut], f"<{nouvelle}>" if chevrons else nouvelle]
        fin = suite
    return "".join(morceaux) + texte[fin:]


def _transformer(texte, dossier, livrable, rangs):
    """Rend les lignes de la page sous forme (texte, est_du_code)."""
    resultat = []
    for ligne in dat_commun.analyser(texte):
        if ligne.sorte in ("frontmatter", "commentaire"):
            continue
        if ligne.sorte == "code":
            resultat.append((ligne.texte, True))
            continue
        visible = ligne.visible
        if visible != ligne.texte:
            visible = visible.rstrip()
        if ligne.sorte == "titre" and ligne.niveau < 6:
            visible = visible.replace("#", "##", 1)
        resultat.append((_reecrire_liens(visible, dossier, livrable, rangs), False))
    return resultat


def _reduire_vides(lignes):
    """Réduit à une seule les suites de plus de deux lignes vides, hors code."""
    resultat, vides = [], []
    for texte, code in lignes:
        if not code and not texte.strip():
            vides.append("")
            continue
        resultat += vides if len(vides) <= 2 else [""]
        resultat.append(texte)
        vides = []
    return resultat  # les lignes vides finales sont abandonnées


def assembler(racine, jour):
    racine = Path(os.path.abspath(racine))
    chemin_index = racine / "index.md"
    if not chemin_index.is_file():
        raise ValueError("index absent : index.md")
    index = chemin_index.read_text(encoding="utf-8")
    livrable = racine / "livrable"
    lignes = [(texte, False) for texte in
              (f"# {_titre(index)}", "", f"Date : {jour}", f"Commit : {_commit(racine)}")]
    rangs = _pages(racine, index)
    for page, rang in rangs.items():
        lignes += [("", False), (f'<a id="page-{rang}"></a>', False), ("", False)]
        lignes += _transformer(Path(page).read_text(encoding="utf-8"),
                               os.path.dirname(page), livrable, rangs)
    sortie = livrable / f"dat-{jour}.md"
    etat = "remplacé" if sortie.exists() else "créé"
    livrable.mkdir(exist_ok=True)
    sortie.write_text("\n".join(_reduire_vides(lignes)) + "\n", encoding="utf-8")
    return f"{etat} : {sortie.relative_to(racine).as_posix()}"


def _date(valeur):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", valeur):
        raise ValueError(f"date invalide : {valeur}")
    try:
        date.fromisoformat(valeur)
    except ValueError:
        raise ValueError(f"date invalide : {valeur}") from None
    return valeur


def main(argv: "list[str]") -> int:
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("racine_dat")
    analyseur.add_argument("--date", help="AAAA-MM-JJ (défaut : date du jour)")
    try:
        options = analyseur.parse_args(argv)
    except SystemExit as sortie:  # argparse sort en 2, la spec demande 1
        return 1 if sortie.code else 0
    try:
        jour = date.today().isoformat() if options.date is None else _date(options.date)
        print(assembler(options.racine_dat, jour))
    except (OSError, ValueError) as erreur:
        print(f"erreur : {erreur}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
