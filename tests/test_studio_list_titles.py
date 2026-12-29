"""Studio's standard and library menus must agree on part-list names."""
from pathlib import Path
import shutil
import subprocess
import unittest


APP = (Path(__file__).resolve().parents[1] / 'ui' / 'app.js').read_text(encoding='utf-8')


def section(start, end):
    return APP[APP.index(start):APP.index(end, APP.index(start))]


@unittest.skipUnless(shutil.which('node'), 'requires Node')
class StudioListNames(unittest.TestCase):
    def run_js(self, checks):
        labels = section("  // a slot's name on the page", '  // HANDLING IN PLAIN NAMES:')
        hq = section('  const stCarbonNameHq =', '  function stChDraws(')
        routing = section('    const routed = x => {', '    let roofPanel;')
        subprocess.run(['node'], text=True, check=True, input=labels + hq + routing + r"""
const assert = require('node:assert/strict');
const T = String, geSlotLabel = sl => sl.label || sl.slot;
const id = 0x1c85a733, other = 0xc0ffee00;
const sl = (slot, label='') => ({slot, label, extra:true, hash:/^[a-f0-9]{8}$/.test(slot)});
let on = false;
const model = '16186345', mmHqOn = () => on;
const MMHQ = {state:'ok', cars:{[model]:model}, data:{}};
const full = sl('1c85a733');
const show = x => stSlotText(x, model);
""" + checks)

    def test_standard_titles_even_without_a_library(self):
        self.run_js(r"""
assert.equal(show(full), 'Full Body Graffiti');
assert.equal(show(sl('4acff0eb')), 'Interior seat props');
assert.equal(show(sl('35c7e31d')), 'Door handle finish');
assert.equal(show(sl('77eb1976')), 'Windscreen wiper finish');
assert.equal(show(sl('interior_shifter_head')), 'Gear knob');
assert.equal(show(sl('2964c66a')), 'Police light pattern');
assert.equal(show(sl('6bb95519')), 'Siren sound');
assert.equal(show(sl('35c7e31d','Special finish')), 'Special finish');
assert.equal(show(sl('c0ffee00')), 'Unnamed list c0ffee00');
assert.equal(show(sl('c0ffee00','0xc0ffee00')), 'Unnamed list c0ffee00');
assert.equal(show(sl('c0ffee00','Optional equipment')), 'Optional equipment');
assert.equal(show({slot:'lights_rims',label:'Rim lights'}), 'Rim lights');
assert.equal(show({slot:'lights_rims_rear',label:'Rear rim lights'}), 'Rear rim lights');
""")

    def test_current_model_only_and_no_stale_names_after_switching(self):
        self.run_js(r"""
const miss = sl('c0ffee00');
MMHQ.data.other = {opts:{categories:[{id:other,label:'Another car'}]}};
MMHQ.data[model] = {opts:{categories:[{id:id,label:'Body artwork'},
  {id:other,label:'Unnamed parts c0ffee00'}]}, parts:{categoryNames:{[other]:'Door badges'}}};
on = true;
assert.equal(show(full), 'Body artwork');
assert.equal(show(miss), 'Door badges');
MMHQ.state = 'wait';
assert.equal(show(miss),'Unnamed list c0ffee00');
MMHQ.state = 'ok';
assert.equal(show(sl('c0ffee00','Factory hardware')), 'Factory hardware');
assert.equal(show(sl('c0ffee01')), 'Unnamed list c0ffee01');
on = false;
assert.equal(show(miss),'Unnamed list c0ffee00');
assert.equal(show(full),'Full Body Graffiti');
on = true;
MMHQ.data[model] = {failed:true};
assert.equal(show(miss),'Unnamed list c0ffee00');
MMHQ.data[model] = {opts:{categories:[{id:other,label:'Rack'}]}};
assert.equal(show(miss),'Rack');
delete MMHQ.data[model];
assert.equal(show(miss),'Unnamed list c0ffee00');
""")

    def test_native_titles_for_hidden_groups_and_old_search_indexes(self):
        self.run_js(r"""
const name = (label, alt) => stChTxt(label, other, null, model, alt);
assert.equal(name('Unnamed parts c0ffee00','Light guards'),'Light guards');
assert.equal(name('Unnamed list c0ffee00','Badges'),'Badges');
assert.equal(name('','Badges'),'Badges');
assert.equal(name('#c0ffee00','Badges'),'Badges');
assert.equal(name('c0ffee00','Badges'),'Badges');
assert.equal(name('Custom badges','Do not use'),'Custom badges');
assert.equal(name('Unnamed parts c0ffee00','Unnamed list c0ffee00'),'Unnamed parts c0ffee00');
assert.equal(name('Unnamed parts c0ffee00',{}),'Unnamed parts c0ffee00');
assert.equal(stChTxt('Unnamed parts 1466f110',0x1466f110),'Front windscreen tint');
assert.equal(stChTxt('Unnamed parts 830f093e',0x830f093e),'Vehicle property tag');
assert.equal(stChTxt('Used for idenfiticaition features',0x57f3c1f7),'Vehicle identification presets');
assert.equal(stChTxt('Custom name',0x57f3c1f7),'Custom name');
assert.equal(stChTxt('Unnamed parts 1466f110',0x1466f110,73),'Unnamed parts 1466f110');
assert.equal(stChTxt('Interior wear state 2',0x2c29ea96,1),'Tire wear state 2');
""")


    def test_multi_use_legacy_titles_are_scoped_by_category(self):
        self.run_js(r"""
const title = (id,name) => stChTxt(name,id,null,model);
assert.equal(title(0x4fdcec19,'Wheel Rim 1 Paint Type'), 'Rim 1 reflected highlight');
assert.equal(title(0xb4e0aa5f,'Wheel Rim 1 Paint Type'), 'Wheel Rim 1 Paint Type');
assert.equal(title(0x4fdcec19,'Special rim finish'), 'Special rim finish');
assert.equal(stChTxt('Wheel Rim 1 Paint Type',0x4fdcec19,23),'Wheel Rim 1 Paint Type');
assert.equal(title(0x46268fee,'Livery'), 'Body livery');
assert.equal(title(0x607f6345,'Livery'), 'Livery');
const scale = 'UNIFIER FOR SIDEWALL HEIGHTS';
assert.deepEqual([0x142f3ecc,0x9ff02482,0xfd903eb7].map(x=>title(x,scale)),
  ['Front rim scale','Rear rim scale','Rim scale']);
assert.equal(title(0x54321000,scale),scale);
const sets = (ids,name) => new Set(ids.map(id=>title(id,name))).size;
assert.equal(sets([0x8a2d1486,0xf8451dd4],'Wheel Center Detail'),2);
assert.equal(sets([0x12e67559,0x24976c6b,0x90f3c780,0x9128a436,0x9d8534a4],
  'REAR WINDSCREEN HEIGHT STICKER CONTROL'),5);
assert.equal(sets([0x56e673e1,0xa4a1d57e],'Suspension Coil/Spring Respray'),2);
assert.equal(show({slot:'respray_wheel_brake_caliper',label:'Brake calipers'}),'Brake calipers · Finish');
assert.equal(show({slot:'calipers',label:'Brake calipers'}),'Brake calipers');
""")

    def test_promoted_and_hidden_lists_show_the_full_open_title(self):
        self.run_js(r"""
const ST={cat:'more'}, car={model}, covered=new Map([[id,{sl:full}]]);
const item={id,label:'Full Body Graffiti',c:{label:'Full Body Graffiti'},group:'livery.liveries'};
assert.equal(chShort(routed(item)),item.label);
assert.equal(routed(item).alias,item.label);
assert.equal(routed({...item,label:'Custom graphics'}).label,'Custom graphics');
const renamed={...item,id:other,label:'Manufacturer emblems',c:{label:'Unnamed parts c0ffee00'}};
assert.equal(chShort(routed(renamed)),'Manufacturer emblems');
ST.cat='paint';
assert.equal(chShort({...renamed,label:'Spoiler stickers',group:'livery.stickers'}),'Spoiler stickers');
covered.set(other,{sl:sl('c0ffee00','Factory hardware')});
assert.equal(routed(renamed).label,'Factory hardware');
assert.equal(routed(renamed).alias,'Manufacturer emblems');
assert.equal(renamed.label,'Manufacturer emblems');
""")
