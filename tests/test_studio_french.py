# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Localised vehicle labels must not change the catalogue or hide English searches."""
from pathlib import Path
import json
import re
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = r"""
const fs = require('node:fs'), assert = require('node:assert/strict');
const read = f => fs.readFileSync('ui/' + f, 'utf8');
globalThis.window = globalThis;
globalThis.document = {readyState:'loading', addEventListener(){}, getElementById(){}, documentElement:{}, body:null};
globalThis.MutationObserver = class {observe(){} takeRecords(){}};
globalThis.fetch = async path => ({json:async()=>JSON.parse(read(path))});
eval(read('i18n.js'));
const app = read('app.js'), a = app.indexOf('function stsFind('), b = app.indexOf('function stsTargets(', a);
assert(a>0 && b>a);
const STS = {cats:[{id:1,label:'Full Body Graffiti',raw:'Full Body Graffiti',group:'extra'}],
    words:[{c:0,name:'Rear rim lights',nameN:'rear rim lights',text:'full body graffiti rear rim lights',w:0xabcdef01,look:true}],
    cars:['chavosxs'],inLists:[[0]],listCars:[[0]]};
const pmNorm = t => String(t||'').toLowerCase().replace(/[_-]+/g,' ').replace(/\s+/g,' ').trim();
const ST_CATS_HQ = [], stChSec = () => 'more';
const find = eval('(()=>{'+app.slice(a,b)+';return stsFind;})()');
const hits = q => find(q,true,'chavosxs').groups.flatMap(g=>g.items);
const unchanged = JSON.stringify([STS.words,STS.cats]);
(async()=>{
  assert.deepEqual(hits('graffitis'),[]);
  await SGI18N.setLang('fr');
  const label = SGI18N.garageLabel;
  assert.equal(typeof label, 'function');
  assert.equal(SGI18N.tr('Vehicle editor'),'Éditeur de véhicules');
  assert.equal(SGI18N.tr('Purple Met'),'Violet métallisé');
  assert.equal(label('Full Body Graffiti'), 'Graffitis sur toute la carrosserie');
  assert.equal(label('REAR RIM LIGHTS'), 'Éclairage des jantes arrière');
  assert.equal(label('Coal Roll'), 'Fumée noire');
  assert.equal(label('Chavos XS'), 'Chavos XS');
  assert.equal(label('1c85a733'), '1c85a733');
  assert.equal(label('0xabcdef01'), '0xabcdef01');
  assert.equal(label('Hood · Coal Roll'), 'Capot · Fumée noire');
  assert.equal(label('Hood [1c85a733]'), 'Capot [1c85a733]');
  assert.equal(label('Fuel cap finish'), 'Finition du bouchon de réservoir');
  assert.equal(SGI18N.tr('Garage / Hood'),null);
  assert.deepEqual(hits('graffitis'),[0]);
  assert.deepEqual(hits('jantes'),[0]);
  assert.deepEqual(hits('rear graffiti'),[0]);
  assert.deepEqual(hits('jantes'),[0]);
  await SGI18N.setLang('de');
  assert.deepEqual(hits('jantes'),[]);
  assert.equal(label('Rear rim lights'),'Rear rim lights');
  await SGI18N.setLang('en');
  assert.deepEqual(hits('graffitis'),[]);
  assert.deepEqual(hits('rear rim'),[0]);
  assert.equal(label('Coal Roll'),'Coal Roll');
  assert.equal(JSON.stringify([STS.words,STS.cats]),unchanged);
  const oldFetch = fetch;
  globalThis.fetch = async path => {
    if (path === 'studio/garage-fr.json') throw Error('missing optional catalogue');
    return oldFetch(path);
  };
  await SGI18N.setLang('fr');
  assert.equal(document.documentElement.lang,'fr');
  assert.equal(label('Coal Roll'),'Coal Roll');
  assert.equal(SGI18N.tr('Rim lights'),'Éclairage des jantes');
  assert.equal(SGI18N.tr('Vehicle editor'),'Éditeur de véhicules');
  globalThis.fetch = async path => {
    if (path === 'fork-fr.json') throw Error('missing fork terms');
    return oldFetch(path);
  };
  await SGI18N.setLang('fr');
  assert.equal(label('Coal Roll'),'Fumée noire');
  assert.equal(SGI18N.tr('Purple Met'),'Violet métallisé');
  globalThis.fetch = async path => path === 'fork-fr.json'
    ? {json:async()=>({'Purple Met':'old translation'})} : oldFetch(path);
  await SGI18N.setLang('fr');
  assert.equal(SGI18N.tr('Purple Met'),'Violet métallisé');
})().catch(err=>{console.error(err);process.exitCode=1;});
"""


class Catalogue(unittest.TestCase):
    def test_supplement_does_not_shadow_the_common_dictionary(self):
        main = json.loads((ROOT / 'ui/i18n/fr.json').read_text(encoding='utf-8'))
        rows = json.loads((ROOT / 'ui/fork-fr.json').read_text(encoding='utf-8'), object_pairs_hook=list)
        self.assertEqual(len(rows), len(dict(rows)))
        self.assertFalse(set(main) & set(dict(rows)))
        for key, value in rows:
            self.assertTrue(key.strip() and value.strip())
            self.assertNotRegex(key + value, r'[<>\x00-\x1f\u202a-\u202e]')
            self.assertCountEqual(re.findall(r'\{\d+\}', key), re.findall(r'\{\d+\}', value))

    def test_scoped_labels_are_plain_and_cover_every_named_studio_list(self):
        def unique(pairs):
            folded = {k.lower(): v for k, v in pairs}
            self.assertEqual(len(folded), len(pairs))
            return folded

        labels = json.loads((ROOT / 'ui/studio/garage-fr.json').read_text(encoding='utf-8'),
                            object_pairs_hook=unique)
        for k, v in labels.items():
            self.assertIsInstance(v, str)
            self.assertTrue(k.strip() and v.strip())
            self.assertNotRegex(k + v, r'[<>\x00-\x1f\u202a-\u202e]')
        js = (ROOT / 'ui/app.js').read_text(encoding='utf-8')
        titles = js.split('const ST_LIST_TITLES = {', 1)[1].split('};', 1)[0]
        names = re.findall(r"'[0-9a-f]{8}': '([^']+)'", titles)
        self.assertTrue(names)
        self.assertEqual({name.lower() for name in names} - labels.keys(), set())


@unittest.skipUnless(shutil.which('node'), 'requires Node')
class StudioFrench(unittest.TestCase):
    def test_scoped_labels_and_search_follow_language_without_changing_data(self):
        subprocess.run(['node', '-e', SCRIPT], cwd=ROOT, timeout=30, check=True)
