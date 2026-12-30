# Squadron Ready Room

**FR** — Le hub de la suite Squadron Ready Room : des outils libres pour DCS World, pour préparer la mission, la voler et la débriefer. Le site : https://mirabellebenou.github.io/

**EN** — The hub of the Squadron Ready Room suite: free tools for DCS World, to prepare the mission, fly it and debrief it. The site: https://mirabellebenou.github.io/

☕ Ces outils sont gratuits et libres, et le resteront. S'ils vous rendent service, vous pouvez [soutenir le projet sur Ko-fi](https://ko-fi.com/mirabellebenou). Un grand merci pour votre soutien ! · These tools are free and open source, and will stay that way. If they help you, you can [support the project on Ko-fi](https://ko-fi.com/mirabellebenou). A big thank you for your support!

DCS World est une marque d'Eagle Dynamics ; ces outils n'en sont pas affiliés. · DCS World is a trademark of Eagle Dynamics; these tools are not affiliated with it.

Licence / Licence : AGPL-3.0-or-later (voir / see `LICENSE`).

## Structure · Layout

Site statique, sans étape de build : du HTML, du CSS et du JavaScript écrits à la main, servis tels quels par GitHub Pages (branche `main`, racine). · Static site, no build step: hand-written HTML, CSS and JavaScript served as is by GitHub Pages (`main` branch, root).

```
index.html                 la page, bilingue FR/EN · the page, bilingual
404.html                   page d'erreur · error page
favicon.svg
assets/css/site.css        styles
assets/js/site.js          langue, versions, annonces, théâtres, tutoriels, images · language, versions, announcements, theatres, tutorials, pictures
assets/img/                images des cartes, insignes, image de partage · card pictures, badges, share image
assets/captures/           captures de la section « En images » · screenshots of the "In pictures" section
assets/fonts/              Oswald et Inter (licences OFL incluses) · Oswald and Inter (OFL licences included)
data/versions.json         dernières versions des outils (écrit par l'action) · latest tool versions (written by the workflow)
data/annonces.json         nouveautés écrites à la main · hand-written news
data/theatres.json         table des théâtres et tampon d'état (tenue à la main) · theatres table and status stamps (hand-maintained)
data/tutoriels.json        vidéos de la section Tutoriels · videos of the Tutorials section
data/captures.json         captures de la section « En images », titres et légendes · screenshots of "In pictures", titles and captions
.github/workflows/         versions.yml (versions), tests.yml (tests)
.github/scripts/versions.py
tests/                     python3 -m unittest
```

## Les versions · Versions

**FR** — L'action `versions` tourne chaque jour à 05:17 UTC (et à la demande : onglet Actions, « Run workflow »). Pour chacun des sept dépôts d'outils, elle lit la dernière release publiée, met à jour `data/versions.json` et ne commite que si un tag ou une date a changé (auteur : `github-actions[bot]`, message `versions: <tags>`). Un dépôt qui ne répond pas garde sa valeur précédente. La page lit ce fichier : aucune version n'est écrite en dur dans le HTML.

**EN** — The `versions` workflow runs daily at 05:17 UTC (and on demand: Actions tab, “Run workflow”). For each of the seven tool repositories it reads the latest published release, updates `data/versions.json`, and commits only if a tag or a date changed (author: `github-actions[bot]`, message `versions: <tags>`). A repository that fails to answer keeps its previous value. The page reads this file: no version is hard-coded in the HTML.

## Les annonces et les tampons · Announcements and stamps

**FR** — `data/annonces.json` (écrit à la main, jamais touché par l'action) : `{"annonces": [{"date": "AAAA-MM-JJ", "nom": {"fr", "en"}, "texte": {"fr", "en"}, "suite": {"fr", "en"}, "lien": "#ancre"}]}`. `suite`, facultative, est une seconde ligne, montrée dans « Dernières nouveautés » seulement : le bandeau du haut reste sur une ligne. `remplace`, facultatif, liste des tags de release (`["MP-V2.4.0", "MM-V1.2.0"]`) que l'annonce regroupe : ces releases ne font plus de ligne à part dans les nouveautés (le tableau des versions, lui, les montre toujours). Les annonces se mêlent aux releases dans « Dernières nouveautés » et dans le bandeau (la plus récente en tête ; à jour égal, la release d'abord). `lien` est facultatif : une ancre de la page ou une adresse `https://` de ce site ou de GitHub ; tout autre lien est ignoré. Dans `data/theatres.json`, le champ `global` de chaque théâtre (`complet`, `en-cours`, `a-venir`, `bloque`, `non-prevu`) donne le tampon à côté du nom ; sans champ ou avec une valeur inconnue, pas de tampon. Dans `data/tutoriels.json`, `role` (`presentation`, `mission-commander`, `flight-leader`, `pilote`, `escadrille`) place la vidéo au-dessus des onglets ou dans son onglet (rôle absent ou inconnu : aucun onglet) et `num` (une chaîne : `"7"`, `"8 · 1"`) donne le numéro de la carte.

**EN** — `data/annonces.json` (hand-written, never touched by the workflow): `{"annonces": [{"date": "YYYY-MM-DD", "nom": {"fr", "en"}, "texte": {"fr", "en"}, "suite": {"fr", "en"}, "lien": "#anchor"}]}`. `suite`, optional, is a second line, shown in “Latest news” only: the banner at the top stays on one line. `remplace`, optional, lists the release tags (`["MP-V2.4.0", "MM-V1.2.0"]`) that the announcement groups: those releases no longer get a line of their own in the news (the versions table still shows them). Announcements are merged with the releases in “Latest news” and in the banner (newest first; on the same day the release comes first). `lien` is optional: an anchor of the page or an `https://` address of this site or of GitHub; any other link is ignored. In `data/theatres.json`, each theatre's `global` field (`complet`, `en-cours`, `a-venir`, `bloque`, `non-prevu`) gives the stamp beside the name; no field, or an unknown value, means no stamp. In `data/tutoriels.json`, `role` (`presentation`, `mission-commander`, `flight-leader`, `pilote`, `escadrille`) puts the video above the tabs or in its tab (no role, or an unknown one: no tab) and `num` (a string: `"7"`, `"8 · 1"`) is the number shown on the card.

## Tests

`python3 -m unittest` (Playwright et Chromium pour la page · Playwright and Chromium for the page). Ils tournent sur un serveur local, jamais sur le réseau. · They run against a local server, never on the network.
