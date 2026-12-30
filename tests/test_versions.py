import importlib.util
import json
import os
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("versions", os.path.join(ROOT, ".github", "scripts", "versions.py"))
versions = importlib.util.module_from_spec(spec)
spec.loader.exec_module(versions)

REPOS = versions.REPOS


def release(repo, n=0):
    tag = "T-%s-V1.%d" % (repo[-3:], n)
    return {"tag": tag, "date": "2026-12-0%dT10:00:00Z" % (n + 1),
            "url": "https://github.com/MirabelleBenou/%s/releases/tag/%s" % (repo, tag)}


class VersionsTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "versions.json")

    def tearDown(self):
        self.dir.cleanup()

    def read(self):
        with open(self.path, encoding="utf-8") as fh:
            return json.load(fh)

    def test_seven_ok(self):
        changed = versions.update(self.path, lambda r: release(r))
        self.assertEqual(len(changed), 7)
        data = self.read()
        self.assertEqual(sorted(data["outils"]), sorted(REPOS))
        self.assertIn("maj", data)
        for repo in REPOS:
            self.assertEqual(data["outils"][repo], release(repo))
        # une ligne par depot, cles triees
        text = open(self.path, encoding="utf-8").read()
        self.assertEqual(len([l for l in text.splitlines() if '"tag"' in l]), 7)
        keys = list(data["outils"])
        self.assertEqual(keys, sorted(keys))

    def test_404_keeps_previous(self):
        versions.update(self.path, lambda r: release(r))
        before = self.read()
        broken = REPOS[1]
        changed = versions.update(self.path, lambda r: None if r == broken else release(r, 1))
        data = self.read()
        self.assertEqual(data["outils"][broken], before["outils"][broken])
        self.assertEqual(len(changed), 6)
        for repo in REPOS:
            if repo != broken:
                self.assertEqual(data["outils"][repo], release(repo, 1))

    def test_404_without_previous_is_absent(self):
        changed = versions.update(self.path, lambda r: None if r == REPOS[0] else release(r))
        self.assertEqual(len(changed), 6)
        self.assertNotIn(REPOS[0], self.read()["outils"])

    def test_nothing_changed(self):
        versions.update(self.path, lambda r: release(r))
        with open(self.path, "rb") as fh:
            before = fh.read()
        changed = versions.update(self.path, lambda r: release(r))
        self.assertEqual(changed, [])
        with open(self.path, "rb") as fh:
            self.assertEqual(fh.read(), before)  # pas d'ecriture, "maj" seul ne suffit pas

    def test_exit_code_nothing(self):
        versions.update(self.path, lambda r: release(r))
        orig = versions.fetch_latest
        versions.fetch_latest = lambda repo, token=None: release(repo)
        try:
            self.assertEqual(versions.main([self.path]), versions.EXIT_NOTHING)
            os.remove(self.path)
            self.assertEqual(versions.main([self.path]), versions.EXIT_WRITTEN)
        finally:
            versions.fetch_latest = orig

    def test_one_tag_changed(self):
        versions.update(self.path, lambda r: release(r))
        target = REPOS[2]
        changed = versions.update(self.path, lambda r: release(r, 5) if r == target else release(r))
        self.assertEqual(changed, [release(target, 5)["tag"]])
        data = self.read()
        self.assertEqual(data["outils"][target], release(target, 5))

    def test_parse_release_rejects_incomplete(self):
        self.assertIsNone(versions.parse_release({"tag_name": "X"}))
        self.assertIsNone(versions.parse_release(None))
        self.assertEqual(versions.parse_release({"tag_name": "A", "published_at": "d", "html_url": "u", "x": 1}),
                         {"tag": "A", "date": "d", "url": "u"})


if __name__ == "__main__":
    unittest.main()
