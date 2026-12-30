import json
import os
import re
import unittest

from .test_page import PageBase, ROOT

STAMP_LABELS = {
    "complet": ("COMPLET", "COMPLETE"),
    "en-cours": ("EN COURS", "IN PROGRESS"),
    "a-venir": ("À VENIR", "COMING"),
    "bloque": ("BLOQUÉ", "BLOCKED"),
    "non-prevu": ("NON PRÉVU", "NOT PLANNED"),
}


def load_json(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return json.load(fh)


def read_text(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


def json_route(body):
    text = body if isinstance(body, str) else json.dumps(body)
    return lambda r: r.fulfill(status=200, content_type="application/json", body=text)


def release(tag, date):
    return {"tag": tag, "date": date, "url": "https://github.com/MirabelleBenou/x/releases/tag/" + tag}


def versions(**extra):
    outils = {
        "dcs-squadron-ready-room": release("RR-V9.0.0", "2026-12-10T16:41:33Z"),
        "dcs-mission-plan": release("MP-V9.0.0", "2026-12-10T05:00:00Z"),
        "dcs-mission-map": release("MM-V9.0.0", "2026-12-08T06:53:26Z"),
        "dcs-mission-tools": release("MT-V9.0.0", "2026-12-05T05:51:40Z"),
    }
    outils.update(extra)
    return {"maj": "2026-12-11T00:00:00Z", "outils": outils}


def annonce(date, nom, texte, lien=None):
    a = {"date": date, "nom": {"fr": nom + " FR", "en": nom + " EN"}, "texte": {"fr": texte + " FR", "en": texte + " EN"}}
    if lien is not None:
        a["lien"] = lien
    return a


def routes(vers=None, ann=None):
    r = {}
    if vers is not None:
        r["**/data/versions.json"] = json_route(vers)
    if ann is not None:
        r["**/data/annonces.json"] = json_route(ann)
    return r


def rows(page):
    return page.eval_on_selector_all("#news .row", "els => els.map(e => e.innerText.replace(/\\s+/g, ' ').trim())")


class NewsTest(PageBase):
    def test_shipped_mp_mm_announcement_groups_its_releases(self):
        # les annonces jusqu'au 13 decembre, telles qu'elles etaient (une annonce plus recente passe au-dessus)
        data = [a for a in load_json("data", "annonces.json")["annonces"] if a["date"] <= "2026-12-13"]
        mm = data[0]
        self.assertEqual(mm["date"], "2026-12-13")
        self.assertEqual(mm["remplace"], ["MP-V2.4.0", "MM-V1.2.0"])
        self.assertEqual(mm["lien"], "https://github.com/MirabelleBenou/dcs-mission-plan/releases/tag/MP-V2.4.0")
        self.assertNotIn("suite", mm)
        # le lendemain, l'action ajoute les deux releases du 13 : elles ne font pas de ligne a part
        vers = versions(**{
            "dcs-mission-plan": release("MP-V2.4.0", "2026-12-13T16:00:00Z"),
            "dcs-mission-map": release("MM-V1.2.0", "2026-12-13T16:30:00Z")})
        for lang in ("fr", "en"):
            page = self.open(lang, routes=routes(vers, {"annonces": data}))
            r = rows(page)
            self.assertIn(mm["nom"][lang], r[0])
            self.assertIn(mm["texte"][lang], r[0])
            self.assertFalse(any("MP-V2.4.0" in x or "MM-V1.2.0" in x for x in r))
            self.assertEqual(page.locator("#news .row").first.locator(".l2").count(), 0)
            flash = " ".join(page.inner_text("#nf-text").split())
            self.assertIn(mm["nom"][lang], flash)
            self.assertNotIn("MP-V2.4.0", flash)
            # le tableau des versions, lui, montre toujours les deux releases
            self.assertIn("MP-V2.4.0", page.inner_text("body"))
            self.assertIn("MM-V1.2.0", page.inner_text("body"))
            self.assertEqual(self.errors, [])

    def test_replaced_releases_only_by_a_valid_announcement(self):
        vers = versions()
        good = annonce("2026-12-11", "Grouped", "both")
        good["remplace"] = ["MP-V9.0.0", "RR-V9.0.0", 7, ""]
        page = self.open("en", routes=routes(vers, {"annonces": [good]}))
        r = rows(page)
        self.assertFalse(any("MP-V9.0.0" in x or "RR-V9.0.0" in x for x in r))
        self.assertTrue(any("MM-V9.0.0" in x for x in r))
        self.assertEqual(self.errors, [])
        # une annonce invalide (sans date) ne cache rien
        bad = {"nom": {"en": "No date"}, "remplace": ["MP-V9.0.0"]}
        page = self.open("en", routes=routes(vers, {"annonces": [bad]}))
        self.assertTrue(any("MP-V9.0.0" in x for x in rows(page)))
        # remplace qui n'est pas une liste : ignore
        odd = annonce("2026-12-11", "Odd", "x")
        odd["remplace"] = "MP-V9.0.0"
        page = self.open("en", routes=routes(vers, {"annonces": [odd]}))
        self.assertTrue(any("MP-V9.0.0" in x for x in rows(page)))
        self.assertEqual(self.errors, [])

    def test_shipped_rr_v2_announcement_groups_its_releases(self):
        # les annonces jusqu'au 20 decembre : trois lignes seulement, des annonces plus recentes la pousseraient dehors
        data = [a for a in load_json("data", "annonces.json")["annonces"] if a["date"] <= "2026-12-20"]
        rr = next(a for a in data if "RR-V2.0.0" in a.get("remplace", []))
        self.assertEqual(rr["date"], "2026-12-20")
        self.assertEqual(rr["remplace"], ["RR-V2.0.0", "RR-V2.0.1"])
        self.assertEqual(rr["lien"], "https://github.com/MirabelleBenou/dcs-squadron-ready-room/releases/tag/RR-V2.0.0")
        vers = versions(**{
            "dcs-squadron-ready-room": release("RR-V2.0.1", "2026-12-20T18:06:03Z")})
        for lang in ("fr", "en"):
            page = self.open(lang, routes=routes(vers, {"annonces": data}))
            r = rows(page)
            self.assertEqual(sum(rr["nom"][lang] in x and rr["texte"][lang] in x for x in r), 1)
            self.assertFalse(any("RR-V2.0" in x for x in r))

    def test_shipped_announcements_charts_then_syria(self):
        jusqu_au_13 = [a for a in load_json("data", "annonces.json")["annonces"] if a["date"] <= "2026-12-13"]
        data = jusqu_au_13[1:]
        self.assertEqual(len(data), 2)
        self.assertEqual(data[1], {
            "date": "2026-12-12",
            "nom": {"fr": "Cartes F10", "en": "F10 maps"},
            "texte": {"fr": "Syria : tuiles Alt et Sat complètes", "en": "Syria: Alt and Sat tiles complete"},
            "lien": "#theatres"})
        ch = data[0]
        self.assertEqual(ch["date"], "2026-12-12")
        self.assertEqual(ch["nom"], {"fr": "Airfield Charts", "en": "Airfield Charts"})
        self.assertEqual(ch["lien"], "https://mirabellebenou.github.io/dcs-airfield-charts/")
        page = self.open("fr", routes=routes(versions(), {"annonces": jusqu_au_13}))
        first = page.locator("#news .row").nth(1)
        self.assertEqual(first.locator(".d").inner_text(), "12 déc. 2026")
        self.assertEqual(first.locator("strong").inner_text(), "Airfield Charts")
        self.assertIn(ch["texte"]["fr"], first.locator(".w").inner_text())
        # en bas, la suite sur sa propre ligne, sous le nom et le texte
        l2 = first.locator(".w .l2")
        self.assertEqual(l2.inner_text(), ch["suite"]["fr"])
        top = first.locator("strong").bounding_box()["y"]
        self.assertGreater(l2.bounding_box()["y"], top + 5)
        link = first.locator("a")
        self.assertEqual(link.inner_text(), "Voir")
        self.assertEqual(link.get_attribute("href"), ch["lien"])
        self.assertEqual(link.get_attribute("target"), "_blank")
        second = page.locator("#news .row").nth(2)
        self.assertEqual(second.locator("strong").inner_text(), "Cartes F10")
        self.assertEqual(second.locator(".l2").count(), 0)
        page.click("[data-set-lang=en]")
        first = page.locator("#news .row").nth(1)
        self.assertEqual(first.locator(".d").inner_text(), "12 Dec 2026")
        self.assertIn(ch["texte"]["en"], first.locator(".w").inner_text())
        self.assertEqual(first.locator(".l2").inner_text(), ch["suite"]["en"])
        self.assertEqual(first.locator("a").inner_text(), "See")
        # le bandeau du haut : une ligne, jamais la suite
        flash = " ".join(page.inner_text("#nf-text").split())
        self.assertNotIn(ch["suite"]["en"], flash)
        self.assertEqual(page.locator("#newsflash").get_attribute("href"), "#nouveautes")

    def test_second_line_bottom_only_and_optional(self):
        a = annonce("2026-12-11", "Two", "lines")
        a["suite"] = {"fr": "suite FR", "en": "more EN"}
        ann = {"annonces": [a, annonce("2026-12-11", "One", "line")]}
        for lang, txt in (("fr", "suite FR"), ("en", "more EN")):
            page = self.open(lang, routes=routes(versions(), ann))
            self.assertEqual(page.locator("#news .row").first.locator(".l2").inner_text(), txt)
            self.assertEqual(page.locator("#news .row").nth(1).locator(".l2").count(), 0)
            self.assertNotIn(txt, page.inner_text("#nf-text"))
            self.assertEqual(self.errors, [])
        # une langue absente prend l'autre ; une suite vide ne fait pas de ligne
        a["suite"] = {"en": "only EN"}
        page = self.open("fr", routes=routes(versions(), {"annonces": [a]}))
        self.assertEqual(page.locator("#news .row").first.locator(".l2").inner_text(), "only EN")
        a["suite"] = {"fr": "", "en": ""}
        page = self.open("en", routes=routes(versions(), {"annonces": [a]}))
        self.assertEqual(page.locator("#news .l2").count(), 0)
        # du texte, jamais du HTML
        a["suite"] = {"en": "<b>bold</b>"}
        page = self.open("en", routes=routes(versions(), {"annonces": [a]}))
        self.assertEqual(page.locator("#news .l2").inner_text(), "<b>bold</b>")
        self.assertEqual(page.locator("#news .l2 b").count(), 0)

    def test_merge_and_sort(self):
        ann = {"annonces": [
            annonce("2026-12-10", "Same", "day as release"),      # meme jour que deux releases : apres elles
            annonce("2026-12-11", "Newest", "announcement"),      # plus recente que toute release
            annonce("2026-12-09", "Between", "two releases"),
            annonce("2026-12-01", "Old", "dropped, only three rows"),
        ]}
        for lang, sfx in (("fr", "FR"), ("en", "EN")):
            page = self.open(lang, routes=routes(versions(), ann))
            r = rows(page)
            self.assertEqual(len(r), 3)
            self.assertIn("Newest " + sfx, r[0])
            self.assertIn("RR-V9.0.0", r[1])   # release du 10 a 16:41, avant celle de 05:00 et avant l'annonce du 10
            self.assertIn("MP-V9.0.0", r[2])
            self.assertEqual(self.errors, [])
        # on elargit a cinq pour voir tout l'ordre : trois lignes seulement, donc on teste l'ordre par retrait
        ann2 = {"annonces": [annonce("2026-12-10", "Same", "day"), annonce("2026-12-09", "Between", "x")]}
        page = self.open("en", routes=routes(versions(**{
            "dcs-mission-plan": release("MP-V9.0.0", "2026-12-10T05:00:00Z")}), ann=ann2))
        r = rows(page)
        self.assertIn("RR-V9.0.0", r[0])
        self.assertIn("MP-V9.0.0", r[1])
        self.assertIn("Same EN", r[2])  # a egalite de jour, la release passe avant

    def test_announcement_order_within_a_day_is_file_order(self):
        ann = {"annonces": [annonce("2026-12-20", "First", "a"), annonce("2026-12-20", "Second", "b"), annonce("2026-12-21", "Top", "c")]}
        page = self.open("en", routes=routes(versions(), ann))
        r = rows(page)
        self.assertEqual([("Top" in r[0]), ("First" in r[1]), ("Second" in r[2])], [True, True, True])

    def test_flash_on_newest_announcement(self):
        ann = {"annonces": [annonce("2026-12-11", "Flash", "text")]}
        page = self.open("en", routes=routes(versions(), ann))
        self.assertTrue(page.locator("#newsflash").is_visible())
        flash = " ".join(page.inner_text("#nf-text").split())
        self.assertIn("Flash EN", flash)
        self.assertIn("text EN", flash)
        self.assertIn("11 Dec", flash)

    def test_flash_stays_on_release_when_announcement_is_older(self):
        ann = {"annonces": [annonce("2026-12-01", "Older", "text")]}
        page = self.open("en", routes=routes(versions(), ann))
        flash = " ".join(page.inner_text("#nf-text").split())
        self.assertIn("Ready Room RR-V9.0.0", flash)
        self.assertNotIn("Older", flash)

    def test_flash_announcement_only(self):
        # releases absentes : l'annonce seule suffit au bandeau
        page = self.open("fr", routes={"**/data/versions.json": lambda r: r.fulfill(status=404, body="x")})
        self.assertTrue(page.locator("#newsflash").is_visible())
        shipped = len(load_json("data", "annonces.json")["annonces"])
        self.assertEqual(page.locator("#news .row").count(), min(3, shipped))
        self.assertFalse(page.locator("#news-empty").is_visible())

    def test_missing_empty_or_broken_announcements_change_nothing(self):
        cases = {
            "404": lambda r: r.fulfill(status=404, body="not found"),
            "vide": json_route({"annonces": []}),
            "objet vide": json_route({}),
            "texte": json_route("{not json"),
            "null": json_route("null"),
            "liste": json_route([1, 2]),
            "annonces pas une liste": json_route({"annonces": "oui"}),
            "annonces objet": json_route({"annonces": {"date": "2026-12-12"}}),
            "entrees fausses": json_route({"annonces": [None, 3, "x", [], {}, {"date": "2026-12-12"},
                                                        {"date": "hier", "nom": "a", "texte": "b"},
                                                        {"date": "2026-12-12T10:00:00Z", "nom": "a", "texte": "b"},
                                                        {"date": "2026-13-45", "nom": "a", "texte": "b"},
                                                        {"nom": "a", "texte": "b"}]}),
        }
        for name, handler in cases.items():
            for lang in ("fr", "en"):
                page = self.open(lang, routes={"**/data/annonces.json": handler})
                r = rows(page)
                self.assertEqual(len(r), 3, name)
                for t in r:
                    self.assertRegex(t, r"-V\d", name)
                body = page.inner_text("body")
                for bad in ("undefined", "null", "NaN"):
                    self.assertNotIn(bad, body, name)
                self.assertTrue(page.locator("#newsflash").is_visible(), name)
                self.assertEqual(self.errors, [], name)

    def test_nothing_at_all_keeps_the_empty_message(self):
        page = self.open("fr", routes={"**/data/versions.json": lambda r: r.fulfill(status=404, body="x"),
                                        "**/data/annonces.json": lambda r: r.fulfill(status=404, body="x")})
        self.assertEqual(page.locator("#news .row").count(), 0)
        self.assertTrue(page.locator("#news-empty").is_visible())
        self.assertFalse(page.locator("#newsflash").is_visible())

    def test_name_or_text_alone_and_language_fallback(self):
        ann = {"annonces": [
            {"date": "2026-12-12", "nom": "Seul", "texte": ""},
            {"date": "2026-12-12", "texte": {"fr": "Seulement FR"}},
        ]}
        page = self.open("en", routes=routes(versions(), ann))
        r = rows(page)
        self.assertIn("Seul", r[0])
        self.assertIn("Seulement FR", r[1])  # repli sur l'autre langue, comme le reste du site
        self.assertEqual(page.locator("#news .row a").first.get_attribute("href").startswith("https://github.com/"), True)

    def test_links_are_filtered(self):
        good = {
            "#theatres": ("#theatres", False),
            "#outil-mp": ("#outil-mp", False),
            "https://github.com/MirabelleBenou/dcs-mission-plan": ("https://github.com/MirabelleBenou/dcs-mission-plan", True),
            "https://mirabellebenou.github.io/dcs-mission-plan/": ("https://mirabellebenou.github.io/dcs-mission-plan/", True),
        }
        bad = ["javascript:alert(1)", "data:text/html,x", "http://github.com/x", "https://evil.example/", "//evil.example/x",
               "https://github.com.evil.example/x", "https://evil.example/https://github.com/", "https://user:pw@github.com/x",
               "https://github.com@evil.example/", "#", "#a b", "#a\"onclick=\"x", "theatres", "/theatres", "", 7, None, {"a": 1},
               "HTTPS://evil.example/", " https://github.com/x"]
        # trois lignes seulement : on teste les bonnes par groupes de trois, les mauvaises de meme
        goods = list(good.items())
        for start in (0, 3):
            chunk = goods[start:start + 3]
            a = {"annonces": [annonce("2026-12-%02d" % (20 + i), "G%d" % i, "t", k) for i, (k, _) in enumerate(chunk)]}
            page = self.open("en", routes=routes(versions(), a))
            links = page.locator("#news .row a")
            got = {}
            for i in range(links.count()):
                got[links.nth(i).get_attribute("href")] = (links.nth(i).get_attribute("target"), links.nth(i).get_attribute("rel"))
            for k, (href, ext) in chunk:
                self.assertIn(href, got, k)
                if ext:
                    self.assertEqual(got[href], ("_blank", "noopener"), k)
                else:
                    self.assertEqual(got[href][0], None, k)
        for i in range(0, len(bad), 3):
            chunk = bad[i:i + 3]
            a = {"annonces": [annonce("2026-12-%02d" % (20 + j), "B%d" % j, "t", lien) for j, lien in enumerate(chunk)]}
            page = self.open("en", routes=routes(versions(), a))
            # les trois annonces sont lues, aucune n'a de lien
            r = rows(page)
            self.assertEqual(len(r), 3)
            for j in range(len(chunk)):
                self.assertIn("B%d EN" % j, " ".join(r))
            self.assertEqual(page.locator("#news .row a", has_text="See").count(), 0, chunk)
            self.assertEqual(self.errors, [])

    def test_no_link_row_has_no_link(self):
        page = self.open("fr", routes=routes(versions(), {"annonces": [annonce("2026-12-12", "Sans", "lien")]}))
        self.assertEqual(page.locator("#news .row").first.locator("a").count(), 0)

    def test_text_is_not_html(self):
        ann = {"annonces": [{"date": "2026-12-12", "nom": "<b>x</b>", "texte": "<img src=x onerror=alert(1)>"}]}
        page = self.open("fr", routes=routes(versions(), ann))
        self.assertEqual(page.locator("#news .row img").count(), 0)
        self.assertIn("<img src=x", page.inner_text("#news"))
        self.assertEqual(self.errors, [])

    def test_news_layout_mobile(self):
        page = self.open("fr", width=390)
        sw, iw = page.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        self.assertLessEqual(sw, iw)


class StampTest(PageBase):
    def theatres(self, globals_):
        row = lambda nom, g: {"nom": {"fr": nom, "en": nom}, **({} if g is None else {"global": g}),
                              **{k: {"etat": "complet", "fr": "x", "en": "x"} for k in ("mpmm", "tuiles", "balises", "fond", "mg", "ac")}}
        return {"theatres": [row("T%d" % i, g) for i, g in enumerate(globals_)]}

    def stamps(self, page):
        return page.eval_on_selector_all("#theatres-body tr", "trs => trs.map(tr => { const s = tr.querySelector('th .stamp'); return s ? s.textContent : null; })")

    def test_shipped_values(self):
        expected = {"Syria": "complet", "Germany (Cold War)": "en-cours", "Caucasus": "en-cours", "Mariana Islands": "en-cours",
                    "Persian Gulf": "a-venir", "Afghanistan": "a-venir", "Sinaï": "a-venir", "Sinai": "a-venir", "South Atlantic": "a-venir",
                    "Nevada": "a-venir", "Normandy": "a-venir", "Kola": "bloque", "The Channel": "bloque", "Iraq": "non-prevu",
                    "Mariana Islands WWII": "non-prevu"}
        data = load_json("data", "theatres.json")["theatres"]
        self.assertEqual({t["nom"]["en"]: t["global"] for t in data}, {k: v for k, v in expected.items() if k != "Sinaï"})
        for lang, idx in (("fr", 0), ("en", 1)):
            page = self.open(lang)
            n = page.locator("#theatres-body tr").count()
            self.assertEqual(n, 14)
            for i in range(n):
                tr = page.locator("#theatres-body tr").nth(i)
                name = tr.locator("th .tn").inner_text()
                g = expected[name]
                self.assertEqual(tr.locator("th .stamp").count(), 1, name)
                self.assertEqual(tr.locator("th .stamp").inner_text(), STAMP_LABELS[g][idx], name)
                self.assertEqual(tr.locator("th .stamp-" + g).count(), 1, name)
            self.assertEqual(self.errors, [])

    def test_all_five_labels_both_languages_and_toggle(self):
        t = self.theatres(list(STAMP_LABELS))
        page = self.open("fr", routes={"**/data/theatres.json": json_route(t)})
        self.assertEqual(self.stamps(page), [v[0] for v in STAMP_LABELS.values()])
        page.click("[data-set-lang=en]")
        self.assertEqual(self.stamps(page), [v[1] for v in STAMP_LABELS.values()])
        page.click("[data-set-lang=fr]")
        self.assertEqual(self.stamps(page), [v[0] for v in STAMP_LABELS.values()])

    def test_absent_or_unknown_value_gives_no_stamp(self):
        bad = [None, "inconnu", "", "COMPLET", "Complet", 3, None, ["complet"], {"a": 1}, "constructor", "__proto__", "toString", "hasOwnProperty"]
        t = self.theatres(bad + ["complet"])
        # une valeur non chaine : le champ est ecrit tel quel
        t["theatres"][5]["global"] = 3
        page = self.open("fr", routes={"**/data/theatres.json": json_route(t)})
        got = self.stamps(page)
        self.assertEqual(got[:-1], [None] * len(bad))
        self.assertEqual(got[-1], "COMPLET")
        # la ligne sans tampon reste complete
        self.assertEqual(page.locator("#theatres-body tr").first.locator("td").count(), 6)
        self.assertEqual(self.errors, [])

    def test_legend(self):
        page = self.open("fr")
        leg = page.locator("#stamp-legend")
        self.assertTrue(leg.is_visible())
        self.assertEqual(leg.locator(".stamp").all_inner_texts(), ["COMPLET", "EN COURS", "À VENIR"])
        page.click("[data-set-lang=en]")
        self.assertEqual(leg.locator(".stamp").all_inner_texts(), ["COMPLETE", "IN PROGRESS", "COMING"])
        # pas de tampon dans le tableau : pas de legende
        page = self.open("fr", routes={"**/data/theatres.json": json_route(self.theatres([None, "inconnu"]))})
        self.assertFalse(page.locator("#stamp-legend").is_visible())

    def test_name_cell_still_a_row_header_with_the_name(self):
        page = self.open("en")
        th = page.locator("#theatres-body tr").first.locator("th")
        self.assertEqual(th.get_attribute("scope"), "row")
        self.assertEqual(th.locator(".tn").inner_text(), "Syria")

    @staticmethod
    def lum(rgb):
        def f(c):
            c /= 255
            return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
        return 0.2126 * f(rgb[0]) + 0.7152 * f(rgb[1]) + 0.0722 * f(rgb[2])

    def ratio(self, a, b):
        la, lb = sorted([self.lum(a), self.lum(b)], reverse=True)
        return (la + 0.05) / (lb + 0.05)

    def test_contrast_aa(self):
        # couleurs calculees dans le navigateur ; fonds : le tableau (blanc) et le fond de la section (--bg)
        page = self.open("fr", routes={"**/data/theatres.json": json_route(self.theatres(list(STAMP_LABELS)))})
        colors = page.eval_on_selector_all("#theatres-body th .stamp", "els => els.map(e => getComputedStyle(e).color)")
        self.assertEqual(len(colors), 5)
        bgs = {"tableau": (255, 255, 255)}
        bg = page.evaluate("getComputedStyle(document.querySelector('#theatres')).backgroundColor")
        bgs["site"] = tuple(int(x) for x in re.findall(r"\d+", bg)[:3])
        self.assertEqual(bgs["site"], (0xEE, 0xF1, 0xF5))
        table_bg = page.evaluate("getComputedStyle(document.querySelector('.tablewrap')).backgroundColor")
        self.assertEqual(tuple(int(x) for x in re.findall(r"\d+", table_bg)[:3]), (255, 255, 255))
        # le tampon n'a pas de fond propre
        self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('#theatres-body th .stamp')).backgroundColor"), "rgba(0, 0, 0, 0)")
        for g, c in zip(STAMP_LABELS, colors):
            rgb = tuple(int(x) for x in re.findall(r"\d+", c)[:3])
            for name, b in bgs.items():
                self.assertGreaterEqual(self.ratio(rgb, b), 4.5, "%s sur %s : %s" % (g, name, c))
        # la legende repose sur le fond de la section
        lc = page.eval_on_selector_all("#stamp-legend .stamp", "els => els.map(e => getComputedStyle(e).color)")
        self.assertEqual(len(lc), 3)

    def test_no_dark_theme_to_check(self):
        css = read_text("assets", "css", "site.css")
        self.assertNotIn("prefers-color-scheme", css)

    def test_stamp_fits_name_column_desktop_and_mobile(self):
        for width in (1280, 768, 390, 360):
            for lang in ("fr", "en"):
                page = self.open(lang, width=width)
                sw, iw = page.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
                self.assertLessEqual(sw, iw, "page %s %d" % (lang, width))
                # le tampon reste dans sa cellule
                bad = page.evaluate("""() => Array.from(document.querySelectorAll('#theatres-body th')).filter(th => {
                    const s = th.querySelector('.stamp'); if (!s) return false;
                    const a = th.getBoundingClientRect(), b = s.getBoundingClientRect();
                    return b.right > a.right + 0.5 || b.left < a.left - 0.5; }).map(th => th.textContent)""")
                self.assertEqual(bad, [], "%s %d" % (lang, width))
                # le tampon ne tient pas sur plusieurs lignes
                multi = page.evaluate("""() => Array.from(document.querySelectorAll('#theatres-body .stamp, #stamp-legend .stamp'))
                    .filter(s => s.getClientRects().length !== 1 || s.getBoundingClientRect().height > 24).length""")
                self.assertEqual(multi, 0, "%s %d" % (lang, width))
                # la colonne des noms ne mange pas le tableau
                w = page.evaluate("document.querySelector('#theatres-body th').getBoundingClientRect().width")
                tw = page.evaluate("document.querySelector('.t').getBoundingClientRect().width")
                self.assertLess(w, tw * 0.3, "%s %d" % (lang, width))
                # le defilement horizontal du tableau marche toujours sur petit ecran
                if width < 720:
                    sw2, cw2 = page.evaluate("(() => { const e = document.querySelector('.tablewrap'); return [e.scrollWidth, e.clientWidth]; })()")
                    self.assertGreater(sw2, cw2)
                    page.evaluate("document.querySelector('.tablewrap').scrollLeft = 10000")
                    self.assertGreater(page.evaluate("document.querySelector('.tablewrap').scrollLeft"), 0)
                # le tampon n'est pas tourne
                tr = page.evaluate("getComputedStyle(document.querySelector('#theatres-body .stamp')).transform")
                self.assertEqual(tr, "none")

    def test_widest_labels_on_the_narrowest_screen(self):
        names = ["Mariana Islands WWII", "Germany (Cold War)", "A very long theatre name indeed Islands"]
        t = self.theatres(["non-prevu", "en-cours", "bloque"])
        for row, n in zip(t["theatres"], names):
            row["nom"] = {"fr": n, "en": n}
        for lang in ("fr", "en"):
            page = self.open(lang, width=320, routes={"**/data/theatres.json": json_route(t)})
            sw, iw = page.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
            self.assertLessEqual(sw, iw)
            bad = page.evaluate("""() => Array.from(document.querySelectorAll('#theatres-body th')).filter(th => {
                const s = th.querySelector('.stamp'); const a = th.getBoundingClientRect(), b = s.getBoundingClientRect();
                return b.right > a.right + 0.5; }).length""")
            self.assertEqual(bad, 0)


class HandsOffTest(unittest.TestCase):
    """L'action des versions n'ecrit que data/versions.json."""

    def read(self, rel):
        return read_text(*rel.split("/"))

    def test_workflow_and_script_never_touch_hand_written_data(self):
        for rel in (".github/workflows/versions.yml", ".github/scripts/versions.py"):
            text = self.read(rel)
            self.assertNotIn("annonces", text, rel)
            self.assertNotIn("theatres", text, rel)
        wf = self.read(".github/workflows/versions.yml")
        self.assertEqual(re.findall(r"git add (.*)", wf), ["data/versions.json"])

    def test_script_leaves_other_files_alone(self):
        import importlib.util
        import tempfile
        spec = importlib.util.spec_from_file_location("versions", os.path.join(ROOT, ".github", "scripts", "versions.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as d:
            files = {"annonces.json": self.read("data/annonces.json"), "theatres.json": self.read("data/theatres.json")}
            for n, t in files.items():
                with open(os.path.join(d, n), "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(t)
            path = os.path.join(d, "versions.json")
            mod.update(path, lambda r: {"tag": "T-" + r, "date": "2026-12-01T00:00:00Z", "url": "https://github.com/x/y"})
            self.assertTrue(os.path.exists(path))
            for n, t in files.items():
                with open(os.path.join(d, n), encoding="utf-8") as fh:
                    self.assertEqual(fh.read(), t, n)


if __name__ == "__main__":
    unittest.main()
