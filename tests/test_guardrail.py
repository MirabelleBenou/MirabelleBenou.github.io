import os
import re
import subprocess
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Les mots courts sont cherches comme mots entiers : le plus court est une sous-chaine de
# « HOLDER » dans les licences AGPL et OFL, qui doivent rester telles quelles.
WHOLE_WORD = {"VE" + "AW", "K" + "HR", "4" + "th", "L" + "DE"}


def found(word, text):
    if word in WHOLE_WORD:
        return re.search(r"(?<![A-Za-z0-9])" + re.escape(word) + r"(?![A-Za-z0-9])", text) is not None
    return word in text


# Les mots sont assembles pour que ce fichier ne se declenche pas lui-meme.
FORBIDDEN = ["VE" + "AW", "K" + "HR", "4" + "th", "escadre " + "réelle", "L" + "DE",
             "DCS-" + "ReadyRoom", "-" + "Lots"]
MAIL = "ik" + "mail"
MAIL_OK = {"index.html", "assets/js/site.js"}
SKIP_DIRS = {".git", "__pycache__"}


def files():
    for base, dirs, names in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for n in names:
            p = os.path.join(base, n)
            yield os.path.relpath(p, ROOT).replace(os.sep, "/"), p


def text_of(p):
    with open(p, "rb") as fh:
        raw = fh.read()
    if b"\0" in raw:
        return None
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return None


class GuardrailTest(unittest.TestCase):
    def test_no_private_words(self):
        bad = []
        for rel, p in files():
            t = text_of(p)
            if t is None:
                continue
            for w in FORBIDDEN:
                if found(w, t):
                    bad.append((rel, w))
            if MAIL in t and rel not in MAIL_OK:
                bad.append((rel, MAIL))
        self.assertEqual(bad, [])

    def test_no_private_words_in_tracked_filenames(self):
        for rel, _ in files():
            for w in FORBIDDEN:
                self.assertNotIn(w, rel)


if __name__ == "__main__":
    unittest.main()
