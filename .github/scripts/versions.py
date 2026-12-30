#!/usr/bin/env python3
"""Tient data/versions.json a jour depuis les dernieres releases des sept depots.
Keeps data/versions.json up to date from the latest releases of the seven repos.

Bibliotheque standard seule. Codes de sortie : 0 = fichier ecrit (voir les tags
changes sur la sortie standard), 10 = rien a commiter, autre = erreur.
"""
import datetime
import json
import os
import sys
import urllib.error
import urllib.request

OWNER = "MirabelleBenou"
REPOS = [
    "dcs-squadron-ready-room",
    "dcs-mission-plan",
    "dcs-mission-map",
    "dcs-mission-generator",
    "dcs-mission-tools",
    "dcs-airfield-charts",
    "dcs-squadron-ready-room-agent",
]
EXIT_WRITTEN = 0
EXIT_NOTHING = 10


def fetch_latest(repo, token=None):
    """Renvoie {'tag','date','url'} ou None si le depot ne repond pas bien."""
    req = urllib.request.Request(
        "https://api.github.com/repos/%s/%s/releases/latest" % (OWNER, repo),
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "hub-versions",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.load(resp)
    except (urllib.error.URLError, OSError, ValueError):
        return None
    return parse_release(data)


def parse_release(data):
    if not isinstance(data, dict):
        return None
    tag, date, url = data.get("tag_name"), data.get("published_at"), data.get("html_url")
    if not (isinstance(tag, str) and tag and isinstance(date, str) and date
            and isinstance(url, str) and url):
        return None
    return {"tag": tag, "date": date, "url": url}


def load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        outils = data.get("outils")
        return outils if isinstance(outils, dict) else {}
    except (OSError, ValueError, AttributeError):
        return {}


def render(maj, outils):
    lines = ["{", '  "maj": %s,' % json.dumps(maj), '  "outils": {']
    keys = sorted(outils)
    for i, k in enumerate(keys):
        entry = json.dumps(outils[k], sort_keys=True, ensure_ascii=False)
        lines.append("    %s: %s%s" % (json.dumps(k), entry, "," if i < len(keys) - 1 else ""))
    lines += ["  }", "}", ""]
    return "\n".join(lines)


def update(path, fetch, now=None):
    """Met a jour le fichier. Renvoie la liste des tags changes (vide = rien ecrit)."""
    previous = load(path)
    merged = dict(previous)
    changed = []
    for repo in REPOS:
        new = fetch(repo)
        if new is None:
            continue  # la valeur precedente reste
        old = previous.get(repo)
        if not isinstance(old, dict) or old.get("tag") != new["tag"] or old.get("date") != new["date"]:
            changed.append(new["tag"])
        merged[repo] = new
    if not changed:
        return []
    maj = (now or datetime.datetime.now(datetime.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(render(maj, merged))
    return changed


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    path = argv[0] if argv else os.path.join("data", "versions.json")
    token = os.environ.get("GITHUB_TOKEN")
    changed = update(path, lambda repo: fetch_latest(repo, token))
    if not changed:
        print("rien a commiter")
        return EXIT_NOTHING
    message = "versions: " + ", ".join(changed)
    print(message)
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as fh:
            fh.write("message=%s\n" % message)
    return EXIT_WRITTEN


if __name__ == "__main__":
    sys.exit(main())
