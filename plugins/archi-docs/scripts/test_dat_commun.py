"""Tests unitaires de dat_commun (ACT-001)."""

import tempfile
import unittest
from pathlib import Path

import dat_commun as dc


def sortes(texte):
    return [ligne.sorte for ligne in dc.analyser(texte)]


class ReglagesACT001(unittest.TestCase):
    def test_valeurs(self):
        self.assertEqual(
            (dc.RACINE_DAT, dc.DOSSIER_ADR, dc.MODELES_DAT, dc.VERSION_LIKEC4,
             dc.NIVEAUX_DEFAUT, dc.LIGNES_MAX_BLOC, dc.BLOCS_MAX_INFOGRAPHIE),
            ("docs/dat", "docs/adr", "agaches/dat/modeles@dat-v1", "1.61.1",
             ("solution", "socle"), 5, 6))


class FrontmatterACT001(unittest.TestCase):
    def test_lecture(self):
        self.assertEqual(dc.lire_frontmatter("---\ntitre: A : b\n\nxx\n---\ncorps\n"),
                         ({"titre": "A : b"}, 5, ["frontmatter, ligne invalide 4"]))
        self.assertEqual(dc.lire_frontmatter("# T\n---\n"), (None, 0, []))
        self.assertEqual(dc.lire_frontmatter("---\na: 1\n"), (None, 0, ["frontmatter non fermé"]))
        self.assertEqual(dc.lire_frontmatter(""), (None, 0, []))

    def test_controle(self):
        champs = {"niveau": "x", "schema": "2", "lignes_max": "-1"}
        self.assertEqual(
            dc.controler_frontmatter(champs, ("schema", "niveau", "type")),
            ["frontmatter, schema invalide : 2", "frontmatter, niveau invalide : x",
             "frontmatter, type manquant", "frontmatter, lignes_max invalide : -1"])
        self.assertEqual(dc.controler_frontmatter({"lignes_max": "0"}, ()), [])

    def test_ecriture_relue(self):
        champs = {"schema": "1", "titre": "T"}
        texte = dc.ecrire_frontmatter(champs)
        self.assertEqual(texte, "---\nschema: 1\ntitre: T\n---\n")
        self.assertEqual(dc.lire_frontmatter(texte), (champs, 4, []))


class AnalyseACT001(unittest.TestCase):
    def test_chaque_sorte(self):
        texte = ("---\na: 1\n---\n# T\n- a\n12) b\n|c|\n> d\n  e\n\tf\n\ng\n #h\n"
                 "<!-- i -->\n```py x\nj\n```\n")
        self.assertEqual(sortes(texte), [
            "frontmatter"] * 3 + ["titre", "liste", "liste", "tableau", "citation", "indente",
                                  "indente", "vide", "texte", "texte", "commentaire",
                                  "code", "code", "code"])
        self.assertEqual(dc.analyser(texte)[-2].langue, "py")
        titre = dc.analyser(texte)[3]
        self.assertEqual((titre.numero, titre.niveau, titre.titre), (4, 1, "T"))

    def test_commentaires_multilignes(self):
        texte = "<!-- a\n\n## non\n```\nfin --> suite\ntexte <!-- b\nc -->\n`<!--` d\n<!-->\ne\n"
        self.assertEqual(sortes(texte), [
            "commentaire"] * 4 + ["texte", "texte", "commentaire", "texte", "commentaire", "texte"])

    def test_code_cloture(self):
        texte = "````\n```\n<!--\n````\na\n~~~\n```\n"
        self.assertEqual(sortes(texte), ["code"] * 4 + ["texte", "code", "code"])

    def test_blocs(self):
        self.assertEqual(dc.blocs("a\nb\n- c\nd\n\ne\n"), [(1, 2), (4, 1), (6, 1)])


class SectionsACT001(unittest.TestCase):
    def test_sections(self):
        texte = ("## A \n\n<!-- q -->\n<!-- likec4:v -->\n<!-- /likec4 -->\n### s\n"
                 "## B\n<!-- likec4:v -->\n```mermaid\nx\n```\n<!-- /likec4 -->\n# H\nz\n"
                 "```\n## non\n```\n")
        a, b = dc.sections(texte)
        self.assertEqual((a.titre, a.ligne, b.titre, b.ligne), ("A", 1, "B", 7))
        self.assertTrue(dc.a_consigne(a))
        self.assertFalse(dc.a_consigne(b))
        self.assertFalse(dc.est_vide(a))  # sous-titre = contenu
        self.assertFalse(dc.est_vide(b))
        self.assertTrue(dc.est_vide(dc.sections("## C\n<!-- q\n\nr -->\n\n")[0]))


class MarqueursACT001(unittest.TestCase):
    def test_blocs(self):
        texte = "```\n<!-- likec4:non -->\n```\n<!-- likec4:v_1 -->\n<!-- /likec4 -->\n"
        self.assertEqual(dc.blocs_likec4(texte), [dc.BlocVue("v_1", 4, 5)])

    def test_non_fermes(self):
        for texte, ligne in (("<!-- likec4:a -->\n", 1), ("x\n<!-- /likec4 -->\n", 2),
                             ("<!-- likec4:a -->\n<!-- likec4:b -->\n<!-- /likec4 -->\n", 1)):
            with self.assertRaisesRegex(ValueError, f"^{ligne} : marqueur likec4 non fermé$"):
                dc.blocs_likec4(texte)


class LiensACT001(unittest.TestCase):
    def test_liens(self):
        texte = ('[a](x.md "T") ![b](<y z.svg>)\n`[c](non)` <!-- [d](non) -->\n```\n[e](non)\n```\n'
                 "[![f](i.svg)](p_(1).md) [`g`](g.md)\n")
        self.assertEqual(dc.liens(texte), [
            (1, "x.md"), (1, "y z.svg"), (6, "i.svg"), (6, "p_(1).md"), (6, "g.md")])

    def test_relatif(self):
        self.assertTrue(dc.est_relatif("../a.md#b"))
        for cible in ("", "#a", "/a", "https://x", "mailto:a"):
            self.assertFalse(dc.est_relatif(cible), cible)


class PagesACT001(unittest.TestCase):
    def test_lister(self):
        with tempfile.TemporaryDirectory() as dossier:
            racine = Path(dossier)
            for nom in ("index.md", "modeles/a.md", "livrable/b.md", "z.md", "s/index.md",
                        "s/modeles/c.md", "s/d.txt"):
                (racine / nom).parent.mkdir(parents=True, exist_ok=True)
                (racine / nom).write_text("", encoding="utf-8")
            self.assertEqual([p.relative_to(racine).as_posix() for p in dc.lister_pages(racine)],
                             ["s/index.md", "s/modeles/c.md", "z.md"])


if __name__ == "__main__":
    unittest.main()
