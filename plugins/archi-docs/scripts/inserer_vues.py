"""Insertion des vues LikeC4 (Mermaid) entre les marqueurs likec4 des pages d'une doc DAT."""

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import dat_commun

LIGNES_ERREUR_LIKEC4 = 20


class Echec(Exception):
    """Erreur affichée sur stderr ; aucune page n'est modifiée."""


def generer_mmd(racine: Path, sortie: str) -> None:
    npx = shutil.which("npx")
    if not npx:
        raise Echec("LikeC4 indisponible : installer Node.js, ou passer --mmd")
    architecture = racine / "architecture"
    if not any(architecture.rglob("*.c4")):
        raise Echec("erreur : modèle LikeC4 absent : architecture/")
    resultat = subprocess.run(
        [npx, "-y", f"likec4@{dat_commun.VERSION_LIKEC4}", "gen", "mermaid",
         "-o", sortie, str(architecture)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if resultat.returncode != 0:
        fin = (resultat.stderr.strip() or resultat.stdout.strip()).splitlines()
        raise Echec("\n".join(["erreur : LikeC4 a échoué :", *fin[-LIGNES_ERREUR_LIKEC4:]]))


def remplacer(texte: str, blocs: list, vues: dict) -> str:
    """Remplace les lignes entre marqueurs ; le reste du texte est conservé tel quel."""
    lignes = texte.split("\n")
    # De bas en haut : les numéros de ligne des blocs précédents restent valables.
    for bloc in reversed(blocs):
        fin = "\r" if lignes[bloc.ligne_ouverture - 1].endswith("\r") else ""
        contenu = ["```mermaid", *vues[bloc.vue].rstrip("\r\n").split("\n"), "```"]
        lignes[bloc.ligne_ouverture:bloc.ligne_fermeture - 1] = [ligne + fin for ligne in contenu]
    return "\n".join(lignes)


def inserer(racine: Path, mmd: Path) -> None:
    pages = dat_commun.lister_pages(racine)
    if (racine / "index.md").is_file():
        pages.append(racine / "index.md")
    erreurs, modifications, total = [], [], 0
    for page in sorted(pages, key=lambda chemin: chemin.relative_to(racine).as_posix()):
        nom = page.relative_to(racine).as_posix()
        texte = page.read_bytes().decode("utf-8")
        try:
            blocs = dat_commun.blocs_likec4(texte)
        except ValueError as erreur:  # message : "<ligne> : marqueur likec4 non fermé"
            erreurs.append(f"{nom}:{erreur}")
            continue
        vues, inconnues = {}, False
        for bloc in blocs:
            source = mmd / f"{bloc.vue}.mmd"
            if source.is_file():
                vues[bloc.vue] = source.read_text(encoding="utf-8")
            else:
                erreurs.append(f"{nom} : vue inconnue {bloc.vue}")
                inconnues = True
        if inconnues:
            continue
        total += len(blocs)
        nouveau = remplacer(texte, blocs, vues)
        if nouveau != texte:
            modifications.append((page, nom, nouveau))
    if erreurs:
        raise Echec("\n".join(erreurs))
    for page, nom, nouveau in modifications:
        page.write_bytes(nouveau.encode("utf-8"))
        print(f"mis à jour : {nom}")
    print(f"{total} vues insérées")


def main(argv: "list[str]") -> int:
    analyseur = argparse.ArgumentParser(prog="inserer_vues.py", description=__doc__)
    analyseur.add_argument("racine_dat", type=Path)
    analyseur.add_argument("--mmd", type=Path, help="dossier de .mmd déjà générés")
    options = analyseur.parse_args(argv)
    try:
        if options.mmd is not None:
            inserer(options.racine_dat, options.mmd)
        else:
            with tempfile.TemporaryDirectory() as temporaire:
                generer_mmd(options.racine_dat, temporaire)
                inserer(options.racine_dat, Path(temporaire))
    except Echec as echec:
        print(echec, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
