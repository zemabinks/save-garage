# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""skinmix-170 (GitHub #771; Discord: shura1_2, vonnysinatra, asapd4: "head and body have different skin tones"). The skin
tone comes with a look's face, hands and feet with its body. A face of one person on the body of another mixed two skins,
and Keep the own skin left the second look's skin tone in: its face pass wrote it anyway. Now the box counts for both
looks, and the page says when face and body come from different people."""
import json
import os
import pathlib
import shutil
import sys
import tempfile
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (puts engine on sys.path)
import charlooks as L
import nodescript
import test_charlooks_157 as CL
import test_npcswap_159 as NS
from test_hairfrom_169 import kits


def skin(who, pid):
    own = L.C.OWN[who]
    return {k for g in L.GROUPS for k, _ in L._preset(who, pid).get(g) or [] if L.ROLES.get(k) in L.SKIN_ROLES and k not in own}


class Engine(unittest.TestCase):
    def test_the_box_keeps_both_skins_out(self):
        b = CL.save()
        for who, a, f in (('lucia', 'valentina', 'mandy'), ('lucia', 'mandy', 'vicki'), ('lucia', 'briana', 'valentina')):
            with self.subTest(body=a, face=f):
                others = skin(who, a) | skin(who, f)
                self.assertTrue(others)
                off, _ = CL.go(b, who, preset=a, parts=['hair', 'body'], faceFrom=f)
                on, _ = CL.go(b, who, preset=a, parts=['hair', 'body'], faceFrom=f, ownSkin=True)
                self.assertTrue(any(others & set(r) for r in kits(off, who)))
                self.assertFalse(any(others & set(r) for r in kits(on, who)))
                face = {k for k, _ in L._preset(who, f)['face']}
                self.assertTrue(all(any(L.is_head(who, k) and k in face for k in r) for r in kits(on, who)))   # the face is still there

    def test_a_first_look_without_a_skin_of_its_own(self):
        b, found = CL.save(), 0
        for who in L.WHO:
            plain = [i for (w, i), p in {**L.library(), **L.PRESETS}.items() if w == who and p.get('body') and not L.own_skin_strips(p)
                     and i != 'own' and not (p.get('whole') or p.get('rawworn'))]
            for a in plain[:2]:
                found += 1
                L.apply(b, {'experimental': True, who: {'preset': a, 'parts': ['body'], 'faceFrom': 'mandy' if who == 'lucia' else 'sandy', 'ownSkin': True}})
        if not found:
            self.skipTest('no such look')


STEPS = r"""
  ctx.S.wd.exp = true; ctx.S.wd.who = 'jason';
  const page = () => A.panelNpcSwap({file: 'f', applied: null}), use = (id, one) => A.onNpcSwap('ns-use', {dataset: {who: 'jason', id, ...(one ? {one} : {})}});
  const mixed = () => page().includes('cl-skinmix'), now = () => A.clEdit(ctx.D.charLooks).jason;
  const B = 'g_m_y_pttyoungins_00_hair13';
  ctx.S.wd.nsLimit = 5000;
  await use('pooch'); out.whole = mixed();
  await use(B, 'face'); out.mixed = mixed(); out.off = now();
  A.onCharLooksOwnSkin({dataset: {who: 'jason'}, checked: true}); out.after = mixed(); out.on = now();
  await use('sandy', 'face'); out.kept = now();
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
"""


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Page(unittest.TestCase):
    def test_the_note_and_the_box(self):
        js = NS.PAGE_JS[:NS.PAGE_JS.index('  // Experimental options off: the switch')].replace('onCharLooks, nsShown', 'onCharLooks, onCharLooksOwnSkin, nsShown') + STEPS
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, 'read.json')
            with open(f, 'w') as fh:
                json.dump(L.read(CL.save()), fh)
            proc = nodescript.run(['node', '-e', js, str(NS.ROOT / 'ui' / 'app.js'), f], capture_output=True, text=True, timeout=180)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        r = json.loads(proc.stdout)
        self.assertFalse(r['whole'])                              # one person's face and body: nothing to say
        self.assertTrue(r['mixed'])
        self.assertNotIn('ownSkin', r['off'])
        self.assertFalse(r['after'])                              # the box evens it out
        self.assertTrue(r['on']['ownSkin'])
        self.assertTrue(r['kept'].get('ownSkin'))                 # and stays ticked for the next face
        self.assertEqual(r['kept']['faceFrom'], 'sandy')


if __name__ == '__main__':
    unittest.main()
