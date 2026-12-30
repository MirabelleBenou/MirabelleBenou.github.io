"""Seven tools: the Ready Room card across the grid, the Mission Generator pictures, its column of the theatres table."""
import hashlib
import json
import os
import unittest

from .test_page import PageBase, ROOT

OPEN_PANEL = "#gpanels > [role=tabpanel]:not([hidden])"


def load_data(name):
    with open(os.path.join(ROOT, "data", name), encoding="utf-8") as fh:
        return json.load(fh)


class SeventhToolTest(PageBase):
    def test_ready_room_card_takes_the_row_and_no_row_has_a_hole(self):
        for width in (390, 660, 700, 719, 720, 820, 1023, 1024, 1280, 1440):
            page = self.open("fr", width=width)
            grid = page.locator(".cards").bounding_box()
            boxes = page.eval_on_selector_all(".cards > .card", "els => els.map(e => { const r = e.getBoundingClientRect();"
                                              " return { id: e.id, x: r.left, y: r.top, w: r.width }; })")
            self.assertEqual(len(boxes), 7)
            rows = {}
            for b in boxes:
                rows.setdefault(round(b["y"]), []).append(b)
            first = rows[min(rows)]
            self.assertEqual([b["id"] for b in first], ["outil-rr"], width)
            self.assertAlmostEqual(first[0]["w"], grid["width"], delta=1, msg=width)
            # the picture is a landscape one, beside the text from 1,024 px, above it below
            shot, text = (page.locator("#outil-rr " + s).bounding_box() for s in (".shot", ".card-body"))
            self.assertGreaterEqual(shot["width"], 1.2 * shot["height"], width)
            if width >= 1024:
                self.assertGreaterEqual(text["x"], shot["x"] + shot["width"] - 1, width)
            else:
                self.assertGreaterEqual(text["y"], shot["y"] + shot["height"] - 1, width)
            # no hole: every row goes from one edge of the grid to the other
            for row in rows.values():
                self.assertAlmostEqual(min(b["x"] for b in row), grid["x"], delta=1, msg=(width, row))
                self.assertAlmostEqual(max(b["x"] + b["w"] for b in row), grid["x"] + grid["width"], delta=1, msg=(width, row))
                gaps = sum(b["w"] for b in row) + 22 * (len(row) - 1)
                self.assertAlmostEqual(gaps, grid["width"], delta=1, msg=(width, row))

    def test_mission_generator_tab_shows_six_pictures_of_its_own_in_each_language(self):
        page = self.open("fr", width=1340)
        page.click("#gtab-mg")
        seen = {}
        for lang in ("fr", "en"):
            page.click("[data-set-lang=%s]" % lang)
            # the pictures are lazy: the tab is brought to the screen, then each of them
            page.locator("#gtabs").scroll_into_view_if_needed()
            pictures = page.locator(OPEN_PANEL + " img")
            self.assertEqual(pictures.count(), 6)
            for k in range(6):
                pictures.nth(k).scroll_into_view_if_needed()
            page.wait_for_function("s => { const i = [...document.querySelectorAll(s + ' img')];"
                                   " return i.length === 6 && i.every(x => x.getAttribute('src') && x.complete && x.naturalWidth); }",
                                   arg=OPEN_PANEL)
            seen[lang] = page.eval_on_selector_all(OPEN_PANEL + " img", "els => els.map(e => e.getAttribute('src'))")
            self.assertEqual(seen[lang], ["assets/captures/mg/%s-%s.webp" % (v, lang)
                                          for v in ("mission", "edition", "3d", "briefing", "declencheurs", "depart")])
        digests = set()
        for src in seen["fr"] + seen["en"]:
            with open(os.path.join(ROOT, src), "rb") as fh:
                digests.add(hashlib.sha256(fh.read()).hexdigest())
        self.assertEqual(len(digests), 12)
        self.assertEqual(self.errors, [])

    def test_mission_generator_column_has_a_value_for_every_theatre(self):
        theatres = load_data("theatres.json")["theatres"]
        for lang in ("fr", "en"):
            page = self.open(lang)
            heads = page.eval_on_selector_all(".t thead th", "els => els.map(e => e.textContent.trim())")
            column = heads.index("Mission Generator")
            cells = page.eval_on_selector_all("#theatres-body tr", "(trs, i) => trs.map(tr => tr.children[i].innerText.trim())", column)
            self.assertEqual(cells, [t["mg"][lang] for t in theatres])
            self.assertTrue(all(cells))


if __name__ == "__main__":
    unittest.main()
