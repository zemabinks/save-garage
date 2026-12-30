# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.70.0 (Discord, 27 December 2026: uqrys, a picture of the Wheels list): in Car Editor Studio a long value cut the names of
the parts to "Wheel Rim", so ten rows read the same. A row now puts its value under its name when the two don't fit on one
line, and shows both in full. Found with it: a full list squeezed its notes to a height of 0, and on a phone Done was outside
the screen. The page's own style sheets, laid out in a browser."""
import os
import shutil
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSS = '\n'.join((ROOT / 'ui' / f).read_text('utf-8') for f in ('tokens.css', 'styles.css', 'mm-studio.css'))
CHROME = os.environ.get('CHROME') or shutil.which('chromium') or shutil.which('google-chrome') or shutil.which('chrome')
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None
ICON = '<svg class="icon" viewBox="0 0 24 24"></svg>'
NOTE = 'This car has no list of its own for these. Each opens the list of a car that has it, put on through Merge.'


def row(name, value):
    return (f'<button type="button" class="st-row"><span class="st-row-n">{name}</span>'
            f'<span class="st-row-v">{value}</span>{ICON}</button>')


def page(rows):
    top = (f'<div class="st-top"><button class="st-icon">{ICON}</button><b class="st-brand">Car Editor Studio</b>'
           f'<button class="st-impb">{ICON}Import 3D models</button><span class="st-sp"></span><button class="st-icon">{ICON}</button>'
           f'<span class="st-ur"><button class="st-icon">{ICON}</button><button class="st-icon">{ICON}</button></span>'
           f'<button class="st-save">{ICON}Save</button><button class="st-done">{ICON}Done</button></div>')
    return (f'<!doctype html><html><head><style>{CSS}</style></head><body><div class="st">{top}<div class="st-strip"></div>'
            f'<div class="st-view"></div><div class="st-panel"><div class="st-list"><p class="st-note">{NOTE}</p>{rows}</div></div></div></body></html>')


MEASURE = """() => ({
  rows: [...document.querySelectorAll('.st-row')].map(r => { const b = r.getBoundingClientRect(), n = r.querySelector('.st-row-n'), v = r.querySelector('.st-row-v'),
    nb = n.getBoundingClientRect(), vb = v.getBoundingClientRect(), ib = r.querySelector('.icon').getBoundingClientRect();
    return {cut: [n, v].some(e => e.scrollWidth > e.clientWidth + 1), out: Math.max(nb.bottom, vb.bottom) > b.bottom + 1 || nb.top < b.top - 1,
      under: vb.top >= nb.bottom - 2, apart: vb.top >= nb.bottom - 2 || vb.left >= nb.left + 1, arrow: Math.abs((ib.top + ib.bottom) / 2 - (b.top + b.bottom) / 2) < 2 && ib.right <= b.right && vb.right <= ib.left + 1}; }),
  note: document.querySelector('.st-note').offsetHeight,
  done: document.querySelector('.st-done').getBoundingClientRect().right, wide: innerWidth})"""


@unittest.skipUnless(sync_playwright and CHROME, 'needs playwright and a browser')
class StudioRows(unittest.TestCase):
    def measure(self, w, h, rows):
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
            try:
                pg = b.new_page(viewport={'width': w, 'height': h})
                pg.set_content(page(rows))
                return pg.evaluate(MEASURE)
            finally:
                b.close()

    def test_a_long_value_goes_under_the_name(self):
        long = ''.join(row(f'Wheel Rim Bolt Colour {i}', 'Apply Wheel Rim Colour From The Body') for i in range(30))
        m = self.measure(1917, 1016, row('Rims', 'Factory') + long)
        self.assertFalse(m['rows'][0]['under'])                       # a short one stays on one line
        for r in m['rows'][1:]:
            self.assertTrue(r['under'])
        for r in m['rows']:
            self.assertFalse(r['cut'], 'a name or a value is cut off')
            self.assertFalse(r['out'], 'the text runs out of its row')
            self.assertTrue(r['arrow'])

    def test_a_full_list_keeps_its_notes(self):
        m = self.measure(1280, 720, ''.join(row(f'Part {i}', 'Factory') for i in range(60)))
        self.assertGreater(m['note'], 25)

    def test_done_is_on_a_phones_screen(self):
        m = self.measure(390, 844, row('Rims', 'Factory'))
        self.assertLessEqual(m['done'], m['wide'])


if __name__ == '__main__':
    unittest.main()
