import json
import os
import unittest

from .test_page import PageBase, ROOT

ROLES = ["mission-commander", "flight-leader", "pilote", "escadrille"]


def real_data():
    with open(os.path.join(ROOT, "data", "tutoriels.json"), encoding="utf-8") as fh:
        return json.load(fh)


def vid(key, role=None, num=None, fr=True, en=True):
    v = {"id": key, "titre": {"fr": "Titre " + key + " FR", "en": "Title " + key + " EN"},
         "outil": {"fr": "Outil", "en": "Tool"},
         "youtube": {"fr": ("idFR" + key.ljust(8, "x")) if fr else "", "en": ("idEN" + key.ljust(8, "x")) if en else ""}}
    if role is not None:
        v["role"] = role
    if num is not None:
        v["num"] = num
    return v


def route(videos, playlist="https://www.youtube.com/playlist?list=PLfake"):
    body = json.dumps({"playlist": playlist, "videos": videos})
    return {"**/data/tutoriels.json": lambda r: r.fulfill(status=200, content_type="application/json", body=body)}


def lum(rgb):
    def c(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * c(r) + 0.7152 * c(g) + 0.0722 * c(b)


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def parse_rgb(s):
    nums = s[s.index("(") + 1:s.index(")")].replace("/", " ").replace(",", " ").split()
    return tuple(int(float(n)) for n in nums[:3])


def visible_panels(page):
    return page.eval_on_selector_all("#videos [role=tabpanel]", "els => els.filter(e => !e.hidden).map(e => e.id)")


def selected(page):
    return page.eval_on_selector_all("#tabs [role=tab]", "els => els.filter(e => e.getAttribute('aria-selected') === 'true').map(e => e.id)")


class TutorialTabsTest(PageBase):
    def test_real_data_roles_and_numbers(self):
        videos = real_data()["videos"]
        by_id = {v["id"]: v for v in videos}
        self.assertEqual(by_id["presentation"]["role"], "presentation")
        self.assertNotIn("num", by_id["presentation"])
        for i, key in enumerate(k for k in by_id if k.startswith("tuto-") and k[5] in "123456"):
            self.assertEqual(by_id[key]["role"], "mission-commander")
            self.assertEqual(by_id[key]["num"], str(i + 1))
        self.assertEqual([(by_id[k]["role"], by_id[k]["num"]) for k in by_id if k.startswith("tuto-7") or k.startswith("tuto-8")],
                         [("flight-leader", "7"), ("flight-leader", "8 · 1"), ("flight-leader", "8 · 2")])
        for v in videos:
            self.assertIn(v["role"], ["presentation"] + ROLES, v["id"])

    def test_presentation_above_tabs_not_in_a_tab(self):
        page = self.open("fr")
        self.assertEqual(page.locator("#video-intro .video").count(), 2)      # le film, puis la presentation
        self.assertEqual(page.locator("#video-intro .vnum").count(), 0)
        self.assertEqual(page.locator("#tutotabs #video-intro").count(), 0)
        self.assertIn("présentation", page.inner_text("#video-intro"))
        self.assertEqual(page.locator("#videos .video").count(), 9)
        self.assertNotIn("présentation", page.locator("#videos").text_content())
        above = page.evaluate("document.getElementById('video-intro').getBoundingClientRect().bottom <= "
                              "document.getElementById('tabs').getBoundingClientRect().top")
        self.assertTrue(above)

    def test_aria_structure(self):
        page = self.open("fr")
        self.assertEqual(page.get_attribute("#tabs", "role"), "tablist")
        self.assertTrue(page.get_attribute("#tabs", "aria-label"))
        tabs = page.locator("#tabs [role=tab]")
        self.assertEqual(tabs.count(), 4)
        for i, key in enumerate(ROLES):
            t = tabs.nth(i)
            self.assertEqual(t.get_attribute("data-role"), key)
            panel = page.locator("#" + t.get_attribute("aria-controls"))
            self.assertEqual(panel.get_attribute("role"), "tabpanel")
            self.assertEqual(panel.get_attribute("aria-labelledby"), t.get_attribute("id"))
        self.assertEqual(page.locator("#tabs [aria-selected=true]").count(), 1)
        self.assertEqual(page.locator("#tabs [tabindex='0']").count(), 1)

    def test_labels_and_counts_real_data(self):
        page = self.open("fr")
        names = page.eval_on_selector_all("#tabs .tab-name", "els => els.map(e => e.textContent)")
        counts = page.eval_on_selector_all("#tabs .tab-count", "els => els.map(e => e.textContent)")
        self.assertEqual(names, ["Mission Commander", "Flight Leader", "Pilote", "Escadrille"])
        self.assertEqual(counts, ["6 vidéos", "3 vidéos", "à venir", "à venir"])
        page = self.open("en")
        names = page.eval_on_selector_all("#tabs .tab-name", "els => els.map(e => e.textContent)")
        counts = page.eval_on_selector_all("#tabs .tab-count", "els => els.map(e => e.textContent)")
        self.assertEqual(names, ["Mission Commander", "Flight Leader", "Pilot", "Squadron"])
        self.assertEqual(counts, ["6 videos", "3 videos", "coming", "coming"])

    def test_one_panel_visible_first_non_empty_selected(self):
        page = self.open("fr")
        self.assertEqual(visible_panels(page), ["panel-mission-commander"])
        self.assertEqual(selected(page), ["tab-mission-commander"])
        self.assertEqual(page.locator("#videos .video:visible").count(), 6)
        page.click("#tab-flight-leader")
        self.assertEqual(visible_panels(page), ["panel-flight-leader"])
        self.assertEqual(selected(page), ["tab-flight-leader"])
        self.assertEqual(page.locator("#videos .video:visible").count(), 3)
        # la premiere vide est sautee au chargement
        data = [vid("a", "flight-leader", "1"), vid("b", "pilote", "2")]
        page = self.open("fr", routes=route(data))
        self.assertEqual(selected(page), ["tab-flight-leader"])
        data = [vid("a", "escadrille", "1")]
        page = self.open("fr", routes=route(data))
        self.assertEqual(selected(page), ["tab-escadrille"])
        self.assertEqual(visible_panels(page), ["panel-escadrille"])

    def test_singular_count(self):
        page = self.open("fr", routes=route([vid("a", "pilote", "1"), vid("b", "escadrille", "1", fr=False)]))
        counts = page.eval_on_selector_all("#tabs .tab-count", "els => els.map(e => e.textContent)")
        # sans identifiant FR, l'entree retombe sur l'identifiant EN (comme avant) : elle compte
        self.assertEqual(counts, ["à venir", "à venir", "1 vidéo", "1 vidéo"])
        page = self.open("en", routes=route([vid("a", "pilote", "1")]))
        self.assertEqual(page.locator("#tab-pilote .tab-count").text_content(), "1 video")

    def test_count_follows_language(self):
        page = self.open("fr", routes=route([vid("a", "pilote", "1", fr=False, en=False), vid("b", "pilote", "2")]))
        self.assertEqual(page.locator("#tab-pilote .tab-count").text_content(), "1 vidéo")

    def test_empty_tab_clickable_with_message(self):
        page = self.open("fr")
        page.click("#tab-pilote")
        self.assertEqual(visible_panels(page), ["panel-pilote"])
        self.assertEqual(page.locator("#videos .video:visible").count(), 0)
        self.assertIn("Les tutoriels de ce rôle arrivent.", page.inner_text("#panel-pilote"))
        page.click("[data-set-lang=en]")
        self.assertEqual(visible_panels(page), ["panel-pilote"])
        self.assertIn("Tutorials for this role are on their way.", page.inner_text("#panel-pilote"))
        page.click("#tab-escadrille")
        self.assertIn("Tutorials for this role are on their way.", page.inner_text("#panel-escadrille"))
        self.assertEqual(self.errors, [])

    def test_number_on_card(self):
        page = self.open("fr")
        page.click("#tab-flight-leader")
        nums = page.eval_on_selector_all("#panel-flight-leader .vnum", "els => els.map(e => e.textContent)")
        self.assertEqual(nums, ["Tutoriel 7", "Tutoriel 8 · 1", "Tutoriel 8 · 2"])
        nums = page.eval_on_selector_all("#panel-mission-commander .vnum", "els => els.map(e => e.textContent)")
        self.assertEqual(nums, ["Tutoriel %d" % i for i in range(1, 7)])
        page.click("[data-set-lang=en]")
        nums = page.eval_on_selector_all("#panel-flight-leader .vnum", "els => els.map(e => e.textContent)")
        self.assertEqual(nums, ["Tutorial 7", "Tutorial 8 · 1", "Tutorial 8 · 2"])
        # le numero est un cadre en petites capitales, comme le tampon des theatres
        style = page.eval_on_selector("#panel-flight-leader .vnum", "e => { const s = getComputedStyle(e); return [s.fontFamily, s.fontSize, s.textTransform, s.borderTopWidth, s.borderTopStyle]; }")
        self.assertIn("Oswald", style[0])
        self.assertEqual(style[1:], ["11px", "uppercase", "1px", "solid"])

    def test_no_number_when_num_absent_or_bad(self):
        data = [vid("a", "pilote"), vid("b", "pilote", ""), vid("c", "pilote", 4), vid("d", "pilote", "x" * 40), vid("e", "pilote", "9")]
        page = self.open("fr", routes=route(data))
        self.assertEqual(page.locator("#panel-pilote .video").count(), 5)
        nums = page.eval_on_selector_all("#panel-pilote .vnum", "els => els.map(e => e.textContent)")
        self.assertEqual(nums, ["Tutoriel 9"])
        self.assertEqual(self.errors, [])

    def test_unknown_or_missing_role_shown_nowhere(self):
        data = [vid("a", None, "1"), vid("b", "inconnu", "2"), vid("c", 7, "3"), vid("d", "Pilote", "4"),
                vid("e", "constructor", "5"), vid("f", "pilote", "6")]
        page = self.open("fr", routes=route(data))
        self.assertEqual(page.locator("#videos .video").count(), 1)
        self.assertEqual(page.locator("#video-intro .video").count(), 0)
        self.assertNotIn("Titre a", page.locator("#tutoriels").text_content())
        self.assertEqual(selected(page), ["tab-pilote"])
        self.assertEqual(self.errors, [])
        # que des roles inconnus : la phrase d'attente, pas d'onglets
        page = self.open("fr", routes=route([vid("a", "inconnu", "1"), vid("b", None)]))
        self.assertTrue(page.locator("#videos-empty").is_visible())
        self.assertFalse(page.locator("#tabs").is_visible())
        self.assertEqual(self.errors, [])

    def test_only_presentation(self):
        page = self.open("fr", routes=route([vid("a", "presentation")]))
        self.assertEqual(page.locator("#video-intro .video").count(), 1)
        self.assertFalse(page.locator("#videos-empty").is_visible())
        self.assertEqual(page.locator("#tabs [role=tab]").count(), 4)
        self.assertEqual(selected(page), ["tab-mission-commander"])
        self.assertIn("Les tutoriels de ce rôle arrivent.", page.inner_text("#panel-mission-commander"))

    def test_data_missing_or_broken(self):
        for body in ("not json", "{}", '{"videos": 3}', '{"videos": [null, 4, "x", {}]}'):
            routes = {"**/data/tutoriels.json": (lambda b: lambda r: r.fulfill(status=200, content_type="application/json", body=b))(body)}
            page = self.open("fr", routes=routes)
            self.assertEqual(page.locator("#videos .video").count(), 0, body)
            self.assertTrue(page.locator("#videos-empty").is_visible(), body)
            self.assertEqual(self.errors, [], body)
        page = self.open("fr", routes={"**/data/tutoriels.json": lambda r: r.fulfill(status=404, body="")})
        self.assertTrue(page.locator("#videos-empty").is_visible())

    def test_keyboard(self):
        page = self.open("fr")
        page.focus("#tab-mission-commander")
        page.keyboard.press("ArrowRight")
        self.assertEqual(selected(page), ["tab-flight-leader"])
        self.assertEqual(page.evaluate("document.activeElement.id"), "tab-flight-leader")
        self.assertEqual(visible_panels(page), ["panel-flight-leader"])
        page.keyboard.press("ArrowRight")
        page.keyboard.press("ArrowRight")
        self.assertEqual(selected(page), ["tab-escadrille"])
        page.keyboard.press("ArrowRight")
        self.assertEqual(selected(page), ["tab-mission-commander"])
        page.keyboard.press("ArrowLeft")
        self.assertEqual(selected(page), ["tab-escadrille"])
        page.keyboard.press("Home")
        self.assertEqual(selected(page), ["tab-mission-commander"])
        self.assertEqual(page.evaluate("document.activeElement.id"), "tab-mission-commander")
        page.keyboard.press("End")
        self.assertEqual(selected(page), ["tab-escadrille"])
        self.assertEqual(visible_panels(page), ["panel-escadrille"])
        # Tab sort de la liste d'onglets : un seul onglet est dans l'ordre de tabulation
        self.assertEqual(page.locator("#tabs [tabindex='0']").count(), 1)
        self.assertEqual(self.errors, [])

    def test_language_switch_keeps_tab(self):
        page = self.open("fr")
        page.click("#tab-flight-leader")
        page.click("[data-set-lang=en]")
        self.assertEqual(selected(page), ["tab-flight-leader"])
        self.assertEqual(visible_panels(page), ["panel-flight-leader"])
        self.assertIn("Tutorial 7", page.locator("#panel-flight-leader").text_content())
        page.click("[data-set-lang=fr]")
        self.assertEqual(selected(page), ["tab-flight-leader"])
        self.assertIn("Tutoriel 7", page.locator("#panel-flight-leader").text_content())

    def test_playlist_below_tabs_unchanged(self):
        page = self.open("fr")
        self.assertEqual(page.locator("#playlist a").get_attribute("href"), real_data()["playlist"])
        self.assertEqual(page.locator("#playlist").count(), 1)
        below = page.evaluate("document.getElementById('playlist').getBoundingClientRect().top >= "
                              "document.getElementById('tutotabs').getBoundingClientRect().bottom")
        self.assertTrue(below)
        self.assertEqual(page.locator('#nav a[href="#tutoriels"]').count(), 1)

    def test_mobile_tabs_fit(self):
        for lang in ("fr", "en"):
            for width in (360, 390):
                page = self.open(lang, width=width)
                sw, iw = page.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
                self.assertLessEqual(sw, iw, "%s %d" % (lang, width))
                boxes = page.eval_on_selector_all("#tabs .tab", "els => els.map(e => { const r = e.getBoundingClientRect(); return [r.left, r.right, r.top, r.bottom, e.scrollWidth, e.clientWidth]; })")
                for b in boxes:
                    self.assertGreaterEqual(b[0], 0)
                    self.assertLessEqual(b[1], iw)
                    self.assertLessEqual(b[4], b[5], "texte coupe")
                # deux lignes de deux onglets
                self.assertEqual(len({round(b[2]) for b in boxes}), 2, "%s %d" % (lang, width))
                page.click("#tab-flight-leader")
                sw, iw = page.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
                self.assertLessEqual(sw, iw)

    def test_contrast_aa(self):
        page = self.open("fr")
        js = """(sel) => { const e = document.querySelector(sel); const s = getComputedStyle(e); return [s.color, s.backgroundColor, s.outlineColor, s.outlineWidth]; }"""
        # onglet inactif : texte et compte sur le fond de l'onglet
        inactive = page.evaluate(js, "#tab-flight-leader")
        inactive_count = page.evaluate(js, "#tab-flight-leader .tab-count")
        active = page.evaluate(js, "#tab-mission-commander")
        active_count = page.evaluate(js, "#tab-mission-commander .tab-count")
        bg_in, bg_act = parse_rgb(inactive[1]), parse_rgb(active[1])
        self.assertGreaterEqual(ratio(parse_rgb(inactive[0]), bg_in), 4.5)
        self.assertGreaterEqual(ratio(parse_rgb(inactive_count[0]), bg_in), 4.5)
        self.assertGreaterEqual(ratio(parse_rgb(active[0]), bg_act), 4.5)
        self.assertGreaterEqual(ratio(parse_rgb(active_count[0]), bg_act), 4.5)
        # le numero sur le fond blanc de la carte et de la section
        page.click("#tab-flight-leader")
        num = page.evaluate(js, "#panel-flight-leader .vnum")
        self.assertGreaterEqual(ratio(parse_rgb(num[0]), (255, 255, 255)), 4.5)
        # focus : anneau d'au moins 3:1 sur le fond blanc de la section, pour un onglet actif comme inactif
        page.focus("#tab-flight-leader")
        foc = page.evaluate(js, "#tab-flight-leader")
        self.assertEqual(foc[3], "3px")
        self.assertGreaterEqual(ratio(parse_rgb(foc[2]), (255, 255, 255)), 3.0)
        page.focus("#tab-mission-commander")
        page.keyboard.press("ArrowRight")
        self.assertEqual(selected(page), ["tab-flight-leader"])
        self.assertEqual(page.evaluate("document.activeElement.id"), "tab-flight-leader")
        self.assertEqual(visible_panels(page), ["panel-flight-leader"])
        page.keyboard.press("ArrowRight")
        page.keyboard.press("ArrowRight")
        self.assertEqual(selected(page), ["tab-escadrille"])
        page.keyboard.press("ArrowRight")
        self.assertEqual(selected(page), ["tab-mission-commander"])
        page.keyboard.press("ArrowLeft")
        self.assertEqual(selected(page), ["tab-escadrille"])
        page.keyboard.press("Home")
        self.assertEqual(selected(page), ["tab-mission-commander"])
        self.assertEqual(page.evaluate("document.activeElement.id"), "tab-mission-commander")
        page.keyboard.press("End")
        self.assertEqual(selected(page), ["tab-escadrille"])
        self.assertEqual(visible_panels(page), ["panel-escadrille"])
        # Tab sort de la liste d'onglets : un seul onglet est dans l'ordre de tabulation
        self.assertEqual(page.locator("#tabs [tabindex='0']").count(), 1)
        self.assertEqual(self.errors, [])

    def test_language_switch_keeps_tab(self):
        page = self.open("fr")
        page.click("#tab-flight-leader")
        page.click("[data-set-lang=en]")
        self.assertEqual(selected(page), ["tab-flight-leader"])
        self.assertEqual(visible_panels(page), ["panel-flight-leader"])
        self.assertIn("Tutorial 7", page.locator("#panel-flight-leader").text_content())
        page.click("[data-set-lang=fr]")
        self.assertEqual(selected(page), ["tab-flight-leader"])
        self.assertIn("Tutoriel 7", page.locator("#panel-flight-leader").text_content())

    def test_playlist_below_tabs_unchanged(self):
        page = self.open("fr")
        self.assertEqual(page.locator("#playlist a").get_attribute("href"), real_data()["playlist"])
        self.assertEqual(page.locator("#playlist").count(), 1)
        below = page.evaluate("document.getElementById('playlist').getBoundingClientRect().top >= "
                              "document.getElementById('tutotabs').getBoundingClientRect().bottom")
        self.assertTrue(below)
        self.assertEqual(page.locator('#nav a[href="#tutoriels"]').count(), 1)

    def test_mobile_tabs_fit(self):
        for lang in ("fr", "en"):
            for width in (360, 390):
                page = self.open(lang, width=width)
                sw, iw = page.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
                self.assertLessEqual(sw, iw, "%s %d" % (lang, width))
                boxes = page.eval_on_selector_all("#tabs .tab", "els => els.map(e => { const r = e.getBoundingClientRect(); return [r.left, r.right, r.top, r.bottom, e.scrollWidth, e.clientWidth]; })")
                for b in boxes:
                    self.assertGreaterEqual(b[0], 0)
                    self.assertLessEqual(b[1], iw)
                    self.assertLessEqual(b[4], b[5], "texte coupe")
                # deux lignes de deux onglets
                self.assertEqual(len({round(b[2]) for b in boxes}), 2, "%s %d" % (lang, width))
                page.click("#tab-flight-leader")
                sw, iw = page.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
                self.assertLessEqual(sw, iw)

    def test_contrast_aa(self):
        page = self.open("fr")
        js = """(sel) => { const e = document.querySelector(sel); const s = getComputedStyle(e); return [s.color, s.backgroundColor, s.outlineColor, s.outlineWidth]; }"""
        # onglet inactif : texte et compte sur le fond de l'onglet
        inactive = page.evaluate(js, "#tab-flight-leader")
        inactive_count = page.evaluate(js, "#tab-flight-leader .tab-count")
        active = page.evaluate(js, "#tab-mission-commander")
        active_count = page.evaluate(js, "#tab-mission-commander .tab-count")
        bg_in, bg_act = parse_rgb(inactive[1]), parse_rgb(active[1])
        self.assertGreaterEqual(ratio(parse_rgb(inactive[0]), bg_in), 4.5)
        self.assertGreaterEqual(ratio(parse_rgb(inactive_count[0]), bg_in), 4.5)
        self.assertGreaterEqual(ratio(parse_rgb(active[0]), bg_act), 4.5)
        self.assertGreaterEqual(ratio(parse_rgb(active_count[0]), bg_act), 4.5)
        # le numero sur le fond blanc de la carte et de la section
        page.click("#tab-flight-leader")
        num = page.evaluate(js, "#panel-flight-leader .vnum")
        self.assertGreaterEqual(ratio(parse_rgb(num[0]), (255, 255, 255)), 4.5)
        # focus : anneau d'au moins 3:1 sur le fond blanc de la section, pour un onglet actif comme inactif
        for tab in ("#tab-flight-leader", "#tab-pilote"):
            page.focus(tab)
            page.keyboard.press("Shift+Tab")
            page.keyboard.press("Tab")
            foc = page.evaluate(js, tab)
            self.assertEqual(page.evaluate("document.activeElement.matches('%s')" % tab), tab == "#tab-flight-leader")
            if tab == "#tab-flight-leader":
                self.assertEqual(foc[3], "3px")
                self.assertGreaterEqual(ratio(parse_rgb(foc[2]), (255, 255, 255)), 3.0)
        page.focus("#tab-mission-commander")
        foc = page.evaluate(js, "#tab-mission-commander")
        self.assertEqual(foc[3], "3px")
        self.assertGreaterEqual(ratio(parse_rgb(foc[2]), (255, 255, 255)), 3.0)


if __name__ == "__main__":
    unittest.main()
