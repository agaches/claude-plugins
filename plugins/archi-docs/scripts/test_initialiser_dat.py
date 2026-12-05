"""Tests unitaires de initialiser_dat (ACT-004)."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from initialiser_dat import main


class TestInitialiser(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.racine = Path(tmp.name) / "dat"
        self.modeles = self.racine / "modeles"
        self.modeles.mkdir(parents=True)

    def poser(self, nom, texte):
        (self.modeles / nom).write_bytes(texte.encode("utf-8"))

    def lancer(self, *args):
        sortie, erreurs = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(sortie), contextlib.redirect_stderr(erreurs):
            code = main([str(self.racine), *args])
        return code, sortie.getvalue(), erreurs.getvalue()

    def test_act004_champ_modele_remplace_en_dernier(self):
        self.poser("m.md", "---\r\nmodele: ancien\r\ncible: p-{nom}.md\r\n---\r\n# {nom}\r\n")
        self.assertEqual(self.lancer("--page", "m.md", "--nom", "a-1")[0], 0)
        self.assertEqual((self.racine / "p-a-1.md").read_bytes(),
                         "---\r\ncible: p-a-1.md\r\nmodele: m.md\r\n---\r\n# a-1\r\n".encode())

    def test_act004_erreurs_de_page(self):
        self.poser("m.md", "---\ncible: p-{nom}.md\n---\n")
        cas = (
            (("--page", "absent.md"), "modèle inconnu : absent.md"),
            (("--page", "m.md"), "--nom requis pour m.md"),
            (("--page", "m.md", "--nom", "A_b"), "nom invalide : A_b"),
        )
        for args, message in cas:
            with self.subTest(args=args):
                self.assertEqual(self.lancer(*args), (1, "", f"erreur : {message}\n"))

    def test_act004_cible_hors_racine_refusee(self):
        self.poser("m.md", "---\nniveau: socle\ncible: ../dehors.md\n---\n")
        self.assertEqual(self.lancer("--niveaux", "socle")[0], 1)
        self.assertFalse((self.racine.parent / "dehors.md").exists())

    def test_act004_index_modele_sans_marqueurs_rien_cree(self):
        self.poser("m.md", "---\nniveau: socle\ncible: p.md\n---\n")
        self.poser("index.md", "# Sans marqueurs\n")
        self.assertEqual(self.lancer("--niveaux", "socle")[0], 1)
        self.assertEqual([c.name for c in self.racine.iterdir()], ["modeles"])

    def test_act004_ordre_de_sortie_et_index_par_defaut(self):
        self.poser("a.md", "---\nniveau: socle\ntype: guide\ncible: z.md\n---\n")
        self.poser("b.md", "---\nniveau: socle\ntype: guide\ncible: a.md\n---\n")
        self.poser("v.c4", "// vues\n")
        self.assertEqual(
            self.lancer("--niveaux", "socle")[1],
            "créé : a.md\ncréé : z.md\ncréé : architecture/v.c4\ncréé : index.md\n")
        self.assertIn("- [a](a.md)\n- [z](z.md)",
                      (self.racine / "index.md").read_text(encoding="utf-8"))

    def test_act004_modes_exclusifs(self):
        for args in ((), ("--niveaux", "socle", "--page", "m.md")):
            with self.subTest(args=args):
                code, _, erreurs = self.lancer(*args)
                self.assertNotEqual(code, 0)
                self.assertIn("usage", erreurs)


if __name__ == "__main__":
    unittest.main()
