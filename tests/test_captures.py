"""The "In pictures" section: data/captures.json, its tabs, the full-screen view, the card links, the header.

Nothing here fixes a number of pictures or a text of the data file: both are read from it.
Two viewport widths only: the two sides of the menu breakpoint.
"""
import json
import os
import unittest
from urllib.parse import urlparse

from .test_page import PageBase, ROOT

WIDE, NARROW = 1340, 1339
MAX_BYTES = 250 * 1000
OPEN_PANEL = "#gpanels > [role=tabpanel]:not([hidden])"


def real_tools():
    with open(os.path.join(ROOT, "data", "captures.json"), encoding="utf-8") as fh:
        return json.load(fh)["outils"]


def paths(tool, lang):
    return {im["src"].get(lang, im["src"]["fr"]) for im in tool["images"]}


def body(data):
    text = data if isinstance(data, str) else json.dumps(data)
    return {"**/data/captures.json": lambda r: r.fulfill(status=200, content_type="application/json", body=text)}


def selected(page):
    return page.eval_on_selector_all("#gtabs [role=tab][aria-selected=true]", "els => els.map(e => e.id)")


def shown(page):
    return page.eval_on_selector_all("#gpanels > [role=tabpanel]:not([hidden])", "els => els.map(e => e.id)")


class CapturesTest(PageBase):
    def spy(self):
        """The pictures asked from the network, in order, and the route that records them."""
        asked = []

        def note(route):
            asked.append(urlparse(route.request.url).path.lstrip("/"))
            route.continue_()
        return asked, {"**/assets/captures/**": note}

    def loaded(self, page):
        page.wait_for_function("s => [...document.querySelectorAll(s + ' img')].every(i => i.getAttribute('src') && i.complete)",
                               arg=OPEN_PANEL)

    def test_real_data(self):
        tools = real_tools()
        self.assertTrue(tools)
        page = self.open("fr", width=WIDE)
        wanted = {}
        for tool in tools:
            self.assertEqual(page.locator("#outil-" + tool["id"]).count(), 1, tool["id"])
            self.assertTrue(tool["images"], tool["id"])
            for im in tool["images"]:
                for key in ("titre", "texte"):
                    for lang in ("fr", "en"):
                        self.assertTrue(im[key][lang].strip(), (tool["id"], key, lang))
                for src in im["src"].values():
                    self.assertTrue(src.startswith("assets/captures/"), src)
                    self.assertTrue(os.path.isfile(os.path.join(ROOT, src)), src)
                    wanted[src] = [im["w"], im["h"]]
        for base, _, names in os.walk(os.path.join(ROOT, "assets", "captures")):
            for name in names:
                self.assertLessEqual(os.path.getsize(os.path.join(base, name)), MAX_BYTES, name)
        sizes = page.evaluate("""list => Promise.all(list.map(src => new Promise(done => {
            const i = new Image();
            i.onload = () => done([src, [i.naturalWidth, i.naturalHeight]]);
            i.onerror = () => done([src, null]);
            i.src = src;
        })))""", list(wanted))
        self.assertEqual(dict(sizes), wanted)
        # every entry of the file is shown, none is dropped as incomplete
        for tool in tools:
            page.click("#gtab-" + tool["id"])
            self.assertEqual(page.locator(OPEN_PANEL + " figure").count(), len(tool["images"]), tool["id"])
        self.assertEqual(self.errors, [])

    def test_closed_tab_asks_no_picture(self):
        tools = real_tools()
        asked, routes = self.spy()
        page = self.open("fr", width=WIDE, routes=routes)
        # the section is far below: nothing yet, not even for the first tab
        self.assertEqual(asked, [])
        page.locator("#gtabs").scroll_into_view_if_needed()
        self.loaded(page)
        self.assertEqual(set(asked), paths(tools[0], "fr"))
        self.assertEqual(set(page.eval_on_selector_all(OPEN_PANEL + " img", "els => els.map(e => e.loading)")), {"lazy"})
        del asked[:]
        page.click("#gtab-" + tools[1]["id"])
        self.loaded(page)
        self.assertEqual(set(asked), paths(tools[1], "fr"))
        del asked[:]
        page.click("[data-set-lang=en]")
        self.loaded(page)
        self.assertTrue(set(asked) <= paths(tools[1], "en"), asked)

    def test_tabs_keyboard(self):
        ids = ["gtab-" + t["id"] for t in real_tools()]
        page = self.open("fr", width=WIDE)
        page.focus("#" + ids[0])
        for key, i in (("ArrowRight", 1), ("ArrowLeft", 0), ("ArrowLeft", -1), ("ArrowRight", 0), ("End", -1), ("Home", 0),
                       ("End", -1)):
            page.keyboard.press(key)
            self.assertEqual(selected(page), [ids[i]], key)
            self.assertEqual(page.evaluate("document.activeElement.id"), ids[i], key)
            self.assertEqual(shown(page), [ids[i].replace("gtab-", "gpanel-")], key)
            self.assertEqual(page.locator("#gtabs [tabindex='0']").count(), 1)
        page.click("[data-set-lang=en]")
        self.assertEqual(selected(page), [ids[-1]])
        self.assertEqual(shown(page), [ids[-1].replace("gtab-", "gpanel-")])
        # the tutorial tabs share the code and keep their own selection
        self.assertEqual(page.locator("#tabs [role=tab][aria-selected=true]").count(), 1)
        self.assertEqual(self.errors, [])

    def test_full_screen_view(self):
        tool = real_tools()[0]
        n = len(tool["images"])
        page = self.open("fr", width=WIDE)
        thumb = page.locator(OPEN_PANEL + " figure button").nth(1)
        thumb.click()
        is_open = "document.getElementById('lb').open"
        src = "document.getElementById('lb-img').getAttribute('src')"

        def at(i):
            self.assertEqual(page.inner_text("#lb-n"), "%d / %d" % (i + 1, n))
            self.assertEqual(page.evaluate(src), tool["images"][i]["src"]["fr"])
            self.assertIn(tool["images"][i]["titre"]["fr"], page.inner_text("#lb-t"))
        self.assertTrue(page.evaluate(is_open))
        at(1)
        page.keyboard.press("ArrowRight")
        at(2 % n)
        page.keyboard.press("ArrowLeft")
        at(1)
        page.click("#lb-next")
        at(2 % n)
        page.click("#lb-prev")
        at(1)
        # a swipe to the left goes on, a tap on the picture zooms it
        page.evaluate("""() => {
            const view = document.getElementById('lb-view');
            const at = x => new Touch({ identifier: 1, target: view, clientX: x, clientY: 300 });
            view.dispatchEvent(new TouchEvent('touchstart', { touches: [at(400)], changedTouches: [at(400)] }));
            view.dispatchEvent(new TouchEvent('touchend', { touches: [], changedTouches: [at(200)] }));
        }""")
        at(2 % n)
        page.click("#lb-img")
        self.assertTrue(page.evaluate("document.getElementById('lb-view').classList.contains('zoom')"))
        page.keyboard.press("Escape")
        self.assertFalse(page.evaluate(is_open))
        # the focus goes back to the thumbnail that opened the view
        self.assertTrue(thumb.evaluate("e => e === document.activeElement"))
        self.assertEqual(self.errors, [])

    def test_card_link_opens_its_tab(self):
        tools = real_tools()
        page = self.open("fr", width=WIDE)
        for tool in tools:
            self.assertEqual(page.locator("#outil-%s a.see-images" % tool["id"]).count(), 1, tool["id"])
        self.assertEqual(page.locator("a.see-images").count(), len(tools))
        last = tools[-1]["id"]
        link = page.locator("#outil-%s a.see-images" % last)
        self.assertEqual(link.inner_text(), "Voir les images")
        link.click()
        self.assertEqual(selected(page), ["gtab-" + last])
        self.assertEqual(shown(page), ["gpanel-" + last])
        self.assertTrue(page.url.endswith("#images"))
        page.wait_for_function("(() => { const r = document.getElementById('images').getBoundingClientRect();"
                               " return r.top < innerHeight / 2 && r.bottom > 0; })()")
        self.loaded(page)
        page.click("[data-set-lang=en]")
        self.assertEqual(link.inner_text(), "See the pictures")
        self.assertEqual(page.locator("a.see-images").count(), len(tools))

    def check_hidden(self, page, what):
        self.assertFalse(page.locator("#images").is_visible(), what)
        self.assertFalse(page.locator("#nav-images").is_visible(), what)
        self.assertEqual(page.locator("a.see-images").count(), 0, what)

    def test_no_data_shows_nothing(self):
        for what, routes in (("404", {"**/data/captures.json": lambda r: r.fulfill(status=404, body="")}),
                             ("not json", body("{not json")), ("empty", body({"outils": []})), ("wrong type", body({"outils": 3}))):
            page = self.open("fr", width=WIDE, routes=routes)
            self.check_hidden(page, what)
            self.assertEqual(self.errors, [], what)
        # without JavaScript: no empty section, no dead link
        ctx = self.browser.new_context(java_script_enabled=False, viewport={"width": WIDE, "height": 900})
        self.addCleanup(ctx.close)
        page = ctx.new_page()
        page.goto(self.base + "/index.html")
        self.check_hidden(page, "no script")
        # a picture outside assets/captures/ or an incomplete entry is left out, without an error
        path = real_tools()[0]["images"][0]["src"]["fr"]
        good = {"src": {"fr": path}, "w": 16, "h": 10, "titre": {"fr": "a", "en": "b"}, "texte": {"fr": "c", "en": "d"}}
        bad = [None, 3, {}, dict(good, src={"fr": "assets/img/og.jpg"}), dict(good, src={"fr": "assets/captures/../img/og.jpg"}),
               dict(good, src={"fr": "https://example.org/a.webp"}), dict(good, src={"fr": path, "en": "assets/img/og.jpg"}),
               dict(good, w=None), dict(good, titre={"fr": "a"}), {k: v for k, v in good.items() if k != "texte"}]
        data = {"outils": [{"id": "rr", "nom": "A", "images": bad + [good]}, {"id": "mp", "nom": "B", "images": bad},
                           {"id": "mm", "images": [good]}, None]}
        page = self.open("fr", width=WIDE, routes=body(data))
        self.assertEqual(page.eval_on_selector_all("#gtabs [role=tab]", "els => els.map(e => e.id)"), ["gtab-rr"])
        self.assertEqual(page.locator("#gpanels figure").count(), 1)
        self.assertEqual(page.locator("a.see-images").count(), 1)
        # no English picture: the French one serves both languages
        page.click("[data-set-lang=en]")
        page.locator("#gtabs").scroll_into_view_if_needed()
        self.loaded(page)
        self.assertEqual(page.locator("#gpanels img").get_attribute("src"), path)
        self.assertEqual(self.errors, [])

    def test_header_on_one_line(self):
        for width in (WIDE, NARROW):
            for lang in ("fr", "en"):
                page = self.open(lang, width=width)
                what = "%s %d" % (lang, width)
                boxes = page.eval_on_selector_all(".bar > *", "els => els.map(e => e.getBoundingClientRect())"
                                                  ".filter(r => r.width).map(r => [r.top, r.bottom])")
                self.assertLess(max(top for top, _ in boxes), min(bottom for _, bottom in boxes), what)
                if width == WIDE:
                    self.assertFalse(page.locator(".navtoggle").is_visible(), what)
                    self.assertTrue(page.locator("#nav-images").is_visible(), what)
                    tops = page.eval_on_selector_all("#nav a", "els => els.map(e => Math.round(e.getBoundingClientRect().top))")
                    self.assertEqual(len(set(tops)), 1, what)
                    # fonts differ by a few pixels from one machine to another: keep some room
                    spare = page.evaluate("""async () => {
                        await document.fonts.ready;
                        const px = v => parseFloat(v) || 0, wide = e => e.getBoundingClientRect().width;
                        const bar = document.querySelector('.bar'), nav = document.querySelector('#nav');
                        const items = [...bar.children].filter(wide), links = [...nav.children].filter(wide);
                        const need = items.reduce((sum, e) => sum + (e === nav ? 0 : wide(e)), 0)
                            + links.reduce((sum, e) => sum + wide(e), 0)
                            + (links.length - 1) * px(getComputedStyle(nav).columnGap)
                            + (items.length - 1) * px(getComputedStyle(bar).columnGap);
                        const style = getComputedStyle(bar);
                        return wide(bar) - px(style.paddingLeft) - px(style.paddingRight) - need;
                    }""")
                    self.assertGreaterEqual(spare, 20, what)
                else:
                    self.assertFalse(page.locator("#nav").is_visible(), what)
                    page.click(".navtoggle")
                    self.assertTrue(page.locator("#nav-images").is_visible(), what)


if __name__ == "__main__":
    unittest.main()
