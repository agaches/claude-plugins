"""Tests unitaires ACT-007 : assembler_dat."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import assembler_dat


class TestAssemblerAct007(unittest.TestCase):
    def reecrire(self, texte):
        return assembler_dat._reecrire_liens(
            texte, "/d/guides", Path("/d/livrable"), {"/d/guides/a b.md": 2})

    def test_liens_act007(self):
        cas = {
            "[a](<a b.md#x>) [b](a%20b.md)": "[a](#page-2) [b](#page-2)",
            '![s](../img/s%201.svg "t")': '![s](../img/s%201.svg "t")',
            "[c](c.md#z) [d](sous/)": "[c](../guides/c.md#z) [d](../guides/sous/)",
            "`[c](c.md)` [e](#x) [f](https://x.fr/y)": "`[c](c.md)` [e](#x) [f](https://x.fr/y)",
        }
        for entree, attendu in cas.items():
            self.assertEqual(self.reecrire(entree), attendu)

    def test_titres_et_commentaires_act007(self):
        texte = "###### six\n# un <!-- c -->\n<!--\n\n-->\n```\n# code <!-- c -->\n```\n"
        lignes = assembler_dat._transformer(texte, "/d", Path("/d/livrable"), {})
        self.assertEqual([t for t, _ in lignes],
                         ["###### six", "## un", "```", "# code <!-- c -->", "```"])

    def test_lignes_vides_act007(self):
        lignes = [("a", False), ("", False), ("", False), ("b", False)]
        lignes += [("", False)] * 3 + [("```", True)] + [("", True)] * 3 + [("", False)]
        self.assertEqual(assembler_dat._reduire_vides(lignes),
                         ["a", "", "", "b", "", "```", "", "", ""])

    def test_git_introuvable_act007(self):
        with mock.patch("subprocess.run", side_effect=FileNotFoundError):
            self.assertEqual(assembler_dat._commit("."), "non versionné")

    def test_erreurs_act007(self):
        with tempfile.TemporaryDirectory() as racine:
            for argv, message in (
                ([racine], "erreur : index absent : index.md"),
                ([racine, "--date", "2026-02-30"], "erreur : date invalide : 2026-02-30"),
            ):
                erreurs = io.StringIO()
                with contextlib.redirect_stderr(erreurs):
                    self.assertEqual(assembler_dat.main(argv), 1)
                self.assertEqual(erreurs.getvalue().strip(), message)
            self.assertFalse((Path(racine) / "livrable").exists())


if __name__ == "__main__":
    unittest.main()
