"""Publie une release du hub depuis une branche release/HUB-V<x.y.z> (bibliotheque standard seule).

Lance par .github/workflows/release.yml. Controles, dans l'ordre :
  1. la branche s'appelle release/HUB-V<x.y.z> ;
  2. sa tete est la tete de main (la branche ne porte aucun commit a elle) ;
  3. CHANGELOG.md a une section « ## HUB-V<x.y.z> — <date> » non vide : ce sont les notes de la release ;
  4. le tag n'existe pas encore.
Puis : la release est creee sur ce commit (le tag avec elle), et la branche release/ est supprimee.
Code 0 si tout va bien, 1 sinon (le message dit quel controle a echoue). Le jeton n'est jamais ecrit.
"""
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request

RE_BRANCHE = re.compile(r"release/(HUB-V\d+\.\d+\.\d+)")


def notes_du_changelog(texte, tag):
    """Le corps de la section « ## <tag> ... » jusqu'a la section suivante, ou None."""
    lignes = texte.splitlines()
    debut = None
    for i, l in enumerate(lignes):
        if debut is None and re.match(r"##\s+" + re.escape(tag) + r"(\s|$)", l):
            debut = i + 1
        elif debut is not None and l.startswith("## "):
            corps = "\n".join(lignes[debut:i]).strip()
            return corps or None
    if debut is None:
        return None
    return "\n".join(lignes[debut:]).strip() or None


class Api:
    def __init__(self, repo, token, base="https://api.github.com"):
        self.repo, self.token, self.base = repo, token, base

    def request(self, methode, chemin, corps=None):
        h = {"Authorization": "Bearer " + self.token, "Accept": "application/vnd.github+json",
             "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "hub-release"}
        data = None
        if corps is not None:
            data = json.dumps(corps).encode("utf-8")
            h["Content-Type"] = "application/json"
        req = urllib.request.Request(self.base + "/repos/" + self.repo + chemin, data=data, headers=h, method=methode)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                brut, statut = r.read(), r.status
        except urllib.error.HTTPError as e:
            brut, statut = e.read(), e.code
        try:
            return statut, json.loads(brut.decode("utf-8")) if brut else None
        except ValueError:
            return statut, None


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True).stdout.strip()


def publier(branche, tete, tete_main, changelog, api, log=print):
    m = RE_BRANCHE.fullmatch(branche or "")
    if not m:
        log("ECHEC 1 : la branche %r n'est pas release/HUB-V<x.y.z>" % branche)
        return 1
    tag = m.group(1)
    if not tete or tete != tete_main:
        log("ECHEC 2 : la tete de la branche (%s) n'est pas la tete de main (%s)" % (tete, tete_main))
        return 1
    notes = notes_du_changelog(changelog, tag)
    if not notes:
        log("ECHEC 3 : CHANGELOG.md n'a pas de section %s non vide" % tag)
        return 1
    statut, _ = api.request("GET", "/git/ref/tags/" + tag)
    if statut == 200:
        log("ECHEC 4 : le tag %s existe deja" % tag)
        return 1
    statut, objet = api.request("POST", "/releases", {"tag_name": tag, "target_commitish": tete, "name": tag,
                                                      "body": notes, "draft": False, "prerelease": False})
    if statut != 201:
        log("ECHEC 5 : la creation de la release a repondu HTTP %s" % statut)
        return 1
    log("Release %s publiee : %s" % (tag, (objet or {}).get("html_url", "")))
    statut, _ = api.request("DELETE", "/git/refs/heads/" + branche)
    log("Branche %s supprimee." % branche if statut == 204 else "La branche %s n'a pas pu etre supprimee (HTTP %s)." % (branche, statut))
    return 0


def main():
    git("fetch", "--quiet", "origin", "+refs/heads/main:refs/remotes/origin/main")
    with open("CHANGELOG.md", encoding="utf-8") as f:
        changelog = f.read()
    api = Api(os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"])
    return publier(os.environ.get("GITHUB_REF_NAME", ""), git("rev-parse", "HEAD"),
                   git("rev-parse", "refs/remotes/origin/main"), changelog, api)


if __name__ == "__main__":
    sys.exit(main())
