"""Tests unitaires ACT-006 : insertion des vues LikeC4."""

import contextlib
import io
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import dat_commun
import inserer_vues


class TestInsererVuesACT006(unittest.TestCase):
    def setUp(self):
        temporaire = tempfile.TemporaryDirectory()
        self.addCleanup(temporaire.cleanup)
        self.racine = Path(temporaire.name)

    def test_act006_remplacement_plusieurs_blocs_en_crlf(self):
        texte = ("a\r\n<!-- likec4:x -->\r\n<!-- /likec4 -->\r\nb\r\n"
                 "<!-- likec4:y -->\r\nancien\r\n<!-- /likec4 -->")
        obtenu = inserer_vues.remplacer(
            texte, dat_commun.blocs_likec4(texte), {"x": "X1\nX2\n\n", "y": "Y\n"})
        self.assertEqual(obtenu, (
            "a\r\n<!-- likec4:x -->\r\n```mermaid\r\nX1\r\nX2\r\n```\r\n<!-- /likec4 -->\r\nb\r\n"
            "<!-- likec4:y -->\r\n```mermaid\r\nY\r\n```\r\n<!-- /likec4 -->"))

    def test_act006_commande_likec4_et_echec(self):
        (self.racine / "architecture").mkdir()
        (self.racine / "architecture" / "a.c4").write_text("", encoding="utf-8")
        echec = subprocess.CompletedProcess([], 2, "", "boum\n")
        erreurs = io.StringIO()
        with mock.patch("shutil.which", return_value="npx"), \
                mock.patch("subprocess.run", return_value=echec) as lancer, \
                contextlib.redirect_stderr(erreurs):
            self.assertEqual(inserer_vues.main([str(self.racine)]), 1)
        commande = lancer.call_args.args[0]
        self.assertEqual(commande[:6], [
            "npx", "-y", f"likec4@{dat_commun.VERSION_LIKEC4}", "gen", "mermaid", "-o"])
        self.assertEqual(commande[7], str(self.racine / "architecture"))
        self.assertFalse(Path(commande[6]).exists())
        self.assertEqual(erreurs.getvalue(), "erreur : LikeC4 a échoué :\nboum\n")


if __name__ == "__main__":
    unittest.main()
