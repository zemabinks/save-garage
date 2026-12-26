# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Save-free editor reference: no save parsing, ownership claims, session changes or POSTs."""
import copy
import email.message
import io
import json
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest.mock import patch

import synth  # noqa: F401 - engine imports
import app
import garage
from test_garage_upgrades import _make_garage_save

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui/app.js').read_text('utf-8')


def request(path):
    h = app.H.__new__(app.H)
    h.client_address, h.path, h.command, h.request_version = ('127.0.0.1', 50000), path, 'GET', 'HTTP/1.1'
    h.requestline = 'GET %s HTTP/1.1' % path
    h.headers = email.message.Message()
    h.headers['Host'] = 'localhost'
    h.rfile, h.wfile = io.BytesIO(), io.BytesIO()
    h.do_GET()
    head, _, body = h.wfile.getvalue().partition(b'\r\n\r\n')
    return int(head.split()[1]), json.loads(body)


def cut(start, end):
    i = JS.index(start)
    return JS[i:JS.index(end, i)]


class StaticCatalogue(unittest.TestCase):
    def test_catalogue_never_opens_or_manufactures_a_save(self):
        with patch.object(garage.fl, 'Save', side_effect=AssertionError('save parsed')), \
             patch.object(garage.gt, 'read', side_effect=AssertionError('tracker read')):
            out = garage.catalog()
        self.assertGreater(len(out['catalogue']), 300)
        self.assertEqual(len({m['model'] for m in out['catalogue']}), len(out['catalogue']))
        for m in out['catalogue']:
            self.assertNotIn('owned', m)
            self.assertNotIn('editionMissing', m)
        for key in ('vehicles', 'garages', 'tracker', 'size', 'problem'):
            self.assertNotIn(key, out)

    def test_catalogue_uses_the_editors_real_model_metadata(self):
        real = garage.read(_make_garage_save([{'model': 'chavosxs', 'spot': 0, 'key': 0x1001}]))
        expected = [{k: v for k, v in m.items() if k not in ('owned', 'editionMissing')}
                    for m in real['catalogue']]
        self.assertEqual(garage.catalog()['catalogue'], expected)
        # Default save reader still rejects missing input; the preview cannot weaken it.
        with self.assertRaises((TypeError, ValueError, garage.fl.FeatureError)):
            garage.read(None)

    def test_http_without_a_session_keeps_state_and_job_unchanged(self):
        state = {'console': None, 'paired': False, 'session': None, 'slots': [], 'readyToUpload': False}
        before = copy.deepcopy(state)
        job = {'status': 'idle'}
        with patch.object(app, 'TOKEN', ''), patch.object(app, 'STATE', state), \
             patch.object(app, 'JOB', job), patch.object(app, 'ITEM_CATALOG', {}), \
             patch.object(app, 'slot_bytes', side_effect=AssertionError('save accessed')):
            code, out = request('/api/garage/catalog')
            self.assertEqual(code, 200)
            self.assertGreater(len(out['catalogue']), 300)
            with patch.object(garage, 'catalog', side_effect=AssertionError('cache missed')):
                self.assertEqual(request('/api/garage/catalog'), (code, out))
        self.assertEqual(state, before)
        self.assertEqual(job, {'status': 'idle'})

    def test_catalogue_failure_is_an_error_and_can_be_retried(self):
        with patch.object(app, 'TOKEN', ''), patch.object(app, 'ITEM_CATALOG', {}):
            with patch.object(garage, 'catalog', side_effect=RuntimeError('unavailable')):
                self.assertEqual(request('/api/garage/catalog')[0], 500)
            self.assertEqual(request('/api/garage/catalog')[0], 200)


@unittest.skipUnless(shutil.which('node'), 'node unavailable')
class PreviewIsolation(unittest.TestCase):
    def node(self, script):
        p = subprocess.run([shutil.which('node')], input=script, text=True, capture_output=True, timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_api_blocks_every_post_in_preview_but_allows_catalogue_gets(self):
        self.node("const assert=require('node:assert/strict');let calls=[];const S={editorPreview:true};\n"
                  "const fetch=async(p,o)=>{calls.push([p,o]);return {ok:true,text:async()=>'{\"ok\":true}'}};\n" +
                  cut('  const GETS =', '\n  async function act(') + "\n(async()=>{\n"
                  "for(const path of ['/api/patch','/api/drafts','/api/console','/api/upload','/api/local-open']) {\n"
                  "await assert.rejects(api(path,{}),{code:'preview_read_only'}); }\n"
                  "await assert.rejects(api('/api/local-open',new Blob(['x'])),{code:'preview_read_only'});\n"
                  "assert.equal(calls.length,0);assert.deepEqual(await api('/api/garage/catalog'),{ok:true});\n"
                  "S.editorPreview=false;await api('/api/network',{});assert.equal(calls.length,2);\n"
                  "assert.equal(calls[1][1].method,'POST');})().catch(e=>{console.error(e);process.exitCode=1});")

    def test_preview_delegates_only_check_and_boolean_preference_to_host(self):
        self.node("""
const assert = require('node:assert/strict');
const S = {editorPreview:true, state:{update:{auto:true, current:'1', status:'current'}}};
let calls=[], fail=false;
const fetch=async (path,options)=>{
  const body=JSON.parse(options.body); calls.push([path,body]);
  const result=fail?{error:'config_write'}:{auto:body.auto??false,status:'checking',current:'1'};
  return {ok:!fail,text:async()=>JSON.stringify(result)};
};
let renders=0;
function renderUpdate(){renders++}
""" + cut('  const GETS =', '\n  async function act(') +
                  cut('  function checkPreferences(', '\n  function renderUpdate()') + """
(async()=>{
 assert.equal(checkPreferences().auto,true);
 for(const bad of [null, 1, 'true', {}, {auto:true,skip:'1'}, {path:'/api/update/install'}])
   await assert.rejects(changeUpdateChecks(bad));
 for(const path of ['/api/update/install','/api/update/restart','/api/update/settings','/api/update/check','/api/patch'])
   await assert.rejects(api(path,{auto:true}),{code:'preview_read_only'});
 assert.equal(calls.length,0);
 await changeUpdateChecks(false);
 assert.equal(checkPreferences().auto,false);
 assert.equal(S.state.update.auto,false);
 await changeUpdateChecks();
 assert.deepEqual(calls,[['/api/update/settings',{auto:false}],['/api/update/check',{}]]);
 fail=true;
 await assert.rejects(changeUpdateChecks(true),{code:'config_write'});
 assert.equal(checkPreferences().auto,false);
 assert.equal(renders,2);
})().catch(e=>{console.error(e);process.exitCode=1});
""")

    def test_enter_and_leave_preserve_the_real_session_selection_and_drafts(self):
        self.node("const assert=require('node:assert/strict');const S={editorPreview:false,manualView:'connect',"
                  "mainKey:'old',tab:'money',slot:'synthetic',drafts:{synthetic:{money:{amount:45}}},"
                  "state:{hasSession:true,slots:[{file:'synthetic'}]}};const before=JSON.stringify(S);\n"
                  "let rendered=0;const renderRoute=()=>rendered++, renderMain=()=>{},renderPending=()=>{},"
                  "renderJob=()=>{},main={focus:()=>{}};\n" +
                  cut('  function setEditorPreview(', '\n  const editorPreview =') +
                  "\nsetEditorPreview(true);assert.equal(S.editorPreview,true);setEditorPreview(false);"
                  "S.mainKey='old';assert.equal(JSON.stringify(S),before);assert.equal(rendered,2);")

    def test_preview_has_an_edit_route_without_changing_normal_auth_gating(self):
        self.node("const assert=require('node:assert/strict');const S={editorPreview:true};const xboxUI=()=>false;"
                  "const SIDE=[];const mustSignIn=st=>!st.garlic?.signedIn;const sentBack=()=>false;\n" +
                  cut('  function flowView(', '\n  // ---- a new version') +
                  "\nconst st={console:null,paired:false,hasSession:false};assert.equal(flowView(st),'edit');"
                  "assert.equal(available('edit',st),true);assert.equal(available('send',st),false);"
                  "S.editorPreview=false;assert.equal(flowView(st),'connect');assert.equal(available('edit',st),false);")
