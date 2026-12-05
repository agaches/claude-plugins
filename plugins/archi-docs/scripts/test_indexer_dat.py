"""Tests unitaires de indexer_dat (ACT-004)."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from indexer_dat import INDEX_DEFAUT, construire_bloc, main, remplacer_bloc


class TestIndexer(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.racine = Path(tmp.name) / "dat"
        self.adr = Path(tmp.name) / "adr"

    def lancer(self):
        sortie, erreurs = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(sortie), contextlib.redirect_stderr(erreurs):
            code = main([str(self.racine), "--adr", str(self.adr)])
        return code, sortie.getvalue(), erreurs.getvalue()

    def test_act004_bloc_vide(self):
        self.assertEqual(construire_bloc(self.racine, self.adr), "")

    def test_act004_titres_par_defaut(self):
        page = self.racine / "socle" / "reseau.md"
        page.parent.mkdir(parents=True)
        page.write_text("---\nniveau: socle\ntype: guide\n---\n", encoding="utf-8")
        self.adr.mkdir()
        (self.adr / "002-sans-titre.md").write_text("```\n# code\n```\n", encoding="utf-8")
        self.assertEqual(
            construire_bloc(self.racine, self.adr),
            "\n## Socle technique\n\n### Guides\n\n- [reseau](socle/reseau.md)\n"
            "\n## Décisions\n\n- [002-sans-titre.md](../adr/002-sans-titre.md)\n\n")

    def test_act004_hors_bloc_conserve(self):
        texte = ("```\r\n<!-- index:fin -->\r\n```\r\n<!-- index:debut -->\r\n"
                 "ancien\r\n<!-- index:fin -->\r\nfin sans saut")
        self.assertEqual(
            remplacer_bloc(texte, "neuf\n"),
            "```\r\n<!-- index:fin -->\r\n```\r\n<!-- index:debut -->\r\n"
            "neuf\n<!-- index:fin -->\r\nfin sans saut")

    def test_act004_index_cree(self):
        code, sortie, _ = self.lancer()
        self.assertEqual((code, sortie), (0, "index mis à jour : index.md\n"))
        self.assertEqual((self.racine / "index.md").read_text(encoding="utf-8"), INDEX_DEFAUT)

    def test_act004_marqueurs_inverses(self):
        self.racine.mkdir()
        texte = b"<!-- index:fin -->\n<!-- index:debut -->\n"
        (self.racine / "index.md").write_bytes(texte)
        code, _, erreurs = self.lancer()
        self.assertEqual(code, 1)
        self.assertEqual(
            erreurs, "erreur : index.md sans bloc <!-- index:debut --> / <!-- index:fin -->\n")
        self.assertEqual((self.racine / "index.md").read_bytes(), texte)


if __name__ == "__main__":
    unittest.main()
