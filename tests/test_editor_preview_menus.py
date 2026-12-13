# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The no-save editor must expose the same navigation and special catalogues as the real editor."""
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

    def test_counts_never_create_or_inspect_a_draft_while_previewing(self):
        self.node("const S={editorPreview:true};const draftOf=()=>{throw Error('draft read')};\n" +
                  cut('  function renderCounts() {', '\n  //',) + '\nrenderCounts();')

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
