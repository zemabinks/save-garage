"""1.70.0 (adam.blaze and drakrayt on Discord: "the wheels section has no area for rim color changing", "paint only certain
parts of a car"): body paint and rim colours for a player without imported car files. The words are the game's own, the
same on every car (ui/paint-words.js, tools/gen_paintwords.py); a pick swaps the record's word of that kind."""
import json
import re
import shutil
import sys
import unittest
from pathlib import Path

import nodescript

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
APP_JS, WORDS_JS = ROOT / 'ui' / 'app.js', ROOT / 'ui' / 'paint-words.js'
NODE = shutil.which('node')
SAVE = Path('/home/helm/projects/gta-6-save/saves/SARC0005')   # a game-written save

PAGE = r"""
const assert = require('node:assert/strict'), fs = require('node:fs');
const js = fs.readFileSync(process.argv[1], 'utf8');
(0, eval)(fs.readFileSync(process.argv[2], 'utf8'));
const take = (a, b) => { const i = js.indexOf(a), j = js.indexOf(b, i + a.length); assert.ok(i > 0 && j > i, a); return js.slice(i, j).replace(/^  \/\/.*$/gm, ''); };
const T = x => x, esc = String, PM_BADGE = '', ic = () => '', MMHQ = {game: null}, ST = {hqWay: false}, stDoorKind = () => '', stDoorIs = () => false;
const mmHex = c => (/^[0-9a-f]{6}$/i.test(c || '') ? c : ''), mmHqFin = () => null, mmHqCoat = () => ({}), GE_FINISH_LAY = [], gaTidy = () => {}, stBuildOf = car => car.words || null, geSlots = () => [];
const stOptT = x => x, gaDraft = () => ({}), GE = {hqNow:false};
const PM = {}, pmStore = (f, car, make) => (make ? (PM[car.id] ||= {}) : PM[car.id] || {}), pmDropEmpty = () => {}, pmWrites = (f, car) => car.writes !== false;
eval((take('  const ST_LIGHT = [', '  function stLightList(s, car, M) {') + take('  function stLightM(s, car) {', '  // what the 3D view draws of them (look.tints)')
  + take('  const ST_PAINT_LAY = [', '  // 1.70.0 (messwavei') + take('  function stPaintHead(row) {', '  const ST_DOOR_ROW = [')).replace(/^  (const|let) /gm, '  var '));
const W = h => parseInt(h, 16) >>> 0, H = w => w.toString(16).padStart(8, '0'), out = {};
const pt = stPt();
out.lists = [pt.fin.length, pt.col.length, pt.spec.length, ...'PSTQV'.split('').map(l => pt.w[l].map(x => x.length).join('/'))];
out.rims = Object.fromEntries(Object.entries(stRims()).map(([k, l]) => [k, l.length]));
const all = [...Object.values(pt.w).flat(2), ...Object.values(stRims()).flatMap(l => l.map(o => o[0]))];
out.uniq = [all.length, new Set(all).size];
out.offered = ['r1f', 'r2f', 'r3f'].map(k => stLightOpts(k).map(o => o[1]));
out.nameless = ['r1c', 'r1s', 'r2c', 'r3c', 'r3s'].flatMap(k => stLightOpts(k).filter(o => !o[1])).length;
const lime = pt.col.findIndex(x => x[1] === 'Lime'), red = pt.col.findIndex(x => x[1] === 'Candy Red'), reds = pt.spec.findIndex(x => x[1] === 'Candy Red');
const rc = stRims().r1c.find(o => o[2] === '0d0d0d'), rg = stRims().r1c.find(o => o[2] && stRims().r1s.some(x => x[2] === o[2]) && o[2] !== '0d0d0d'), odd = stRims().r1f.find(o => !o[1]);
const car = {id: 'v:1', kind: 'car', model: 'm', v: {key: '1'}, words: [pt.w.P[1][lime], pt.w.P[0][0], rc[0], odd[0], 0xaaaaaaaa].map(H)}, s = {file: 'f'};
out.kinds = car.words.map(h => stLightKind(W(h)) || null);
out.hexBefore = stBodyHex(s, car) === '#' + pt.col[lime][0];
out.unnamed = stPaintUi(s, car, stLightM(s, car), ST_RIM_GRP).split('Unnamed option').length - 1;   // the finish without a name is there all the same
stLightPick(s, car, 'pPc', pt.w.P[1][red] >>> 0);
out.pick = [PM['v:1']['mg:lt:pPc'].put[0] === H(pt.w.P[1][red]), PM['v:1']['mg:lt:pPc'].drop[0] === H(pt.w.P[1][lime]), PM['v:1']['mg:lt:pPs']?.put[0] === H(pt.w.P[2][reds]), stBodyHex(s, car) === '#' + pt.col[red][0]];
stLightPick(s, car, 'r1c', rg[0]);
out.rimPick = [PM['v:1']['mg:lt:r1c'].drop[0] === H(rc[0]), stRims().r1s.find(o => H(o[0]) === PM['v:1']['mg:lt:r1s'].put[0])[2] === rg[2]];
stLightPick(s, car, 'r1f', stLightOpts('r1f')[0][0]);
out.finDrop = PM['v:1']['mg:lt:r1f'].drop[0] === H(odd[0]);           // a finish the page has no name for goes too
const h = stPaintUi(s, car, stLightM(s, car), ST_RIM_GRP), b = stPaintUi(s, car, stLightM(s, car));
out.rows = [[...h.matchAll(/data-k="(\w+)"/g)].map(m => m[1]), [...b.matchAll(/data-k="(\w+)"/g)].map(m => m[1])];
ST.hqWay = true; out.hq = [stRims(), stLightKind(rc[0]) || null, stLightKind(pt.w.P[1][lime]) || null];
MMHQ.game = {paint: {fin: [], col: [], spec: [], w: {P: [[], [], []]}}}; out.own = stPt() === MMHQ.game.paint;
// Exercise the real click handler, without the MM-HQ viewer or a live save.
const S={slot:'test'}, slotOf=()=>s, geCar=()=>car, main={querySelector:()=>null}, geRefresh=()=>{};
const edits=[], stChange=(s,car,fn)=>{fn();edits.push(JSON.stringify(PM))};
let allowed=true;
const mmX=()=>allowed, stSay=()=>{}, MM_X_OFF='Experimental off';
const stActHq=()=>{throw Error('standard paint must stay on the standard route')};
eval(take('  function stAct(b) {', '\n  }\n')+'\n  }\n');
MMHQ.game=null;
Object.assign(ST,{hqWay:false, cat:'paint', baseOnly:false});
const click = (act,k,w)=>stAct({dataset:{act,k,w},querySelector:()=>null,getAttribute:()=>''});
delete PM[car.id];
click('st-base-only');
out.baseOnly=ST.baseOnly;
click('st-light-pick','pPc',String(pt.w.P[1][red]>>>0));
out.kept = !!PM[car.id]?.['mg:lt:pPc'] && !PM[car.id]?.['mg:lt:pPs'];
delete PM[car.id];
out.pairOffered=stPurplePair();
allowed=false;
click('st-purple');
out.protected=!PM[car.id];
allowed=true;
click('st-purple');
out.pair=[PM[car.id]?.['mg:lt:pSc']?.put,PM[car.id]?.['mg:lt:pSs']?.put,edits.length];
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(NODE, 'Node.js is not installed')
class Paint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = nodescript.run([NODE, '-e', PAGE, str(APP_JS), str(WORDS_JS)], capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, r.stderr[-3000:]
        cls.o = json.loads(r.stdout)

    def test_the_lists(self):
        self.assertEqual(self.o['lists'], [84, 250, 420] + ['84/250/420'] * 5)
        self.assertEqual(self.o['rims'], {'r1f': 59, 'r1c': 258, 'r1s': 279, 'r2f': 59, 'r2c': 258, 'r2s': 271, 'r3f': 59, 'r3c': 258, 'r3s': 268})
        self.assertEqual(self.o['uniq'][0], self.o['uniq'][1], 'no word twice')

    def test_only_what_has_a_name_is_offered(self):
        want = ['Gloss', 'Metallic', 'Metallic Premium', 'Matte Solid', 'Satin Metallic', 'Metallic Small Flake', 'Metallic Medium Flake',
                'Metallic Large Flake', 'Pearlescent', 'Chrome', 'Anodized']
        self.assertEqual(self.o['offered'], [want] * 3)
        self.assertEqual(self.o['nameless'], 0)

    def test_a_pick_swaps_the_word_and_takes_its_highlight(self):
        self.assertEqual(self.o['kinds'], ['pPc', 'pPf', 'r1c', 'r1f', None])
        self.assertTrue(self.o['hexBefore'])
        self.assertEqual(self.o['pick'], [True] * 4)
        self.assertEqual(self.o['rimPick'], [True, True])
        self.assertTrue(self.o['finDrop'])
        self.assertEqual(self.o['unnamed'], 1)

    def test_standard_paint_actions_honour_experimental_and_keep_the_highlight(self):
        self.assertTrue(self.o['baseOnly'])
        self.assertTrue(self.o['kept'])
        self.assertTrue(self.o['pairOffered'])
        self.assertTrue(self.o['protected'])
        self.assertEqual(self.o['pair'], [['b5ce070f'], ['4c19fab1'], 2])

    def test_the_rows(self):
        self.assertEqual(self.o['rows'][0], ['r1c', 'r1f', 'r1s', 'r2c', 'r2f', 'r2s', 'r3c', 'r3f', 'r3s'])
        self.assertEqual(self.o['rows'][1], ['p' + l + k for l in 'PSTQV' for k in 'cfs'])

    def test_the_studio_with_imported_files_keeps_its_own_lists(self):
        self.assertEqual(self.o['hq'], [None, None, 'pPc'])
        self.assertTrue(self.o['own'], 'game.json goes first')

    def test_the_page_loads_and_shows_them(self):
        html = (ROOT / 'ui' / 'index.html').read_text('utf-8')
        self.assertIn('<script defer src="paint-words.js"></script>', html)
        js = APP_JS.read_text('utf-8')
        ed = js[js.index('  function stEditor(s, plan, refresh) {'):js.index('  function geEditor(s, plan) {')]
        self.assertIn('wheels: () => LM && stRims() ? stPaintUi(s, car, LM, ST_RIM_GRP)', ed)
        self.assertIn('paint: () => (LM && stPt() ? stPaintUi(s, car, LM)', ed)


@unittest.skipUnless(SAVE.exists(), 'the game-written save is not on this machine')
class RealSave(unittest.TestCase):
    def test_every_parked_car_has_one_word_of_each_kind(self):
        """What makes the pick a plain swap: the game itself writes these words on every car."""
        import garage
        d = json.loads(re.search(r'SGPaintWords = (.*);\n', WORDS_JS.read_text('utf-8')).group(1))
        cut = lambda t: {t[i:i + 8] for i in range(0, len(t), 8)}
        kinds = {l + 'fcs'[k]: cut(d['w'][l][k]) for l in 'PST' for k in range(3)}
        kinds.update({'r' + n + 'fcs'[k]: cut(d['rim'][n][k]['w']) for n in '123' for k in range(3)})
        cars = [v for v in garage.read(SAVE.read_bytes())['vehicles'] if v.get('mods')]
        self.assertGreater(len(cars), 0)
        for v in cars:
            words = set(v['mods']['words'])
            for k in ('Pc', 'Pf', 'Ps', 'r1c', 'r1f'):
                self.assertEqual(len(words & kinds[k]), 1, (v['model'], k))

    def test_a_colour_is_written(self):
        import garage
        d = json.loads(re.search(r'SGPaintWords = (.*);\n', WORDS_JS.read_text('utf-8')).group(1))
        col = [d['w']['P'][1][i:i + 8] for i in range(0, len(d['w']['P'][1]), 8)]
        data = SAVE.read_bytes()
        v = next(v for v in garage.read(data)['vehicles'] if v.get('mods') and v.get('modEdit') and set(v['mods']['words']) & set(col))
        old = next(w for w in v['mods']['words'] if w in col)
        new = next(w for w in col if w != old)
        out = garage.apply(data, {'mmSwaps': [{'key': v['key'], 'put': [new], 'drop': [old]}], 'experimental': True})
        got = next(x for x in garage.read(out[0] if isinstance(out, tuple) else out)['vehicles'] if x.get('key') == v['key'])
        self.assertEqual(sorted(got['mods']['words']), sorted([w for w in v['mods']['words'] if w != old] + [new]))


if __name__ == '__main__':
    unittest.main()
