"""Portable appearance data must not carry draft permissions or identify the save."""
from pathlib import Path
import shutil
import subprocess
import unittest

import synth
import app
import test_outfit_editor as editor
import test_outfits as fixtures

ROOT = Path(__file__).resolve().parents[1]


class CharacterPresets(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_selective_merge_and_untrusted_input(self):
        subprocess.run(['node', '-e', r"""
const assert = require('node:assert/strict');
const cp = require('./ui/character-presets.js');
const share = require('./ui/outfitshare.js');
const source = {barber:{lucia:{style:'0123abcd'},jason:{beard:'deadbeef'}},
  eyeColour:{lucia:{kit:'4567abcd'}},charLooks:{lucia:{shape:{'11223344':'55555555'}}},
  tattoos:{a:{owner:'lucia',op:'add',item:'11111111'}},world:{teleport:123},file:'private'};
const offered = {barber:{characters:[{key:'lucia'}],offer:{lucia:{style:[{id:'0123abcd'}]}}},
  eyeColour:{lucia:{on:true,offer:[{hash:'4567abcd'}]}},
  tattoos:{characters:{lucia:{have:{'11111111':{}}}}},
  charLooks:{characters:{lucia:{}},sliders:[{id:'11223344',opts:[[0.5,'55555555']]}]}};
const outfit = {kits:[['1234abcd','44e21c90']],label:'cbe62f7c',flag:0};
const p = cp.capture('lucia', 'Look', offered, source, outfit, share);
assert.equal(Object.keys(p.parts).length,5);
assert.doesNotMatch(JSON.stringify(p),/private|deadbeef|world|experimental|allow|slots/);
assert.deepEqual(cp.parse(JSON.stringify(p),share),p);
const draft = {charLooks:{lucia:{shape:{'11223344':''}}},barber:{jason:{style:'4567abcd'}},money:{bank:99}};
const before = JSON.stringify(draft);
const ctx = {who:'lucia',draft,items:offered,experimental:true,slot:'1234abcd',fit:o=>o,share};
const patch = cp.plan(p,['hair','outfit'],ctx);
assert.equal(patch.barber.lucia.style,'0123abcd');
assert.deepEqual(patch.barber.jason,draft.barber.jason);
assert.equal(patch.outfitEditor.lucia.slots['1234abcd'].kits[0][0],'1234abcd');
assert.equal(patch.charLooks,undefined);
assert.equal(patch.eyeColour,undefined);
assert.equal(patch.money,undefined);
assert.equal(JSON.stringify(draft),before);
for (const part of Object.keys(p.parts)) assert.throws(()=>cp.plan(p,[part],{...ctx,experimental:false}));
for (const bad of [{who:'jason'},{slot:''},{items:{}},{draft:{storyHair:{lucia:{style:'bbbbbbbb'}}}}])
  assert.throws(()=>cp.plan(p,['hair','outfit'],{...ctx,...bad}));
assert.throws(()=>cp.plan(p,['eyes'],{...ctx,items:{}}));
for (const parts of [{...p.parts,raw:{}},{hair:{style:'not-a-kit'}},{hair:{style:'00000000',beardReset:true}},
  {body:{'12345678':'bad'}},{tattoos:['aaaa1111','aaaa1111']},{outfit:'<script>'},{}])
  assert.throws(()=>cp.parse(JSON.stringify({...p,parts}),share));
assert.throws(()=>cp.parse(JSON.stringify({...p,file:'path'}),share));
assert.throws(()=>cp.parse(' '.repeat(65537)+JSON.stringify(p),share));
"""], cwd=ROOT, check=True)

    def test_dry_run_uses_the_engine_and_keeps_source_bytes(self):
        blob = fixtures.save()
        slot = {'file': 'test', '_example_bytes': blob}
        self.assertFalse(app.character_preview(slot, {'raw': []})['ok'])
        self.assertFalse(app.character_preview(slot, {'barber': {'lucia': {'style': 'no'}}})['ok'])
        self.assertFalse(app.character_preview(slot, {'eyeColour': {'lucia': {'kit': '4567abcd'}}})['ok'])
        self.assertEqual(slot['_example_bytes'], blob)

    def test_outfit_dry_run_changes_only_the_copy(self):
        blob = fixtures.save(app=editor.wearing([(0x5de8bb60, editor.BASE)]))
        slot = {'file': 'test', '_example_bytes': blob}
        look = {'label': 'cbe62f7c', 'flag': 0, 'kits': [['5de8bb60','44e21c90'], ['020ebcbf','44e21c90']]}
        edits = {'outfitEditor': {'jason': {'slots': {'563e915a': look}}}}
        self.assertEqual(app.character_preview(slot, edits), {'ok': True, 'changed': True})
        self.assertIs(slot['_example_bytes'], blob)
        self.assertTrue(editor.slot_of(blob, 'jason', editor.EMPTY_J)['empty'])
