"""1.70.0: the ready-made cars of the Share & import tab (GitHub #756, VexxdOne's fire truck, driven on a PS5), and Find a
feature going to its place again when the section draws itself anew while the page still scrolls."""
import os
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
import garage  # noqa: E402
import vehicleshare  # noqa: E402

APP = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
SAVE = '/home/helm/projects/gta-6-save/backups/20261124-052755_session-20261124-052644/decrypted-original/sdimg_SAVEDATASARC0005/SARC0005'
BLOCK = APP[APP.index('  const VSH_READY = ['):APP.index('  const vshReadyHTML = ')]
CODES = re.findall(r"code: '(SGV2-\w+)'", BLOCK)


class ReadyMadeCars(unittest.TestCase):
    def test_every_code_reads(self):
        self.assertEqual(len(CODES), BLOCK.count('{name: '))
        for code in CODES:
            car = vehicleshare.decode(code)
            self.assertIn(int(car['model'], 16), garage.MODELS)
            self.assertEqual(vehicleshare.notes(car), [])           # no other model's parts, no police spec

    def test_the_fire_truck_has_its_tank_and_livery(self):
        car = vehicleshare.decode(CODES[0])
        self.assertEqual(car['model'], '7a61b330')                  # '97 Benson
        self.assertIn('7f7c1558', car['words'])                     # truck bed option 7, the tank
        self.assertIn('42884d56', car['words'])                     # the fire department's livery

    def test_the_button_reads_the_code(self):
        i = APP.index("if (a === 'vsh-ready')")
        self.assertIn("await vshRead(s.file, 'code', x.code)", APP[i:i + 200])
        self.assertIn('${vshReadyHTML()}', APP)
        self.assertIn("find: 'Ready-made cars'}", APP)

    @unittest.skipUnless(os.path.exists(SAVE), 'reference save absent')
    def test_it_goes_into_a_free_garage_spot(self):
        with open(SAVE, 'rb') as fh:
            b = fh.read()
        spot = next(s['id'] for s in garage.read(b)['spots'] if s['free'] and not s['ambient'] and not s['experimental'])
        for code in CODES:
            r = vehicleshare.preview(b, vehicleshare.decode(code), {'spot': spot})
            self.assertFalse(r.get('refused'))
            self.assertFalse((r.get('trial') or {}).get('refused'), r.get('trial'))


class FindGoesThereAgain(unittest.TestCase):
    def test_after_a_redraw(self):
        i = APP.index('  function findLocate(')
        fn = APP[i:APP.index('\n  }\n', i)]
        self.assertIn('if (!el.isConnected && S.view === view && S.tab === tab)', fn)
        self.assertIn('again = 2', fn)                              # never more than twice


if __name__ == '__main__':
    unittest.main()
