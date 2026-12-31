# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The preview uses the actual editor with an isolated, valid, synthetic example; never a player slot."""
import email.message
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest.mock import patch

import synth  # noqa: F401
import app
import editor_example as E
import featurelib as fl

ROOT = Path(__file__).resolve().parents[1]


class ExampleModels(unittest.TestCase):
    def test_preview_uses_the_running_build_even_when_the_upstream_version_differs(self):
        version = app.VERSION + '-dev.3'
        with patch.object(app.UPDATER, 'version', version):
            state = E.response(app, 'state', {})
        self.assertEqual(state['version'], version)
        self.assertEqual(state['update'], {'state': 'idle', 'current': version})
        self.assertTrue(state['editorExample'])

    def test_example_opens_as_a_normal_save_and_has_both_characters_and_real_garage_models(self):
        data = E.example_bytes()
        app.validate_recovery(data)
        slot = E.example_slot()
        self.assertEqual(app.slot_bytes(slot), data)
        self.assertGreater(len(E.response(app, 'garage', {})['vehicles']), 0)
        items = E.response(app, 'items', {})
        self.assertEqual({c['key'] for c in items['characters']}, {'lucia', 'jason'})
        self.assertTrue(all(c['problem'] is None for c in items['characters']))

    def test_character_look_options_use_the_real_reader_without_a_missing_look_error(self):
        looks = E.response(app, 'items', {})['charLooks']
        self.assertEqual(set(looks['characters']), {'lucia', 'jason'})
        for who, character in looks['characters'].items():
            with self.subTest(who=who):
                self.assertIsNone(character['problem'])
                self.assertEqual(character['now'], 'own')
                self.assertTrue(character['own']['records'])
        self.assertTrue({'mandy', 'vicki'} <= {p['id'] for p in looks['presets']['lucia']})

    def test_preview_world_uses_real_builder_season_and_news_readers(self):
        import newsapp, placed, season

        data = E.example_bytes()
        original = bytes(data)
        world = E.response(app, 'world', {})
        for reader in (placed, season, newsapp):
            with self.subTest(feature=reader.FEATURE):
                result = world.get(reader.FEATURE)
                self.assertEqual(result, reader.read(data))
                self.assertIsNone(result.get('problem'))
        self.assertEqual(world['builder']['items'], [])
        self.assertTrue(world['builder']['catalogue'])
        self.assertIn(world['season']['now'], season.SEASONS)
        self.assertGreater(world['news']['unread'], 0)
        self.assertEqual(data, original)

    def test_preview_builder_follows_the_selected_copy_even_if_its_list_is_missing(self):
        import placed

        source = E.example_bytes()
        item = {'k': 'container_long', 'p': [-2264, -1300, 4.1], 'r': [18, 0, 0]}
        changed, _ = placed.apply(source, {'items': [item]})
        for copy, available in [(changed, True), (E.container([(k, v) for k, v in E.sections(source).items() if k != placed.SEC]), False)]:
            with self.subTest(available=available), patch.object(E, '_private_slot', return_value={'_example_bytes': copy}):
                world = E.response(app, 'world', {}, private_root=Path('unused'))
                self.assertEqual(world['builder'], placed.read(copy))
                self.assertEqual(bool(world['builder']['problem']), not available)
                if available:
                    self.assertEqual(world['builder']['items'][0]['k'], item['k'])
        self.assertEqual(E.response(app, 'world', {})['builder']['items'], [])

    def test_every_editor_read_model_is_available_without_layout_errors(self):
        for path in ('slot', 'items', 'garage', 'stats', 'world', 'completion', 'trophies', 'missions', 'outfit-editor', 'mymods/char'):
            with self.subTest(path=path):
                result = E.response(app, path, {})
                self.assertFalse(result.get('errors'), result.get('errors'))
                self.assertIsNone(result.get('problem'))
                json.dumps(result)

    def test_advanced_npc_swap_reads_the_example_and_optional_static_catalogue(self):
        import mmchar
        current = E.response(app, 'mymods/char', {'file': ['private-slot']})
        self.assertEqual(current, mmchar.read(E.example_bytes()))
        self.assertEqual(set(current['characters']), {'lucia', 'jason'})
        self.assertTrue(current['models'])
        self.assertNotIn('catalogue', current)
        full = E.response(app, 'mymods/char', {'cat': ['1']})
        self.assertEqual(full.pop('catalogue'), mmchar.catalogue())
        self.assertEqual(full, current)

    def test_preview_readers_never_resolve_a_live_slot_session_or_user_file(self):
        class PrivateState(dict):
            def __getitem__(self, key): raise AssertionError('live state read: ' + key)
            def get(self, *args): raise AssertionError('live state read')
        with patch.object(app, 'STATE', PrivateState()), patch.object(app, 'CACHE', {}), \
             patch.object(app, 'CACHE_BUILDING', {}), \
             patch.object(app, 'slot_by_file', side_effect=AssertionError('live slot lookup')), \
             patch.object(app, 'ready_slots', side_effect=AssertionError('live save enumeration')):
            for path in ('state', 'slot', 'items', 'garage', 'stats', 'world', 'completion', 'trophies', 'missions', 'outfit-editor', 'mymods/char'):
                with self.subTest(path=path):
                    result = E.response(app, path, {'file': ['../../private-save']})
                    self.assertIsInstance(result, dict)
            self.assertTrue(all(key[0] == 'editor-example' for key in app.CACHE))

    def test_public_example_state_contains_no_bytes_paths_account_or_draft_storage_key(self):
        state = E.response(app, 'state', {})
        self.assertTrue(state['editorExample'])
        self.assertEqual(state['selectionId'], 'editor-example')
        for slot in state['slots']:
            for key in ('dir', 'account', 'draftKey', '_example_bytes'):
                self.assertNotIn(key, slot)
        json.dumps(state)

    def test_only_authenticated_local_mac_preview_uses_the_private_snapshot(self):
        import tempfile
        h = app.H.__new__(app.H)
        h.client_address = ('127.0.0.1', 12345)
        h.path = '/api/editor-example/state?file=../../unrelated'
        h.headers = email.message.Message()
        h.headers['Host'] = 'localhost'
        h._send = lambda code, payload: (code, payload)
        with tempfile.TemporaryDirectory() as td, patch.object(app, 'DATA', Path(td)), \
             patch.object(app, 'SHELL', 'macos/1.0'), patch.object(app, 'TOKEN', 'preview-test'), \
             patch.object(app, 'WEBEDIT', False), patch.object(app, 'CACHE', {}), \
             patch.object(app, 'slot_by_file', side_effect=AssertionError('live slot lookup')):
            source = Path(td) / 'private-preview.noindex' / 'SARC0002'
            source.parent.mkdir()
            source.write_bytes(E.example_bytes())
            self.assertEqual(h._get()[0], 403)
            h.headers['X-SaveGarage-Token'] = 'preview-test'
            for key, value in [('TOKEN', ''), ('SHELL', '')]:
                with patch.object(app, key, value):
                    self.assertEqual(h._get()[1]['slots'][0]['inner'], 'SARC0001')
            code, state = h._get()
            self.assertEqual(code, 200)
            self.assertFalse(state['readyToUpload'])
            if os.name == 'nt':
                # A simulated Mac shell cannot provide POSIX no-follow directory opens.
                self.assertEqual(state['slots'][0]['inner'], 'SARC0001')
                self.assertFalse(state['privatePreview'])
                self.assertNotIn(td, json.dumps(state))
                return
            self.assertEqual(state['slots'][0]['inner'], 'SARC0002')
            self.assertTrue(state['privatePreview'])
            self.assertNotIn(td, json.dumps(state))
            source.unlink()  # All readers must keep the same immutable snapshot.
            h.path = '/api/editor-example/garage'
            self.assertTrue(h._get()[1]['vehicles'])
            self.assertTrue(all(k[0] == 'editor-example' for k in app.CACHE))

    def test_missing_invalid_or_linked_preview_uses_builtin_example(self):
        import tempfile
        for kind in ('missing', 'invalid', 'linked'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                source = root / 'private-preview.noindex' / 'SARC0002'
                source.parent.mkdir()
                if kind == 'invalid':
                    source.write_bytes(b'broken')
                if kind == 'linked':
                    (root / 'other').write_bytes(E.example_bytes())
                    source.symlink_to(root / 'other')
                state = E.response(app, 'state', {}, private_root=root)
                self.assertEqual(state['slots'][0]['inner'], 'SARC0001')
                self.assertFalse(state.get('privatePreview'))

    def test_example_endpoint_never_accepts_a_post(self):
        h = app.H.__new__(app.H)
        h.client_address, h.path, h.command, h.request_version = ('127.0.0.1', 12345), '/api/editor-example/patch', 'POST', 'HTTP/1.1'
        h.requestline = 'POST /api/editor-example/patch HTTP/1.1'
        h.headers = email.message.Message(); h.headers['Host'] = 'localhost'
        h.rfile, h.wfile = io.BytesIO(b'{}'), io.BytesIO()
        with patch.object(app, 'TOKEN', ''): h.do_POST()
        head, _, body = h.wfile.getvalue().partition(b'\r\n\r\n')
        self.assertEqual(int(head.split()[1]), 403)
        self.assertEqual(json.loads(body)['error'], 'preview_read_only')

    def test_preview_controller_opens_the_real_app_instead_of_rendering_duplicate_cards(self):
        controller = (ROOT / 'ui/editor-preview.js').read_text('utf-8')
        self.assertIn('src="/?editor-example=1"', controller)
        self.assertNotIn('function card(', controller)
        self.assertNotIn('function gallery(', controller)
        self.assertNotIn('art/vehicles/', controller)
        self.assertNotIn('data-ep-item', controller)


@unittest.skipUnless(shutil.which('node'), 'node unavailable')
class ExampleTransport(unittest.TestCase):
    def test_examples_do_not_offer_local_creation_storage(self):
        js = (ROOT / 'ui/app.js').read_text('utf-8')
        start = js.index('  function creationButton(')
        script = js[start:js.index('\n  }', start)+4] + """
const assert = require('node:assert/strict'), S={editorPreview:false};
const T = t=>t, esc = t=>t;
globalThis.SGCreations={};
assert.match(creationButton(), /My creations/);
for (const flag of ['SG_EDITOR_EXAMPLE','SG_DEMO']) {
  globalThis[flag]=true;
  assert.equal(creationButton(),'');
  assert.equal(creationButton('vehicle','test'),'');
  globalThis[flag]=false;
}
S.editorPreview=true;
assert.equal(creationButton(),'');
"""
        subprocess.run([shutil.which('node')], input=script, text=True, timeout=30, check=True)

    def test_example_does_not_read_or_update_my_outfits(self):
        js = (ROOT / 'ui/app.js').read_text('utf-8')
        core = js[js.index('  async function myoLoad('):js.index('\n  }', js.index('  async function myoDo(')) + 4]
        script = core + """
const assert = require('node:assert/strict');
const S = {tab:'wardrobe'}, MYO = {}, window = {SG_EDITOR_EXAMPLE:true};
const calls = [], notices = [], T = x => x, toast = t => notices.push(t);
const myoHere = () => false, wdRender = () => {}, myoSays = x => x;
const api = async (path, body) => { calls.push([path, body]); return {outfits:[{name:'Private'}]}; };
(async () => {
 await myoLoad();
 assert.deepEqual(MYO.list, []);
 assert(!MYO.failed);
 assert.equal(await myoDo({op:'add'}), null);
 assert.equal(notices.length, 1);
 assert.deepEqual(calls, []);
 window.SG_EDITOR_EXAMPLE = false;
 await myoLoad();
 assert.equal(MYO.list[0].name, 'Private');
 assert.deepEqual(calls, [['/api/my-outfits', undefined]]);
})().catch(err => {console.error(err); process.exitCode = 1;});
"""
        p = subprocess.run([shutil.which('node')], input=script, text=True, capture_output=True, timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_only_a_loaded_example_stops_polling(self):
        js = (ROOT / 'ui/app.js').read_text('utf-8')
        start = js.index('  async function poll()')
        script = js[start:js.index('\n  }', start)+4] + """
const assert = require('node:assert/strict'), S = {failures: 0};
let polling = false, pollTimer = 0, calls = 0;
function pollNext() { pollTimer = ++calls; }
function onState(st) { S.state = st; }
async function api() { if (!calls) throw Error('offline'); return {editorExample: true}; }
(async () => {
  globalThis.SG_EDITOR_EXAMPLE = true;
  await poll();
  assert.equal(pollTimer, 1);
  await poll();
  assert.equal(pollTimer, 0);
  globalThis.SG_EDITOR_EXAMPLE = false;
  await poll();
  assert.equal(pollTimer, 2);
})();
"""
        subprocess.run([shutil.which('node')], input=script, text=True, timeout=30, check=True)

    def test_xbox_polls_keep_one_preview_without_replacing_controls(self):
        js = (ROOT / 'ui/app.js').read_text('utf-8')
        start = js.index('  function renderMain() {')
        render = js[start:js.index('\n  }', start) + 4]
        script = r"""
const assert = require('node:assert/strict'), handlers = {};
globalThis.window = {SGPlatformChoice: {getPlatform: () => 'xbox'}};
globalThis.document = {addEventListener: (type, fn) => { handlers[type] = fn; }};
require('./ui/editor-preview.js');
require('./ui/xbox-download.js');
const flow = window.SGXboxFlow, editorPreview = window.SGEditorPreview.create({});
flow.bind({refresh() {}, vodka: () => '<span data-vodka-entry></span>', request: async () => ({backups: []})});
const S = {state: {xboxCloud: {connected: true}}}, SIDE = [], xboxUI = () => true, viewFor = flow.getStep;
let html = '', writes = 0;
const main = {
  dataset: {},
  set innerHTML(value) { html = value; writes++; },
  insertAdjacentHTML(where, value) { assert.equal(where, 'afterbegin'); html = value + html; writes++; },
  querySelector(selector) { return html.includes(selector.slice(1, -1)) ? {} : null; }
};
RENDER
function poll() { flow.update(S.state); renderMain(); }
function check(step, previews) {
  flow.go(step);
  poll();
  assert(html.includes('data-sgxb-screen="' + step + '"'));
  assert.equal(html.includes('data-vodka-entry'), step === 'connect');
  const before = writes;
  for (let i = 0; i < 10; i++) poll();
  assert.equal((html.match(/data-editor-preview/g) || []).length, previews, step);
  assert.equal(writes, before, 'unchanged polls must leave focused controls in place');
}
check('connect', 1);
// 1.68 removed the experimental checkbox. Polling still preserves Continue.
assert(!html.includes('data-xbox-ack'));
assert.match(html, /data-xbox-action="next" *>Continue<\/button>/);
assert(html.includes('Keep a copy of your save before you send it back.'));
check('signin', 1);
check('download', 1);
check('operations', 0);
check('connect', 1);
""".replace('RENDER', render)
        p = subprocess.run([shutil.which('node')], cwd=ROOT, input=script, encoding='utf-8',
                           capture_output=True, timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_transport_routes_example_reads_blocks_all_writes_and_isolates_storage(self):
        script = """
const assert=require('node:assert/strict'), vm=require('node:vm');
const calls=[],originalStorage={sentinel:'personal'};
const window={fetch:async(url,options)=>{calls.push(String(url));return new Response('{}')},localStorage:originalStorage};
const ctx={window,URL,URLSearchParams,Request,Response,location:{search:'?editor-example=1',href:'http://localhost/',origin:'http://localhost'},document:{addEventListener(){}}};
vm.runInNewContext(SOURCE,ctx);
(async()=>{
assert(window.SG_EDITOR_EXAMPLE);
for(const url of ['/api/patch','/api/drafts','/api/console','/api/upload','/api/signout','/api/slot-note','/api/mymods/hq/download','https://discord.com/api/example'])
 assert.equal((await window.fetch(url,{method:'POST',body:'{}'})).status,403);
assert.equal(calls.length,0);
await window.fetch('/api/state?poll=1');assert.equal(calls[0],'http://localhost/api/editor-example/state?poll=1');
await window.fetch('/api/items?file=private');assert.equal(calls[1],'http://localhost/api/editor-example/items?file=private');
assert.equal((await window.fetch('/api/local-file?selectionId=private')).status,403);
assert.equal(calls.length,2);
await window.fetch('/api/items/catalog');assert.equal(calls.length,3);
await window.fetch('/api/charlooks/presets');assert.equal(calls[3],'/api/charlooks/presets');
await window.fetch('/api/mymods/char?file=private&cat=1');assert.equal(calls[4],'http://localhost/api/editor-example/mymods/char?file=private&cat=1');
assert.equal((await window.fetch('/api/mymods/char',{method:'POST'})).status,403);
assert.equal((await window.fetch('/api/garlic/stats')).status,403);
const check='/api/charlooks/hash?who=lucia&part=head&hash=12345678';
assert.equal((await window.fetch(check)).status,200);
assert.equal(calls[5],check);
assert.equal((await window.fetch(check,{method:'POST'})).status,403);
assert.equal((await window.fetch('/api/charlooks/hash/extra')).status,403);
assert.equal(calls.length,6);
// Search terms are built from the static NPC catalogue. The outfit library belongs to the owner.
assert.equal((await window.fetch('/api/garment-search')).status,200);
assert.equal(calls[6],'/api/garment-search');
for (const url of ['/api/garment-search/other','/api/my-outfits','/api/my-outfits?file=private'])
 assert.equal((await window.fetch(url)).status,403);
for (const url of ['/api/garment-search','/api/my-outfits'])
 assert.equal((await window.fetch(url,{method:'POST',body:'{}'})).status,403);
assert.equal(calls.length,7);
window.localStorage.setItem('sentinel','example');assert.equal(originalStorage.sentinel,'personal');
assert.equal(window.localStorage.getItem('sentinel'),'example');
})().catch(e=>{console.error(e);process.exitCode=1});
""".replace('SOURCE', json.dumps((ROOT / 'ui/editor-example-runtime.js').read_text('utf-8')))
        p = subprocess.run([shutil.which('node')], input=script, text=True, capture_output=True, timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_every_real_garage_subpage_has_its_intro_so_share_import_can_render(self):
        js = (ROOT / 'ui/app.js').read_text('utf-8')
        a = js.index('  const GA3_LEAD = {')
        source = js[a:js.index('  // the changes waiting', a)]
        script = "const assert=require('node:assert/strict');const GA3_SAVE='Save edits';\n" + source + "\n"
        script += "for(const id of ['mine','merge','trunks','add','police','special','props','share']) {assert(Array.isArray(GA3_LEAD[id]),id);assert(Array.isArray(GA3_LEAD[id][1]),id)}"
        p = subprocess.run([shutil.which('node')], input=script, text=True, capture_output=True, timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)
