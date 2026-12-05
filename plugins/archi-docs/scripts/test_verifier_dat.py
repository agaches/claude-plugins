"""Tests unitaires de verifier_dat (ACT-005)."""

import contextlib
import io
import unittest

import verifier_dat


class TestSchemaStructurel(unittest.TestCase):  # ACT-005
    def test_blocs_adjacents_et_cloture_longue(self):
        texte = "````text\n```mermaid\ngraph TD\n````\n```mermaid\n\n  flowchart LR\n```\n"
        self.assertTrue(verifier_dat._schema_structurel(texte))
        self.assertFalse(verifier_dat._schema_structurel("````text\n```mermaid\ngraph TD\n````\n"))

    def test_bloc_entre_marqueurs_ignore(self):
        bloc = "```mermaid\ngraph TD\n```\n"
        self.assertFalse(verifier_dat._schema_structurel(f"<!-- likec4:v -->\n{bloc}<!-- /likec4 -->\n"))
        self.assertTrue(verifier_dat._schema_structurel(f"<!-- likec4:v -->\n{bloc}"))


class TestVues(unittest.TestCase):  # ACT-005
    def test_noms_de_vues(self):
        texte = ("views {\n  view index {\n  }\n  view of cloud {\n  }\n  // view non\n"
                 "  dynamic view flux {\n  }\n\tdeployment view socle_deploiement {\n  }\n}\n")
        self.assertEqual(verifier_dat._VUE.findall(texte), ["index", "flux", "socle_deploiement"])


class TestSvg(unittest.TestCase):  # ACT-005
    def test_blocs_comptes_sur_le_mot_bloc(self):
        maximum = verifier_dat.dat_commun.BLOCS_MAX_INFOGRAPHIE
        autres = '<g class="blocage"/><!-- <g class="bloc"> --><g data-class="bloc"></g>'
        svg = "<svg><title>t</title>" + "<g id='a>b' class='x bloc'></g>" * maximum + autres + "</svg>"
        self.assertEqual(verifier_dat._controler_svg(svg), ([], []))
        _, avertissements = verifier_dat._controler_svg(svg + '<g\nclass="bloc">')
        self.assertEqual(avertissements, [(0, f"{maximum + 1} blocs, maximum {maximum}")])


class TestArguments(unittest.TestCase):  # ACT-005
    def test_erreurs_d_arguments(self):
        for argv in ([], ["a", "--modeles", "b"], ["--inconnu"], ["dossier-absent-xyz"]):
            erreur = io.StringIO()
            with contextlib.redirect_stderr(erreur):
                self.assertEqual(verifier_dat.main(argv), 1)
            self.assertTrue(erreur.getvalue().startswith("erreur : "))


if __name__ == "__main__":
    unittest.main()
