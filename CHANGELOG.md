# Changelog

## HUB-V1.1.0 — 2026-12-11

**FR**
- Un raccourci vers les nouveautés en haut de la page : la dernière release, et le lien vers toutes les nouveautés ; « Nouveautés » entre aussi dans le menu.
- La Ready Room de démonstration est en ligne : https://readyroom-demo.tail777510.ts.net/ (carte Ready Room et « Par où commencer »).
- La vidéo de présentation de la suite, en français et en anglais, dans la section Tutoriels.

**EN**
- A shortcut to the latest releases at the top of the page, and "What's new" in the menu.
- The demo Ready Room is online: https://readyroom-demo.tail777510.ts.net/ (Ready Room card and "Where to start").
- The suite's overview video, in French and English, in the Tutorials section.

## HUB-V1.0.0 — 2026-12-11

- Page vitrine bilingue FR/EN : accroche, « Une soirée de vol, trois temps », les six outils, par où commencer, tutoriels, théâtres, dernières nouveautés, contact et remerciements.
- Versions et nouveautés lues dans `data/versions.json`, tenu par l'action `versions` (quotidienne, ou à la demande).
- Table des théâtres (`data/theatres.json`) et tutoriels (`data/tutoriels.json`) pilotés par des fichiers de données.
- Polices et images servies par le site : aucune requête vers un tiers à l'ouverture.
- Tests : script des versions, page (FR/EN, largeurs, requêtes), garde-fou du dépôt.
