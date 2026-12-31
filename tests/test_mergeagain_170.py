"""Merging a second part of another car into a list (GitHub #899, Yungdab): the borrowed part the save already has in that
list goes, in both studios. A Windsor Drop with a PMP's 70 % tail light tint kept it when the PMP's None was merged,
because only the car's own parts of the list were taken out and it has no such list."""
import json
import pathlib
import shutil
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import nodescript

APP = pathlib.Path(__file__).resolve().parent.parent / 'ui' / 'app.js'
SCRIPT = r"""
const js = require('node:fs').readFileSync(process.argv[1], 'utf8');
const take = (a, b) => { const i = js.indexOf(a), j = js.indexOf(b, i); if (i < 0 || j < 0) throw new Error(a); return js.slice(i, j); };
let WORDS = [], ST = {mgFrom: 'pmp'}, store = {}, KIND = null;
const TINT = 0x1234, NONE = '00000011', T70 = '00000070', RIM = '00000099', OWN = '00000001', BUMP = '000000b1', TORQUE = '0000007e', TORQUE2 = '0000007f';
const pmStore = () => store, pmDropEmpty = () => {}, gaTidy = () => {}, stBuildOf = () => WORDS;
const SD = {d: {cars: {pmp: {o: {light_tint_rear: [NONE, T70], bumper_f: [BUMP]}}, windsor: {o: {bumper_f: [OWN]}}, other: {o: {rims: [RIM]}}}}};
const stCarData = m => SD.d.cars[m], pmGarage = () => ({pmp: {}}), geSource = () => ({}), pmOwnWords = () => new Set([OWN]);
const stFitKind = () => KIND, pmWords = () => ({put: [], drop: []}), stBuildCat = () => [], pmWrites = () => true;
const num = h => parseInt(h, 16) >>> 0, optCat = o => new Map(o.map(([h, c]) => [num(h), c]));
const MMHQ = {fitWords: {[String(num(TORQUE))]: ['x', TINT, 'h_torque'], [String(num(TORQUE2))]: ['x', TINT, 'h_torque']}, data: {pmp: {optCat: optCat([[NONE, TINT], [T70, TINT], [TORQUE, TINT], [TORQUE2, TINT]])}, w: {optCat: optCat([[OWN, 5]])}, bad: {failed: true}}};
const stChModel = () => ({d: MMHQ.data.w, words: WORDS.map(num), cats: []}), MM_TYRE_DECAL = 7, stDecMemo = {}, stFitClashHq = () => [];
const stMgKey = (from, cat) => 'mg:' + cat, S = {}, s = {file: 'f'}, car = {model: 'windsor', kind: 'car', v: {key: 'k'}};
const run = new Function('SD', 'pmStore', 'pmDropEmpty', 'gaTidy', 'stBuildOf', 'stCarData', 'pmGarage', 'geSource', 'pmOwnWords', 'stFitKind', 'pmWords', 'pmWrites', 'MMHQ', 'stChModel', 'MM_TYRE_DECAL', 'stDecMemo', 'stFitClashHq', 'stMgKey', 'ST', 'stLightKind', 'stLightPick', 'GE_REAR_NONE',
  'const S = {garage: {}};' + take('  const joaat =', '  // a mods set') +
  take('  const PM_NEVER =', '  // The viewer may borrow') +
  take('  function stWordSlot() {', '  const stCh = (s, car') + take('  function stFitClash(s, car, slot) {', '  // what is on this car from other cars:') + take('  function stMgPickHq(', "  // EXPCODES' FORK: FULL CARBON") + 'return {stMgPick, stMgPickHq};');
// the tint words of the Lights lists, and None there (stLightPick)
const REAR = 'ef849027', TINTS = {[NONE]: 'lr', [T70]: 'lr'}, stLightKind = w => TINTS[(w >>> 0).toString(16).padStart(8, '0')] || null, took = [], stLightPick = (s, car, k, w) => { took.push([k, w]); };
const F = run(SD, pmStore, pmDropEmpty, gaTidy, stBuildOf, stCarData, pmGarage, geSource, pmOwnWords, stFitKind, pmWords, pmWrites, MMHQ, stChModel, MM_TYRE_DECAL, stDecMemo, stFitClashHq, stMgKey, ST, stLightKind, stLightPick, REAR);
const out = {}, one = () => { const e = Object.values(store)[0]; store = {}; return [e.put, e.drop.sort()]; };
WORDS = [OWN, T70, RIM, BUMP];
F.stMgPick(s, car, 'pmp', 'light_tint_rear', NONE); out.none = one();
F.stMgPick(s, car, 'pmp', 'bumper_f', '000000b2'); out.bumper = one();
F.stMgPickHq(s, car, TINT, num(NONE)); out.noneHq = one();
WORDS = [OWN, RIM];
F.stMgPick(s, car, 'pmp', 'light_tint_rear', T70); out.first = one();
WORDS = [OWN, TORQUE];
F.stMgPickHq(s, car, TINT, num(TORQUE2)); out.torque = one();
store = {'mg:lt:lr': {put: [T70]}}; WORDS = [OWN];
F.stMgPick(s, car, 'pmp', 'light_tint_rear', T70); out.light = Object.keys(store);
store = {'mg:lt:lr': {put: [T70]}};
F.stMgPickHq(s, car, TINT, num(T70)); out.lightHq = Object.keys(store);
store = {};
F.stMgPick(s, car, 'pmp', 'light_tint_rear', REAR); F.stMgPickHq(s, car, TINT, num(REAR)); out.rearNone = [took, Object.keys(store)];
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class MergeAgain(unittest.TestCase):
    def test_the_borrowed_part_of_the_list_goes(self):
        p = nodescript.run(['node', '-e', SCRIPT, str(APP)], capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr[-1500:])
        out = json.loads(p.stdout)
        self.assertEqual(out['none'], [['00000011'], ['00000070']])               # the 70 % tint is taken out
        self.assertEqual(out['noneHq'], [['00000011'], ['00000070']])
        self.assertEqual(out['bumper'], [['000000b2'], ['00000001', '000000b1']])  # its own bumper and the borrowed one
        self.assertEqual(out['first'], [['00000070'], []])                        # nothing else of the car is touched
        self.assertEqual(out['light'], ['mg:light_tint_rear'])                    # the pick under Lights goes
        self.assertEqual(out['lightHq'], ['mg:4660'])
        self.assertEqual(out['rearNone'], [[['lr', None], ['lr', None]], []])     # the game has no word for this None
        self.assertEqual(out['torque'], [['0000007f'], []])                       # several engine options stay side by side


if __name__ == '__main__':
    unittest.main()
