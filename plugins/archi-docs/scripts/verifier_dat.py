#!/usr/bin/env python3
"""Vérification des modèles DAT et de la doc.

Usage : verifier_dat.py <racine_dat>
        verifier_dat.py --modeles <dossier>

Rapport sur stdout (une ligne par constat, synthèse en dernier) ; code 1 s'il y a des erreurs.
"""

import argparse
import os
import re
import sys
import urllib.parse
from pathlib import Path

import dat_commun
from recuperer_modeles import retenir

REQUIS_MODELE = ("schema", "niveau", "type", "titre", "cible")
REQUIS_PAGE = ("niveau", "type")
_NON_AUTONOME = ("http://", "https://", 'xlink:href="http', "url(http", "@import", "<script", "<foreignobject")
_COMMENTAIRE_XML = re.compile(r"<!--.*?-->", re.S)
# Commentaires et CDATA sont reconnus pour être laissés tels quels ; seules les balises sont retouchées.
_BALISAGE = re.compile(
    r"""<!--.*?-->|<!\[CDATA\[.*?\]\]>|<[A-Za-z_](?:[^<>"']|"[^"]*"|'[^']*')*>""", re.S)
_ATTRIBUT = re.compile(r"""([^\s=/<>"']+)(\s*=\s*)("[^"]*"|'[^']*')""")
_ESPACE_DE_NOMS = re.compile(r"xmlns(?::[\w.-]+)?")
_TITRE_SVG = re.compile(r"<title[\s/>]", re.I)
_GROUPE = re.compile(r"""<g(?=[\s/>])(?:[^>"']|"[^"]*"|'[^']*')*>""")
_CLASSE = re.compile(r"""\sclass\s*=\s*(?:"([^"]*)"|'([^']*)')""")
# "view of x" est une vue sans nom.
_VUE = re.compile(r"^\s*(?:(?:dynamic|deployment)\s+)?view\s+(?!of\b)([A-Za-z_][\w-]*)", re.M)


def _accord(nombre, singulier, pluriel=None):
    return f"{nombre} {singulier if nombre <= 1 else pluriel or singulier + 's'}"


def _lire(chemin):
    return chemin.read_text(encoding="utf-8")


def verifier_modeles(dossier):
    """Rend (lignes du rapport, code retour)."""
    constats, conformes, non_conformes = [], 0, 0
    for chemin in sorted(dossier.glob("*.md"), key=lambda c: c.name):
        if not chemin.is_file() or chemin.name == "index.md" or not retenir(chemin.name):
            continue
        texte = _lire(chemin)
        champs, _, erreurs = dat_commun.lire_frontmatter(texte)
        if champs is None:
            erreurs = erreurs or ["frontmatter absent"]
        else:
            erreurs = erreurs + dat_commun.controler_frontmatter(champs, REQUIS_MODELE)
        messages = [f"{chemin.name} : {erreur}" for erreur in erreurs]
        messages += [
            f"{chemin.name} : section « {section.titre} » sans consigne"
            for section in dat_commun.sections(texte)
            if not dat_commun.a_consigne(section)
        ]
        constats += messages
        if messages:
            non_conformes += 1
        else:
            conformes += 1
    synthese = f"modèles : {conformes} conformes"
    if non_conformes:
        synthese += f", {non_conformes} non conformes"
    return constats + [synthese], 1 if non_conformes else 0


def _cibles(fichier, texte):
    """(ligne, cible telle qu'écrite, chemin visé) de chaque lien relatif."""
    for ligne, cible in dat_commun.liens(texte):
        if not dat_commun.est_relatif(cible):
            continue
        chemin = urllib.parse.unquote(re.split(r"[#?]", cible, maxsplit=1)[0])
        if chemin:
            yield ligne, cible, fichier.parent / chemin


def _schema_structurel(texte):
    """Vrai si un bloc mermaid hors marqueurs likec4 commence par graph ou flowchart."""
    try:
        vues = dat_commun.blocs_likec4(texte)
    except ValueError:  # marqueur non fermé : aucun bloc likec4 reconnu
        vues = []
    cloture, attente = "", False
    for ligne in dat_commun.analyser(texte):
        if ligne.sorte != "code":
            cloture = ""
            continue
        brut = ligne.texte.strip()
        if not cloture:
            cloture = re.match(r"`+|~+", brut).group()
            attente = ligne.langue == "mermaid" and not any(
                vue.ligne_ouverture < ligne.numero < vue.ligne_fermeture for vue in vues)
        elif brut.startswith(cloture) and not brut.strip(cloture[0]):
            cloture = ""
        elif attente and brut:
            if brut.startswith(("graph", "flowchart")):
                return True
            attente = False
    return False


def _controler_page(racine, page, texte):
    """Rend (erreurs, avertissements), listes de (ligne ou 0, message sans chemin)."""
    erreurs, avertissements = [], []
    champs, _, messages = dat_commun.lire_frontmatter(texte)
    if champs is None:
        messages = messages or ["frontmatter absent"]
        champs = {}
    else:
        messages = messages + dat_commun.controler_frontmatter(champs, REQUIS_PAGE)
    erreurs += [(0, message) for message in messages]

    maximum = champs.get("lignes_max", "")
    maximum = int(maximum) if re.fullmatch(r"[0-9]+", maximum) else dat_commun.LIGNES_MAX_BLOC
    if maximum:
        for debut, nombre in dat_commun.blocs(texte):
            if nombre > maximum:
                avertissements.append((debut, f"bloc de {nombre} lignes, maximum {maximum}"))
                break

    sections = dat_commun.sections(texte)
    modele = champs.get("modele")
    if modele:
        chemin = racine / "modeles" / modele
        if chemin.is_file():
            presentes = {section.titre for section in sections}
            absentes = [s.titre for s in dat_commun.sections(_lire(chemin)) if s.titre not in presentes]
            if absentes:
                avertissements.append((0, f"sections du modèle absentes : {', '.join(absentes)}"))
        else:
            avertissements.append((0, f"modèle introuvable : {modele}"))

    vides = sum(dat_commun.est_vide(section) for section in sections)
    if vides:
        avertissements.append((0, _accord(vides, "section à remplir", "sections à remplir")))
    if _schema_structurel(texte):
        avertissements.append((0, "schéma structurel hors LikeC4"))
    return erreurs, avertissements


def _sans_espaces_de_noms(texte):
    """Texte du SVG où la valeur des attributs xmlns et xmlns:<préfixe> est vidée."""
    def attribut(m):
        return m[1] + m[2] + '""' if _ESPACE_DE_NOMS.fullmatch(m[1]) else m[0]

    def balisage(m):
        return m[0] if m[0].startswith("<!") else _ATTRIBUT.sub(attribut, m[0])

    return _BALISAGE.sub(balisage, texte)


def _controler_svg(texte):
    erreurs, avertissements = [], []
    bas = _sans_espaces_de_noms(texte).lower()
    if any(motif in bas for motif in _NON_AUTONOME):
        erreurs.append((0, "infographie non autonome"))
    utile = _COMMENTAIRE_XML.sub("", texte)
    if not _TITRE_SVG.search(utile):
        erreurs.append((0, "infographie sans titre"))
    nombre = 0
    for groupe in _GROUPE.findall(utile):
        classe = _CLASSE.search(groupe)
        if classe and "bloc" in (classe.group(1) or classe.group(2) or "").split():
            nombre += 1
    if nombre > dat_commun.BLOCS_MAX_INFOGRAPHIE:
        avertissements.append((0, f"{_accord(nombre, 'bloc')}, maximum {dat_commun.BLOCS_MAX_INFOGRAPHIE}"))
    return erreurs, avertissements


def _vues(dossier):
    """Noms des vues des .c4 du dossier, ou None s'il n'y a aucun .c4."""
    fichiers = [chemin for chemin in dossier.glob("*.c4") if chemin.is_file()]
    if not fichiers:
        return None
    return {vue for chemin in fichiers for vue in _VUE.findall(_lire(chemin))}


def verifier_doc(racine):
    """Rend (lignes du rapport, code retour)."""
    erreurs, avertissements = [], []  # (chemin, ligne, texte du constat)

    def ajouter(chemin, constats):
        for liste, nouveaux in zip((erreurs, avertissements), constats):
            for ligne, message in nouveaux:
                position = f"{chemin}:{ligne}" if ligne else chemin
                liste.append((chemin, ligne, f"{position} : {message}"))

    def liens_casses(fichier, texte):
        return [(ligne, f"lien cassé {cible}")
                for ligne, cible, vise in _cibles(fichier, texte) if not os.path.exists(vise)]

    index = racine / "index.md"
    indexees = None
    if index.is_file():
        texte = _lire(index)
        indexees = {os.path.normpath(vise) for _, _, vise in _cibles(index, texte)}
        ajouter("index.md", (liens_casses(index, texte), []))
    else:
        ajouter("index.md", ([(0, "absent")], []))

    pages = dat_commun.lister_pages(racine)
    for page in pages:
        texte = _lire(page)
        de_page, a_signaler = _controler_page(racine, page, texte)
        if indexees is not None and os.path.normpath(page) not in indexees:
            de_page.append((0, "absente de l'index"))
        ajouter(page.relative_to(racine).as_posix(), (de_page + liens_casses(page, texte), a_signaler))

    for svg in (racine / "infographies").glob("*.svg"):
        if svg.is_file():
            ajouter(f"infographies/{svg.name}", _controler_svg(_lire(svg)))

    constats = [texte for _, _, texte in sorted(erreurs + avertissements, key=lambda c: c[:2])]
    attendues, presentes = _vues(racine / "modeles"), _vues(racine / "architecture")
    if attendues is not None and presentes is not None:
        for vue in sorted(attendues - presentes):
            avertissements.append(("architecture", 0, vue))
            constats.append(f"architecture : vue du modèle absente : {vue}")

    synthese = ", ".join((
        _accord(len(pages), "page"),
        _accord(len(erreurs), "erreur"),
        _accord(len(avertissements), "avertissement"),
    ))
    return constats + [synthese], 1 if erreurs else 0


class _Analyseur(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(f"arguments : {message}")


def main(argv=None) -> int:
    p = _Analyseur(description="Vérifie les modèles DAT ou la doc.")
    p.add_argument("racine_dat", nargs="?")
    p.add_argument("--modeles", metavar="dossier", help="vérifie un dossier de modèles")
    try:
        args = p.parse_args(argv)
        if (args.racine_dat is None) == (args.modeles is None):
            raise ValueError("arguments : donner <racine_dat> ou --modeles <dossier>")
        dossier = args.racine_dat if args.modeles is None else args.modeles
        if not dossier or not Path(dossier).is_dir():
            raise ValueError(f"dossier introuvable : {dossier}")
        verifier = verifier_doc if args.modeles is None else verifier_modeles
        lignes, code = verifier(Path(dossier))
    except (OSError, ValueError) as e:
        print(f"erreur : {e}", file=sys.stderr)
        return 1
    print("\n".join(lignes))
    return code


if __name__ == "__main__":
    sys.exit(main())
