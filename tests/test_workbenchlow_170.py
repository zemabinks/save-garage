# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.70.0 (al3ssandr0__o1, #car-discussion, 28 Dec 2026): "I cant scroll more down", "UI cut off". In a low window the
Merge Cars Workbench was taller than the space it may take and cut the end of its open tab off, with nothing left to scroll
there. The panel scrolls now, the Your cars strip isn't pinned in a low window, and a long car name can't widen the tab."""
import os
import pathlib
import shutil
import unittest

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

ROOT = pathlib.Path(__file__).resolve().parents[1]
CSS = (ROOT / 'ui/styles.css').read_text('utf-8')
APP = (ROOT / 'ui/app.js').read_text('utf-8')
CHROME = os.environ.get('CHROME') or shutil.which('chromium') or shutil.which('google-chrome') or shutil.which('chrome')

TABS = ''.join(f'<button type="button" class="mm-tab"><span>Tab number {i}</span></button>' for i in range(8))
PAGE = f"""<!doctype html><html style="--pm-top:160px;--pm-top2:300px"><head><style>{CSS}</style></head><body><div class="group ge">
<div class="ge-pick"><h4 class="ge-sec-h">Your cars</h4></div>
<div class="ge-grid"><section class="ge-main"></section><div class="ge-shop ge-mods mm-shop" style="width:430px">
<div class="ge-shop-head"><h4>Workbench</h4></div><p class="pm-warn mm-warn">A warning.</p><div class="mm-tabs">{TABS}</div>
<div class="mm-pane"><section class="mm-card"><div class="mm-pe-foot"><select><option>{'A very long vehicle name ' * 6}</option></select></div>
<div class="pm-tiles">{'<button type="button" class="pm-tile"></button>' * 73}<button type="button" class="pm-tile" id="last"></button></div></section></div></div></div></div></body></html>"""
MEASURE = """() => {
  const p = document.querySelector('.mm-shop'), q = document.querySelector('.mm-pane'), o = getComputedStyle(p).overflowY;
  return {cut: p.scrollHeight > p.clientHeight + 1, scrolls: o === 'auto' || o === 'scroll', wide: q.scrollWidth > q.clientWidth + 1,
    pinned: getComputedStyle(document.querySelector('.ge-pick')).position === 'sticky'};
}"""


@unittest.skipUnless(sync_playwright and CHROME, 'needs playwright and a browser')
class LowWindow(unittest.TestCase):
    def measure(self, h):
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
            try:
                pg = b.new_page(viewport={'width': 1280, 'height': h})
                pg.set_content(PAGE)
                return pg.evaluate(MEASURE)
            finally:
                b.close()

    def test_the_end_of_the_open_tab_can_be_reached(self):
        for h in (560, 720, 1000):
            m = self.measure(h)
            self.assertTrue(m['scrolls'] or not m['cut'], h)
            self.assertFalse(m['wide'], h)
        self.assertTrue(self.measure(560)['cut'])       # the case it is about: higher than its room

    def test_the_strip_of_cars_is_pinned_only_with_room_for_it(self):
        self.assertFalse(self.measure(720)['pinned'])
        self.assertTrue(self.measure(1000)['pinned'])
        self.assertIn("pick && getComputedStyle(pick).position === 'sticky' ?", APP)


class PaintSwatches(unittest.TestCase):
    """al3ssandr0__o1, the same day: how do you change the colours that say "Shown only, not written"? They only colour the
    picture. Both places say so now, and that the paint finish under them is what a save can get."""
    def test_both_places_say_what_is_saved(self):
        self.assertIn('${gePaintNote(s.file, car, false)}</section>', APP)
        self.assertIn("${gePaintNote(s.file, car, true)}` : '') + geFinishUi(s.file, car, true)", APP)

    def test_only_where_there_is_a_finish_to_pick(self):
        a = APP.index('  function gePaintNote(')
        self.assertIn("return !geFinishUi(file, car, st) ? '' :", APP[a:a + 200])


if __name__ == '__main__':
    unittest.main()
