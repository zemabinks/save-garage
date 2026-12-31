# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.70.0 (GitHub #891, ultrasliver259-ux): "Copy to other saves" made the bar at the bottom fill most of the window, and
its arrow that folds it (#792) went away. The bar folds with the panel, the review list or a note open now, comes back
with the ticked saves kept, and the arrow stays in reach while the bar is scrolled."""
import os
import shutil
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine')]
CHROME = os.environ.get('CHROME') or shutil.which('chromium') or shutil.which('google-chrome') or shutil.which('chrome')
SAVE = Path('/home/helm/projects/gta-6-save/saves/SARC0005')   # a game-written save
BAR = """() => { const p = document.querySelector('#pending'), f = p.querySelector('.pending-fold'), r = f?.getBoundingClientRect(), b = p.getBoundingClientRect();
  return {height: b.height, long: p.scrollHeight > p.clientHeight + 10, open: f ? f.getAttribute('aria-expanded') : null, panel: !!p.querySelector('.copy-panel'), review: !!p.querySelector('.review'),
    reach: !!f && r.top >= b.top - 1 && document.elementFromPoint(r.left + 5, r.top + r.height / 2)?.closest('.pending-fold') === f, ticked: [...p.querySelectorAll('[data-copy-to]')].map(x => x.checked).filter(Boolean).length}; }"""


@unittest.skipUnless(sync_playwright and CHROME and SAVE.exists(), 'needs playwright, a browser and the game-written save')
class Bar(unittest.TestCase):
    def run_page(self, sizes):
        import app
        with tempfile.TemporaryDirectory() as d, patch.object(app, 'DATA', Path(d) / 'SaveGarage'):
            app.DATA.mkdir()
            srv = ThreadingHTTPServer(('127.0.0.1', 0), app.H)
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            try:
                with sync_playwright() as p:
                    b = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
                    try:
                        return self.steps(b.new_page(viewport=sizes[0], reduced_motion='reduce'), srv.server_address[1], sizes)
                    finally:
                        b.close()
            finally:
                srv.shutdown()
                srv.server_close()

    def steps(self, pg, port, sizes):
        # the same save 13 more times, as a PS5 with many saves gives them
        pg.add_init_script("""(() => { const real = window.fetch; window.fetch = async (...a) => { const r = await real(...a);
          if (!String(a[0]?.url || a[0]).includes('/api/state')) return r;
          const st = await r.json(); if (st.slots?.length === 1) for (let n = 20; n < 33; n++) st.slots.push({...st.slots[0], file: 'SARC00' + n});
          return new Response(JSON.stringify(st), {status: r.status, headers: {'Content-Type': 'application/json'}}); }; })()""")
        pg.set_default_timeout(60000)
        pg.goto(f'http://127.0.0.1:{port}/')
        pg.wait_for_selector('[data-local-open]', state='attached')
        pg.wait_for_timeout(1500)
        pg.locator('[data-local-open]').first.set_input_files(str(SAVE))
        click = lambda sel: (pg.wait_for_selector(sel, state='attached'), pg.eval_on_selector(sel, 'e => e.click()'))
        for _ in range(60):                               # the page may still draw itself when the tab is there
            pg.evaluate("document.querySelector('input[data-edit]') || document.querySelector('[data-tab=money]')?.click()")
            pg.wait_for_timeout(500)
            if pg.query_selector('input[data-edit]:not([type=checkbox])'):
                break
        pg.evaluate("""() => { const i = [...document.querySelectorAll('input[data-edit]')].find(x => x.type !== 'checkbox' && !x.disabled);
          i.value = '4321'; for (const t of ['input', 'change']) i.dispatchEvent(new Event(t, {bubbles: true})); }""")
        click('#pending [data-act=copy-open]')
        click('#pending [data-act=review]')
        click('#pending [data-copy-to]')
        out = []
        for size in sizes:                                # the arrow is clicked twice in each, so the bar is open again
            pg.set_viewport_size(size)
            pg.evaluate("document.querySelector('#pending').scrollTop = 0")
            seen = [pg.evaluate(BAR)]
            pg.evaluate("document.querySelector('#pending').scrollTop = 1e6")
            seen.append(pg.evaluate(BAR))
            for _ in range(2):
                pg.evaluate("document.querySelector('#pending .pending-fold')?.click()")
                seen.append(pg.evaluate(BAR))
            out.append(seen)
        return out

    def test_it_folds_with_the_panel_open_and_comes_back(self):
        sizes = [{'width': 1180, 'height': 560}, {'width': 390, 'height': 700}]
        for size, (top, end, shut, back) in zip(sizes, self.run_page(sizes)):
            with self.subTest(size=size):
                self.assertTrue(top['panel'] and top['review'] and top['long'], top)
                self.assertTrue(top['reach'] and end['reach'], end)
                self.assertEqual((shut['open'], shut['panel'], shut['review']), ('false', False, False))
                self.assertLess(shut['height'], 80)
                self.assertEqual((back['open'], back['panel'], back['review'], back['ticked']), ('true', True, True, 1))


if __name__ == '__main__':
    unittest.main()
