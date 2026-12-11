# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The no-save editor must expose the same navigation and special catalogues as the real editor."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest.mock import patch

import synth  # noqa: F401
import app
import barber
import garage
from test_editor_preview import request
from test_garage_upgrades import _make_garage_save

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui/app.js').read_text('utf-8')


def cut(start, end):
    i = JS.index(start)
    return JS[i:JS.index(end, i)]


class CompleteReference(unittest.TestCase):
    def test_all_dedicated_garage_catalogues_are_preserved(self):
        expected = garage.read(_make_garage_save([{'model': 'chavosxs', 'spot': 0, 'key': 0x1001}]))
        with patch.object(garage.fl, 'Save', side_effect=AssertionError('a save was opened')):
            actual = garage.catalog()
        for key in ('special', 'standouts', 'policeLooks', 'sirens', 'upgrades', 'plates'):
            self.assertEqual(actual[key], expected[key], key)
        self.assertEqual(actual['editionCars'], [{k: v for k, v in e.items() if k != 'owned'}
                                                 for e in expected['editionCars']])
        self.assertEqual(actual['properties'], [{k: v for k, v in p.items() if k not in ('owned', 'layoutOk', 'catalog', 'removal')}
                                                for p in expected['properties']])
        self.assertTrue(all('removal' not in p for p in actual['properties']))
        for key in ('special', 'standouts', 'editionCars', 'policeLooks', 'properties'):
            self.assertTrue(actual[key], key)
            self.assertTrue(all('owned' not in e for e in actual[key]), key)

    def test_barber_reference_is_the_actual_offer_without_reading_a_save(self):
        state = {'session': None, 'slots': []}
        with patch.object(app, 'TOKEN', ''), patch.object(app, 'STATE', state), \
             patch.object(app, 'ITEM_CATALOG', {}), \
             patch.object(barber.fl, 'Save', side_effect=AssertionError('a save was opened')):
            code, data = request('/api/barber/catalog')
        self.assertEqual(code, 200)
        self.assertEqual(data, barber._offer())
        self.assertTrue(data['lucia']['style'])
        self.assertTrue(data['jason']['beard'])
        self.assertEqual(state, {'session': None, 'slots': []})


@unittest.skipUnless(shutil.which('node'), 'node unavailable')
class NavigationParity(unittest.TestCase):
    def node(self, script):
        p = subprocess.run([shutil.which('node')], input=script, text=True, capture_output=True, timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_garage_preview_reuses_all_normal_menu_labels_order_and_markup(self):
        self.node("const assert=require('node:assert/strict');let reads=0;"
                  "const data={catalogue:[],properties:[],editionCars:[{}],standouts:[{}],special:[{}],policeLooks:[]};"
                  "const S={editorPreview:false,garage:{test:data},ga:{}};const nf=new Intl.NumberFormat('en');"
                  "const esc=String,T=String,ic=()=>'',GA_EXP=new Set();"
                  "const gaIndex=()=>({models:[]}),gaDraft=()=>{reads++;return{add:{},give:{},moves:[]}},"
                  "gaExpOn=()=>false,gaClassSpecial=()=>false,gaBare=()=>false,gaTarget=()=>false,"
                  "geCars=()=>[],gaSirenOk=()=>false;\n" +
                  cut('  function gaSubTabs(s, plan, sub) {', '\n  // the tracker removal') +
                  "\nconst labels=html=>[...html.matchAll(/class=\"ga-tab-lbl\">([^<]+)/g)].map(m=>m[1]);"
                  "const real=gaSubTabs({file:'test'},null,'special');assert(reads>0);reads=0;S.editorPreview=true;"
                  "const preview=gaSubTabs({catalogueReference:data},null,'special');"
                  "assert.deepEqual(labels(preview),labels(real));"
                  "assert.deepEqual(labels(preview),['Your garages','Car Editor Studio','Trunks',"
                  "'Add a car','Police & emergency','Edition & Special','Garages and properties','Share & import']);"
                  "assert(labels(preview).includes('Edition & Special'));assert(preview.includes('ga-tab-special'));"
                  "assert(preview.includes('data-act=\"ga-sub\"'));assert(preview.includes('—')); assert.equal(reads,0);")

    def test_wardrobe_preview_reuses_all_six_normal_submenus_without_draft_reads(self):
        self.node("const assert=require('node:assert/strict');let reads=0;"
                  "const S={editorPreview:false,wd:{who:'lucia'}};const WDX={byId:new Map()};"
                  "const nf=new Intl.NumberFormat('en'),esc=String,T=String,ic=()=>'',WD_STYLE_SET=new Set();"
                  "const draftOf=()=>{reads++;return{}},wdOffered=()=>[],wdPicks=()=>[],ttPicked=()=>0,"
                  "ofOpen=()=>[],ofPicks=()=>[],ofClears=()=>[],ofChar=()=>null,ggCountWho=()=>0,"
                  "wdToolsCount=()=>({avail:0,staged:0}),bbStaged=()=>0,nlStaged=()=>0,clStaged=()=>0;\n" +
                  cut('  function wdSubTabs(s, gunsHere, sub) {', '\n  // ---- 1.53.0 redesign of Wardrobe and gear') +
                  "\nconst labels=html=>[...html.matchAll(/class=\"ga-tab-lbl\">([^<]+)/g)].map(m=>m[1]);"
                  "const real=wdSubTabs({file:'test'},[],'clothing');assert(reads>0);reads=0;S.editorPreview=true;"
                  "const preview=wdSubTabs(null,[],'clothing');assert.deepEqual(labels(preview),labels(real));"
                  "assert.equal(labels(preview).length,6);assert(preview.includes('wd-tab-editor'));"
                  "assert(preview.includes('wd-tab-barber'));assert(preview.includes('wd-tab-tools'));assert.equal(reads,0);")

    def test_counts_never_create_or_inspect_a_draft_while_previewing(self):
        self.node("const S={editorPreview:true};const draftOf=()=>{throw Error('draft read')};\n" +
                  cut('  function renderCounts() {', '\n  //',) + '\nrenderCounts();')

    def test_clothing_reference_includes_the_editors_phone_hair_cosmetic_and_tattoo_items(self):
        self.node("const assert=require('node:assert/strict');"
                  "const reference={garments:[{id:'base',readable:'Reference shirt',cat:'tops',who:['jason']}]};"
                  "const api=async()=>reference;const original=JSON.stringify(reference);"
                  "const editorPreviewItems=async()=>['hair','cosmetics','tattoos','phone','weapons'].map(cat=>"
                  "({id:cat,name:cat+' item',cat,c:'LJ',tg:['edited'],wb:cat==='phone'?['NPC']:undefined}));\n"
                  "const callback=({" + cut('    clothes: async () => {', '    view3d:') + "}).clothes;\n"
                  "(async()=>{const result=await callback();"
                  "assert.deepEqual(result.garments.map(g=>g.id).sort(),['base','cosmetics','hair','phone','tattoos']);"
                  "assert.deepEqual(result.garments.find(g=>g.id==='phone').who,['lucia','jason']);"
                  "assert.deepEqual(result.garments.find(g=>g.id==='phone').wb,['NPC']);"
                  "assert.equal(JSON.stringify(reference),original);})().catch(e=>{console.error(e);process.exitCode=1});")

    def test_selected_section_is_revealed_in_a_narrow_menu_without_vertical_scrolling(self):
        source = (ROOT / 'ui/editor-preview.js').read_text('utf-8')
        start = source.index('    function revealTabs(host)')
        helper = source[start:source.index('    function draw()', start)]
        self.node("const assert=require('node:assert/strict');let reads=0;"
                  "const nav={scrollLeft:0,getBoundingClientRect:()=>({left:16,right:374}),"
                  "querySelector:()=>({getBoundingClientRect:()=>({left:607-nav.scrollLeft,right:704-nav.scrollLeft})})};"
                  "const host={querySelectorAll:()=>[nav]};\n" + helper +
                  "\nrevealTabs(host);assert.equal(nav.scrollLeft,330);"
                  "const selected=nav.querySelector().getBoundingClientRect();assert(selected.left>=16&&selected.right<=374);"
                  "revealTabs(host);assert.equal(nav.scrollLeft,330);")
