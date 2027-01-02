import datetime
import functools
import http.server
import json
import os
import re
import threading
import unittest
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOIS_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sept", "Oct", "Nov", "Dec"]
MOIS_FR = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
DEMO = "https://readyroom-demo.tail777510.ts.net/"
SECTIONS = ["accueil", "cycle", "outils", "images", "commencer", "tutoriels", "theatres", "nouveautes", "contact", "merci"]
# mots temoins : propres a l'autre langue
FR_WORDS = ["Les outils", "Merci", "Théâtres", "Dernières nouveautés", "Nous écrire", "Tutoriels", "Par où commencer",
            "Préparer", "Voler", "Débriefer", "Ouvrir", "Hors ligne", "À venir", "Complet", "terrains"]
EN_WORDS = ["The tools", "Thanks", "Latest news", "Get in touch", "Tutorials", "Where to start", "Prepare", "Debrief",
            "Open", "Offline", "Coming soon", "Complete", "airfields", "Release notes"]


def pick_lang(obj, lang):
    return obj[lang]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def start_server():
    handler = functools.partial(QuietHandler, directory=ROOT)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


class PageBase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = start_server()
        cls.base = "http://127.0.0.1:%d" % cls.srv.server_address[1]
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.srv.shutdown()
        cls.srv.server_close()

    def open(self, lang=None, width=1280, routes=None, locale="fr-FR"):
        ctx = self.browser.new_context(viewport={"width": width, "height": 900}, locale=locale)
        self.addCleanup(ctx.close)
        page = ctx.new_page()
        self.errors, self.hosts = [], set()
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("request", lambda r: self.hosts.add(urlparse(r.url).netloc))
        for pattern, handler in (routes or {}).items():
            page.route(pattern, handler)
        # rien ne sort vers le reseau : les hotes externes sont repondus par un 204
        page.route(lambda u: urlparse(u).netloc not in ("", self.base.split("//")[1]),
                   lambda r: r.fulfill(status=204, body=""))
        url = self.base + "/index.html" + ("?lang=" + lang if lang else "")
        page.goto(url)
        page.wait_for_selector("#theatres-body tr")
        page.wait_for_load_state("networkidle")
        return page


class PageTest(PageBase):
    def check_lang(self, lang):
        page = self.open(lang)
        self.assertEqual(page.eval_on_selector("html", "e => e.lang"), lang)
        self.assertEqual(page.locator("h1").count(), 1)
        ids = page.eval_on_selector_all("main > section, footer section", "els => els.map(e => e.id)")
        self.assertEqual(ids, SECTIONS)
        self.assertEqual(page.locator("header.top").count(), 1)
        # sept cartes, version lue dans data/versions.json
        versions = json.load(open(os.path.join(ROOT, "data", "versions.json"), encoding="utf-8"))["outils"]
        cards = page.locator("article.card")
        self.assertEqual(cards.count(), 7)
        for i in range(7):
            repo = cards.nth(i).locator("[data-repo]").get_attribute("data-repo")
            self.assertIn(versions[repo]["tag"], cards.nth(i).locator("[data-repo]").inner_text())
        # trois nouveautes triees par date
        rows = page.locator("#news .row")
        self.assertEqual(rows.count(), 3)
        rows_text = [rows.nth(i).inner_text() for i in range(3)]
        all_tags = [v["tag"] for v in versions.values()]
        annonces = json.load(open(os.path.join(ROOT, "data", "annonces.json"), encoding="utf-8"))["annonces"]
        annonce_texts = [pick_lang(a["texte"], lang) for a in annonces]
        for t in rows_text:
            # une ligne de release (un tag) ou une annonce ecrite a la main
            self.assertTrue(any(tag in t for tag in all_tags) or any(a in t for a in annonce_texts), t)
        # table des theatres
        self.assertEqual(page.locator("#theatres-body tr").count(), 14)
        self.assertEqual(page.locator("#theatres-body tr").first.locator("td").count(), 6)
        # non prevus ailleurs, mais Mission Generator les ouvre : sa colonne (la cinquieme) dit ce qu'il en fait
        mg = {"Iraq": ("partiel", {"fr": "Édition, sans le terrain", "en": "Editing, without the terrain"}),
              "Mariana Islands WWII": ("complet", {"fr": "Complet", "en": "Complete"})}
        for nom, (etat, texte) in mg.items():
            row = page.locator("#theatres-body tr", has=page.locator("th", has_text=nom)).last
            self.assertEqual(row.locator(".st-non-prevu").count(), 5, nom)
            cell = row.locator("td").nth(4)
            self.assertEqual(cell.locator(".st-" + etat).count(), 1, nom)
            self.assertIn(texte[lang], cell.inner_text(), nom)
        # rien d'indefini a l'ecran
        body = page.inner_text("body")
        self.assertNotIn("undefined", body)
        self.assertNotIn("null", body)
        self.assertNotIn("NaN", body)
        # pas de texte de l'autre langue
        for w in (EN_WORDS if lang == "fr" else FR_WORDS):
            self.assertIsNone(re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", body), w)
        self.assertEqual(self.errors, [])
        return page

    def test_fr(self):
        self.check_lang("fr")

    def test_en(self):
        self.check_lang("en")

    def test_news_sorted_by_date(self):
        page = self.open("en")
        tags = page.eval_on_selector_all("#news .row .w", "els => els.map(e => e.textContent)")
        versions = json.load(open(os.path.join(ROOT, "data", "versions.json"), encoding="utf-8"))["outils"]
        by_tag = {v["tag"]: v["date"] for v in versions.values()}
        annonces = json.load(open(os.path.join(ROOT, "data", "annonces.json"), encoding="utf-8"))["annonces"]
        by_text = {a["texte"]["en"]: a["date"] for a in annonces}

        def day_of(x):
            for k, d in list(by_tag.items()) + list(by_text.items()):
                if k in x:
                    return d[:10]
            self.fail(x)
        days = [day_of(x) for x in tags]
        self.assertEqual(days, sorted(days, reverse=True))

    def test_language_resolution(self):
        page = self.open(None, locale="fr-FR")
        self.assertEqual(page.eval_on_selector("html", "e => e.lang"), "fr")
        page = self.open(None, locale="de-DE")
        self.assertEqual(page.eval_on_selector("html", "e => e.lang"), "en")
        page = self.open("fr", locale="en-US")
        self.assertEqual(page.eval_on_selector("html", "e => e.lang"), "fr")

    def jour_mission_plan(self):
        # la date de la tuile se lit dans data/versions.json, mise à jour par le workflow versions
        with open(os.path.join(ROOT, "data", "versions.json"), encoding="utf-8") as f:
            iso = json.load(f)["outils"]["dcs-mission-plan"]["date"]
        return datetime.date.fromisoformat(iso[:10])

    def test_toggle_without_reload(self):
        page = self.open("fr")
        page.evaluate("window.__marker = 42")
        title_fr = page.title()
        page.click("[data-set-lang=en]")
        self.assertEqual(page.eval_on_selector("html", "e => e.lang"), "en")
        self.assertEqual(page.evaluate("window.__marker"), 42)  # pas de rechargement
        self.assertNotEqual(page.title(), title_fr)
        self.assertIn("The tools", page.inner_text("body"))
        self.assertNotIn("Les outils", page.inner_text("body"))
        jour = self.jour_mission_plan()
        self.assertIn("%d %s" % (jour.day, MOIS_EN[jour.month - 1]), page.inner_text("#outil-mp"))
        page.click("[data-set-lang=fr]")
        self.assertEqual(page.eval_on_selector("html", "e => e.lang"), "fr")
        self.assertIn("%d %s" % (jour.day, MOIS_FR[jour.month - 1]), page.inner_text("#outil-mp"))
        # le choix est gardé
        page.goto(self.base + "/index.html")
        self.assertEqual(page.eval_on_selector("html", "e => e.lang"), "fr")

    def test_per_language_links(self):
        page = self.open("fr")
        self.assertTrue(page.locator("#outil-rr a[data-href-fr]").get_attribute("href").endswith("/dcs-squadron-ready-room/fr/"))
        self.assertTrue(page.locator("#outil-rra a").first.get_attribute("href").endswith("README.fr.md"))
        page.click("[data-set-lang=en]")
        self.assertTrue(page.locator("#outil-rr a[data-href-fr]").get_attribute("href").endswith("/dcs-squadron-ready-room/"))
        self.assertTrue(page.locator("#outil-rra a").first.get_attribute("href").endswith("README.md"))

    def test_roles_link_to_cards(self):
        page = self.open("fr")
        hrefs = page.eval_on_selector_all("#commencer .role a", "els => els.map(e => e.getAttribute('href'))")
        self.assertTrue(hrefs)
        for h in hrefs:
            if h == DEMO:
                continue  # le seul lien externe permis : la Ready Room de demonstration
            self.assertTrue(h.startswith("#outil-") or h == "#contact", h)
            self.assertEqual(page.locator(h).count(), 1)

    def test_offline_links(self):
        page = self.open("fr")
        for card, repo in (("mp", "dcs-mission-plan"), ("mm", "dcs-mission-map"), ("mg", "dcs-mission-generator"),
                           ("mt", "dcs-mission-tools")):
            href = "https://github.com/MirabelleBenou/%s/releases/latest" % repo
            self.assertEqual(page.locator('#outil-%s a[href="%s"]' % (card, href)).count(), 1, card)

    def test_forum_thread_link(self):
        page = self.open("fr")
        self.assertEqual(page.locator('#contact a[href^="https://forum.dcs.world/topic/394848-"]').count(), 1)

    def test_tiles_download_link(self):
        page = self.open("fr")
        link = page.locator("#tuiles a")
        self.assertEqual(link.get_attribute("href"), "https://dcs-tools-4thveaw.tail777510.ts.net/tuiles/archives/index.html")
        self.assertEqual(link.inner_text(), "Télécharger nos tuiles F10")
        page.click("[data-set-lang=en]")
        self.assertEqual(link.inner_text(), "Download our F10 tiles")

    def test_demo_link(self):
        page = self.open("fr")
        self.assertEqual(page.locator('#outil-rr a').first.get_attribute("href"), DEMO)
        self.assertEqual(page.locator('#commencer a[href="%s"]' % DEMO).count(), 2)

    def test_no_third_party_requests(self):
        # seule exception permise : les vignettes YouTube des tutoriels (cadrage §1, regle 4)
        self.open("fr")
        self.assertEqual(self.hosts - {"i.ytimg.com"}, {self.base.split("//")[1]})

    def test_newsflash_points_to_latest_release(self):
        page = self.open("fr")
        flash = page.locator("#newsflash")
        self.assertTrue(flash.is_visible())
        self.assertEqual(flash.get_attribute("href"), "#nouveautes")
        flash_text = " ".join(page.inner_text("#nf-text").split())
        # le bandeau reprend la premiere ligne des nouveautes (les donnees du jour changent chaque matin)
        first = " ".join(page.locator("#news .row").first.inner_text().split())
        self.assertIn(page.locator("#news .row").first.locator("strong").inner_text(), flash_text)
        self.assertIn(page.locator("#news .row").first.locator(".d").inner_text().split(" 20")[0], flash_text)
        self.assertEqual(page.locator('#nav a[href="#nouveautes"]').count(), 1)
        page.click("[data-set-lang=en]")
        self.assertIn("All the news", page.inner_text("#newsflash"))

    def test_widths_no_horizontal_scroll(self):
        for lang in ("fr", "en"):
            for width in (360, 768, 1280):
                page = self.open(lang, width=width)
                sw, iw = page.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
                self.assertLessEqual(sw, iw, "%s %d" % (lang, width))

    def test_mobile_nav_collapses(self):
        page = self.open("fr", width=360)
        self.assertFalse(page.locator("#nav").is_visible())
        page.click(".navtoggle")
        self.assertTrue(page.locator("#nav").is_visible())
        page.click("#nav a >> nth=1")
        self.assertFalse(page.locator("#nav").is_visible())
        page = self.open("fr", width=1366)
        self.assertTrue(page.locator("#nav").is_visible())
        self.assertFalse(page.locator(".navtoggle").is_visible())

    def test_table_scrolls_in_its_frame(self):
        page = self.open("fr", width=360)
        sw, cw = page.evaluate("(() => { const e = document.querySelector('.tablewrap'); return [e.scrollWidth, e.clientWidth]; })()")
        self.assertGreater(sw, cw)

    def test_discord_link(self):
        page = self.open("fr")
        self.assertEqual(page.locator("#contact a[href*=discord]").get_attribute("href"), "https://discord.gg/X4h39UFWSp")
        self.assertEqual(page.locator("#contact a[href^=mailto]").count(), 1)

    def test_external_links_noopener(self):
        page = self.open("fr")
        bad = page.eval_on_selector_all("a[target=_blank]", "els => els.filter(e => !e.rel.includes('noopener')).length")
        self.assertEqual(bad, 0)

    def test_every_image_has_alt_and_size(self):
        page = self.open("fr")
        bad = page.eval_on_selector_all("img", "els => els.filter(e => !e.hasAttribute('alt') || !e.width || !e.height).length")
        self.assertEqual(bad, 0)
        self.assertEqual(page.eval_on_selector("#outil-mp .shot", "e => e.alt"), "Mission Plan, l'écran d'accueil")
        page.click("[data-set-lang=en]")
        self.assertEqual(page.eval_on_selector("#outil-mp .shot", "e => e.alt"), "Mission Plan, the home screen")


class NoVersionsTest(PageBase):
    def test_versions_404(self):
        page = self.open("fr", routes={"**/data/versions.json": lambda r: r.fulfill(status=404, body="not found"),
                                       "**/data/annonces.json": lambda r: r.fulfill(status=404, body="not found")})
        self.assertEqual(page.locator("article.card").count(), 7)
        for i in range(7):
            meta = page.locator("article.card [data-repo]").nth(i)
            txt = meta.inner_text()
            self.assertNotRegex(txt, r"V\d")
        body = page.inner_text("body")
        self.assertNotIn("undefined", body)
        self.assertNotIn("null", body)
        self.assertEqual(page.locator("#news .row").count(), 0)
        self.assertFalse(page.locator("#newsflash").is_visible())
        self.assertEqual(self.errors, [])

    def test_versions_garbage(self):
        page = self.open("en", routes={"**/data/versions.json": lambda r: r.fulfill(status=200, body="{not json")})
        self.assertEqual(page.locator("article.card").count(), 7)
        self.assertEqual(self.errors, [])


class TutorialsTest(PageBase):
    def tutos(self, body):
        return {"**/data/tutoriels.json": lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(body))}

    def test_empty_ids_waiting_sentence(self):
        data = {"playlist": "", "videos": [{"id": "x", "role": "pilote", "titre": {"fr": "T", "en": "T"},
                                            "outil": {"fr": "a", "en": "a"}, "youtube": {"fr": "", "en": ""}}]}
        page = self.open("fr", routes=self.tutos(data))
        self.assertEqual(page.locator("#videos .video").count(), 0)
        self.assertTrue(page.locator("#videos-empty").is_visible())
        self.assertIn("Les premiers tutoriels arrivent.", page.inner_text("#tutoriels"))
        self.assertFalse(page.locator("#playlist").is_visible())
        page.click("[data-set-lang=en]")
        self.assertIn("The first tutorials are on their way.", page.inner_text("#tutoriels"))

    def test_fake_id_gives_card_by_language(self):
        data = {"playlist": "https://www.youtube.com/playlist?list=PLfake", "videos": [
            {"id": "x", "role": "pilote", "titre": {"fr": "Titre FR", "en": "Title EN"}, "outil": {"fr": "Toute la suite", "en": "The whole suite"},
             "youtube": {"fr": "idFR12345a", "en": "idEN12345b"}},
            {"id": "y", "role": "pilote", "titre": {"fr": "Vide", "en": "Empty"}, "outil": {"fr": "a", "en": "a"}, "youtube": {"fr": "", "en": ""}}]}
        page = self.open("fr", routes=self.tutos(data))
        self.assertEqual(page.locator("#videos .video").count(), 1)
        self.assertFalse(page.locator("#videos-empty").is_visible())
        self.assertEqual(page.locator("#videos .video a").last.get_attribute("href"), "https://www.youtube.com/watch?v=idFR12345a")
        self.assertEqual(page.locator("#videos .video img").get_attribute("src"), "https://i.ytimg.com/vi/idFR12345a/hqdefault.jpg")
        self.assertEqual(page.locator("#videos .video img").get_attribute("loading"), "lazy")
        self.assertEqual(page.locator("#videos .video a").last.get_attribute("target"), "_blank")
        self.assertTrue(page.locator("#playlist").is_visible())
        self.assertIn("Toute la playlist", page.inner_text("#playlist"))
        page.click("[data-set-lang=en]")
        self.assertEqual(page.locator("#videos .video a").last.get_attribute("href"), "https://www.youtube.com/watch?v=idEN12345b")
        self.assertIn("Title EN", page.inner_text("#videos"))
        # la vignette est en chargement différé : on l'amène à l'écran, loin sous la section « En images »
        page.locator("#videos .video img").scroll_into_view_if_needed()
        page.wait_for_function("document.querySelector('#videos .video img').complete")
        self.assertIn("ytimg.com", "".join(self.hosts))

    def test_only_one_language_id_falls_back(self):
        data = {"playlist": "", "videos": [{"id": "x", "role": "pilote", "titre": {"fr": "T", "en": "T"}, "outil": {"fr": "o", "en": "o"},
                                             "youtube": {"fr": "", "en": "idEN12345b"}}]}
        page = self.open("fr", routes=self.tutos(data))
        self.assertEqual(page.locator("#videos .video").count(), 1)
        self.assertFalse(page.locator("#playlist").is_visible())


if __name__ == "__main__":
    unittest.main()
