import importlib.util
import pathlib
import unittest

_p = pathlib.Path(__file__).resolve().parent.parent / ".github" / "scripts" / "release.py"
_spec = importlib.util.spec_from_file_location("hub_release", _p)
release = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(release)

GRILLE = "### Version numbers\n\nEach release is tagged `HUB-V<major>.<minor>.<patch>`.\n"
CL = "# Changelog\n\n" + GRILLE + "\n## Unreleased\n\n## HUB-V1.1.0 — 2026-12-12\n\n- Un raccourci.\n\n## HUB-V1.0.0 — 2026-12-11\n\n- Premiere version.\n"
SHA = "a" * 40


class FakeApi:
    def __init__(self, tag_exists=False, create=201):
        self.calls, self.tag_exists, self.create = [], tag_exists, create

    def request(self, methode, chemin, corps=None):
        self.calls.append((methode, chemin, corps))
        if methode == "GET":
            return (200 if self.tag_exists else 404), None
        if methode == "POST":
            return self.create, {"html_url": "https://example/r"}
        return 204, None


class ReleaseTest(unittest.TestCase):
    def run_(self, branche="release/HUB-V1.1.0", tete=SHA, main=SHA, cl=CL, api=None):
        api = api or FakeApi()
        return release.publier(branche, tete, main, cl, api, log=lambda *_: None), api

    def test_publie_et_supprime_la_branche(self):
        rc, api = self.run_()
        self.assertEqual(rc, 0)
        post = [c for c in api.calls if c[0] == "POST"][0]
        self.assertEqual(post[2]["tag_name"], "HUB-V1.1.0")
        self.assertEqual(post[2]["target_commitish"], SHA)
        self.assertEqual(post[2]["body"], "- Un raccourci.\n\n" + GRILLE.strip())
        self.assertIn(("DELETE", "/git/refs/heads/release/HUB-V1.1.0", None), api.calls)

    def test_essai_ne_cree_rien(self):
        rc, api = self.run_(branche="release/essai-x", main="b" * 40)
        self.assertEqual(rc, 0)
        self.assertFalse([c for c in api.calls if c[0] in ("POST", "GET")])
        self.assertIn(("DELETE", "/git/refs/heads/release/essai-x", None), api.calls)

    def test_sans_grille(self):
        rc, api = self.run_(cl=CL.replace(GRILLE, ""))
        self.assertEqual((rc, api.calls), (1, []))

    def test_vrai_changelog(self):
        texte = (pathlib.Path(__file__).resolve().parent.parent / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertTrue(release.numeros(texte).startswith("### Version numbers"))
        tag = release.derniere_version(texte)
        self.assertRegex(tag, r"^HUB-V\d+\.\d+\.\d+$")
        self.assertTrue(release.notes_du_changelog(texte, tag))

    def test_derniere_section(self):
        self.assertEqual(release.notes_du_changelog(CL, "HUB-V1.0.0"), "- Premiere version.")

    def test_mauvais_nom_de_branche(self):
        rc, api = self.run_(branche="release/v1.1.0")
        self.assertEqual((rc, api.calls), (1, []))

    def test_branche_pas_a_la_tete_de_main(self):
        rc, api = self.run_(main="b" * 40)
        self.assertEqual((rc, api.calls), (1, []))

    def test_section_absente(self):
        rc, api = self.run_(branche="release/HUB-V2.0.0")
        self.assertEqual((rc, api.calls), (1, []))

    def test_tag_existant(self):
        rc, api = self.run_(api=FakeApi(tag_exists=True))
        self.assertEqual(rc, 1)
        self.assertFalse([c for c in api.calls if c[0] == "POST"])

    def test_creation_refusee(self):
        rc, api = self.run_(api=FakeApi(create=422))
        self.assertEqual(rc, 1)
        self.assertFalse([c for c in api.calls if c[0] == "DELETE"])


if __name__ == "__main__":
    unittest.main()
