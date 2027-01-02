# Changelog

All notable changes to the **Squadron Ready Room hub** (https://mirabellebenou.github.io/), newest first. Format loosely follows [Keep a Changelog](https://keepachangelog.com).

### Version numbers

Each release is a GitHub release tagged `HUB-V<major>.<minor>.<patch>`:
- **major**: a redesign of the site;
- **minor**: a new section or function, or a change visible everywhere;
- **patch**: fixes.

The tools' versions and the latest releases shown on the site are updated every day by an action, without a release of the hub.

## HUB-V1.8.0 — 2027-01-02

**Mission Generator joins the suite**
- A seventh tool: its card, after Mission Map, with links to open it, to download it for offline use and to its repository. The NEW badge moves to it from Mission Map.
- "In pictures" has its tab, six pictures in French and in English.
- The theatres table has a Mission Generator column, "Complete" where the tool has the terrain of the map (Syria, Germany, Caucasus, Persian Gulf, Nevada, Normandy and both Marianas) and "Editing, without the terrain" elsewhere, Iraq included; the line under the table says the two theatres not planned are open in Mission Generator; the Persian Gulf altitude tiles are now those of Schilly and ours; the latest news announces the tool, and its version is updated every day like the others.
- "One flying evening" and "I create missions" now start with Mission Generator, then Mission Tools, then the briefing. The page says seven tools.
- Credits added: DCS Real Weather for the cloud layers, Schilly for the Persian Gulf map tiles, OpenStreetMap contributors for the place names, Copernicus WorldDEM-30 for the world relief.
- The Ready Room card takes the whole width, so that no card is left alone on its row: picture on top, beside the text from 1,024 px.
- Plainer wording for the hosting offer, the Agent, the "before" and "after" steps, two of the "Where to start" roles, the notes around the theatres table and on the map tiles, the credits, the Mission Generator card, announcement and picture captions.
- Mission Generator's 3D picture is framed closer on the parking.

## HUB-V1.7.0 — 2026-12-27

**New section: "In pictures"**
- Screenshots of the six tools, one tab per tool, three to six captioned pictures each, in French and English where the tool has both. Tap a picture to see it full screen; arrows or a swipe move to the next one. Each tool's card links to its tab. A tab's pictures load only when it opens.
- The pictures of the tool cards and of the top of the page now show the versions online: Ready Room 2, Mission Plan 2.6, Mission Tools 3, Mission Map 1.2.
- The menu becomes a button below 1,340 px, and the header stays on one line at every width.
- Credit added for the front-view aircraft drawings seen in two pictures: Goldwolf, DCS Reference Guide.

**Support the project**
- A Ko-fi link at the bottom of the page. The tools are free and will stay free.

**Theatres table: F10 map tiles brought up to date**
- Alt and Sat now shown separately for six theatres: Olympus Alt tiles are kept for Caucasus, Nevada and Persian Gulf, and will be redone for Normandy and Mariana Islands (now available there); our Sat tiles are to come.

**Mission Plan 2.5 and Mission Tools 3 announced**
- New announcement, on one line: MP-V2.5.0, MT-V3.0.0 and MT-V3.1.0, linked to the tools section.

**Mission Plan 2.6 announced**
- New announcement, on one line: MP-V2.6.0: the Archives theme and the briefing sent to the Ready Room; second line: satellite backgrounds, silhouette symbols, tablet and phone.

**The film: "Prepare, fly, debrief"**
- The Tutorials section opens on the 100-second film of Mission Plan and the Ready Room, before the overview video; each language shows its own version.

**Theatres section: a new note links to the download page of our F10 map tiles (.tar archives, non-commercial use)**

**Squadron Ready Room V2 announced**
- New announcement, on one line: Squadron Ready Room RR-V2.0.0 and RR-V2.0.1: the full-screen operations map with playback and altitude; second line: agent orders from Discord, a DCS server tab, "My calendar", phone and tablet, the squadron-file style.
- Tests: the shipped announcements are picked by date, so a newer one can go on top; one new test covers the RR V2 line.

## HUB-V1.6.0 — 2026-12-16

**Tutorials: four tabs by role, the number on each card**
- The Tutorials section shows the overview video on its own, above four tabs: Mission Commander, Flight Leader, Pilot, Squadron. One role is shown at a time; each tab says how many videos it holds in the language shown ("coming" when none), and an empty tab stays clickable. The tab you chose is kept when you switch language.
- Each card carries its tutorial number in a small framed stamp ("Tutorial 8 · 1"), like the theatre stamps.
- Keyboard: left and right arrows, Home and End move between the tabs. A single playlist link stays below the tabs.
- `data/tutoriels.json`: two new fields per video, `role` (`presentation`, `mission-commander`, `flight-leader`, `pilote` or `escadrille`; a video without a known role is shown in no tab) and `num` (the number shown on the card, a string).
- Tests: the three existing tutorial tests give their sample videos a role; 18 new tests cover the tabs.

## HUB-V1.5.2 — 2026-12-14

**Tutorial 7 in the Tutorials section**
- "Building your flight and the flight package" (Mission Plan · Flight Configurator), in English and French: each language shows its own video.
- Tests: the Mission Plan tile date is read from `data/versions.json` instead of being written in the test.

## HUB-V1.5.1 — 2026-12-14

**Tutorial 6 in the Tutorials section**
- "Planning the mission" (Ready Room): create the event, share the Mission Plan work with it, post it on Discord; in English and French, each language shows its own video.

## HUB-V1.5.0 — 2026-12-13

**An announcement can group releases; Mission Plan and Mission Map announced on one line**
- A hand-written announcement may list release tags (`remplace`): those releases no longer get a line of their own in "What's new"; the versions table still shows them.
- New announcement, on one line: Mission Plan MP-V2.4.0 and Mission Map MM-V1.2.0: coordinates of any point of the map, and fixes.

## HUB-V1.4.0 — 2026-12-12

**Announcements can carry a second line; the new Airfield Charts are announced**
- A hand-written announcement may add a second line (`suite`), shown under it in "What's new"; the banner at the top stays on one line.
- New announcement: new charts for Germany CW and Syria (Airfield Charts AC-V1.14.1): helicopter approaches redone, shelters read from the game, H1, H2… marks at runway accesses.

## HUB-V1.3.0 — 2026-12-12

**What's new can now carry hand-written news; theatres get an overall status stamp**
- "What's new" and the banner at the top merge hand-written announcements (`data/annonces.json`) with the latest releases, newest first. The first announcement: Syria's F10 Alt and Sat tiles are complete.
- Each theatre in the table carries a stamp beside its name: complete, in progress, coming, blocked or not planned, with a short legend under the table.
- Theatres table: the Persian Gulf operations map background is complete.
- Ready Room: free, best-effort hosting of a squadron's Ready Room, on request (on its card and under "I run a squadron").

## HUB-V1.2.5 — 2026-12-12

**Tutorials 4 and 5 in the Tutorials section; Syria map tiles complete**
- "The wing and the .miz flights" (Mission Plan · HQ) and "Editing the .miz without the editor" (Mission Tools), in English and French: each language shows its own video.
- Theatres table: Syria's F10 tiles are now ours for both Sat and Alt.

## HUB-V1.2.4 — 2026-12-11

**Tutorial 3 in the Tutorials section**
- "The reconnaissance photo" (Mission Plan · Recon Station), in English and French: each language shows its own video.

## HUB-V1.2.3 — 2026-12-11

**Tutorial 2 in the Tutorials section**
- "Writing the briefing — advanced format" (Mission Plan · Briefing Generator), in English and French: each language shows its own video.

## HUB-V1.2.2 — 2026-12-11

**Tutorial 1 in the Tutorials section**
- "Writing the briefing — standard format" (Mission Plan · Briefing Generator), in English and French: each language shows its own video.
- "The full playlist" now links the tutorials playlist on YouTube.

## HUB-V1.2.1 — 2026-12-11

**One forum thread for the whole suite**
- "Get in touch" links to the suite's single thread on the Eagle Dynamics forum.

## HUB-V1.2.0 — 2026-12-11

**The theatres table says where the map tiles come from**
- A new column, "DCS map tiles": ours, captured in DCS at the version shown, or those of DCS Olympus, an outside service whose date we do not know.
- Iraq and Mariana Islands WWII are listed as not planned for now.
- Kola and The Channel show "Map not owned" for what has to be read in the game.
- The operations map backgrounds are brought up to date (Nevada, Mariana Islands done; Persian Gulf being checked).

## HUB-V1.1.1 — 2026-12-11

**Mission Tools offline**
- The Mission Tools card has an "Offline" link to its latest release, like Mission Plan and Mission Map.

## HUB-V1.1.0 — 2026-12-11

**What's new, at the top of the page**
- A banner above the title shows the latest release of the suite and leads to all the latest releases.
- "What's new" joins the menu.

**The demo Ready Room is online**
- Try it from the Ready Room card ("Live demo") or from "Where to start": https://readyroom-demo.tail777510.ts.net/

**The overview video**
- The suite's overview video is in the Tutorials section, in French or English with the page.

## HUB-V1.0.0 — 2026-12-11

**The hub of the suite**
- A bilingual landing page (French and English): how the tools fit together (prepare, fly, debrief), the six tools, where to start for your role, tutorials, theatre coverage, latest releases, contact and thanks.
- The tools' versions and the latest releases are read from their GitHub releases every day by an action.
- Fonts and images are served by the site: nothing is loaded from a third party when the page opens.
