"""The real Xbox page and editor bridge, with two browser tabs' jobs and no network."""
import json
from pathlib import Path
import shutil
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nodescript

UI = Path(__file__).resolve().parents[1] / 'ui'


@unittest.skipUnless(shutil.which('node'), 'Node is not installed')
class SendPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        js = (UI / 'app.js').read_text('utf-8')
        start = js.index('  window.SGXboxFlow.bind({')
        bind = js[start:js.index('\n  });', start)] + '\n  });'
        script = r"""
const handlers = {}, unhandled = [];
process.on('unhandledRejection', e => unhandled.push(String(e)));
globalThis.window = {crypto:{randomUUID:()=> '21609ae8-426f-46a1-a177-46bf450e3007'},SGPlatformChoice: {getPlatform: () => 'xbox'}, confirm: () => true};
globalThis.document = {addEventListener: (k, f) => handlers[k] = f, documentElement: {lang:'en'}};
%s
const F = window.SGXboxFlow, main = {dataset:{}, innerHTML:'', querySelector:()=>null};
const renderMain = () => F.renderInto(main);
const T = s => s, ERR = {}, platErr = c => c, renderStatus = () => {}, renderRoute = () => {}, renderPending = () => {};
const running = () => false, draftList = x => x, draftOf = () => ({money:[{newValue:777}]});
let dirty = true, mode, writes, reads, job, late;
const dirtySlots = () => dirty ? [{file:'slot-1'}] : [];
const cloud = () => ({editorActive:true, connected:true, batch:'download', pending:0, transfer:{status:'verified'}});
const S = {state:{selectionId:'selection', xboxCloudSession:'download', xboxCloud:cloud(), job:{id:3,status:'done'}}};
async function api(path, body) {
  if (path === '/api/patch-many') {
    job = {id:4, kind:'patch', status:'done'};
    if (mode === 'rejected') job = {...job,status:'error',error:{code:'bad_slot',detail:'draft rejected'}};
    if (mode === 'different') job = {id:5,kind:'download',status:'done'};
    if (mode === 'skipped') job.skipped = [{file:'slot-1',code:'save_autosave_too_big'}];
    if (mode === 'empty') return null;
    return {job:4};
  }
  if (path === '/api/xbox-cloud/upload') {
    writes.push(body);
    job = {id:5,kind:'xbox-upload',status:'done'};
    if (mode === 'dropped' || mode === 'otherTab') {
      job.target = {xboxRequest:mode === 'otherTab' ? 'someone-else' : body.requestId};
      throw new Error('no reply to POST');
    }
    if (mode === 'lateOk' || mode === 'lateFail') {
      job.target = {xboxRequest:body.requestId};
      return new Promise((resolve,reject) => {late = {resolve,reject};});
    }
    if (mode==='reused') job.target={xboxRequest:'other-tab'};
    return {job:5};
  }
  if (path.startsWith('/api/state')) {
    if(mode === 'lag' && !reads++)return {...S.state,job:{id:3,status:'done'}};
    const result = {...S.state, job, selectionId: mode === 'selection' ? 'different' : 'selection'};
    if (mode === 'dropped' || mode === 'otherTab') {
      if (job.kind === 'xbox-upload') {
        dirty=false;
        result.xboxCloud={...cloud(),pending:0, sent:true,transfer:{status:'verified',id:'this-write'}};
      }
    }
    return result;
  }
  throw Error(path);
}
%s
const click = () => handlers.click({target:{closest:s=>s.includes('data-xbox-action')?
  {dataset:{xboxAction:'send-edits'}, disabled:false}:null}, preventDefault(){}, stopImmediatePropagation(){}});
const settle = () => new Promise(resolve => setImmediate(resolve));
globalThis.setTimeout = cb => setImmediate(cb);
(async()=>{
  const results = {};
  F.update(S.state); F.go('send');
  results.again = main.innerHTML;
  for (mode of ['different','selection','skipped','rejected','empty','lag','normal','dropped','otherTab','reused']) {
    dirty=true; F.update(S.state); F.go('send'); writes = []; reads = 0;
    click(); click();
    for(let i=0;i<8;i++)await settle();
    results[mode] = {writes, html:main.innerHTML};
  }
  // The job can be over before the local response to Send arrives. A status
  // for another tab or another action must not stand in for our own reply.
  for (mode of ['lateOk','lateFail']) {
    dirty=true; F.update(S.state); F.go('send'); writes=[]; late=null;
    click(); click();
    for(let i=0;i<8;i++)await settle();
    const seen={writes};
    dirty=false;
    const poll=async j=>{
      F.update({...S.state,job:j});
      renderMain();
      for(let i=0;i<8;i++)await settle();
      return main.innerHTML;
    };
    seen.otherTab=await poll({...job,target:{xboxRequest:'other'}});
    seen.otherAction=await poll({...job,kind:'xbox-restore'});
    if (mode==='lateFail') job={...job,status:'error',error:{code:'xbox_cloud_changed'}};
    seen.before=await poll(job);
    if(mode==='lateFail') late.resolve({job:5}); else late.reject(new Error('late disconnect'));
    for(let i=0;i<8;i++)await settle();
    seen.after=main.innerHTML;
    results[mode]=seen;
  }
  dirty = false;
  F.update({xboxCloud:{...cloud(),pending:1,canRestore:true,transfer:{status:'verified',refreshFailed:true}}});
  F.go('send'); results.refreshFailed = main.innerHTML;
  for (const [label,transfer] of Object.entries({
    sent:{status:'verified'}, restored:{status:'verified',restore:true},
    putBack:{status:'verified',restore:true,putBack:'old'}, failed:{status:'error'}
  })) {
    F.update({xboxCloud:{...cloud(),sent:true,transfer},job:{id:5,status:'done'}});
    F.go('send'); results[label] = main.innerHTML;
  }
  results.progress = {};
  for(const stage of ['xbox_preparing','xbox_connecting','xbox_backing_up','xbox_uploading','xbox_verifying','xbox_finishing']) {
    F.update({xboxCloud:{...cloud(),transfer:{status:'running'}},job:{id:6,kind:'xbox-upload',stage,status:'running',elapsed:65}});
    F.go('send'); results.progress[stage] = main.innerHTML;
  }
  results.unhandled = unhandled;
  console.log(JSON.stringify(results));
})().catch(e=>{console.error(e);process.exitCode=1;});
""" % ((UI / 'xbox-download.js').read_text('utf-8'), bind)
        result = nodescript.run(['node', '-e', script], capture_output=True, text=True)
        if result.returncode:
            raise AssertionError(result.stderr)
        cls.out = json.loads(result.stdout)

    def test_reopening_during_a_send_shows_it_without_requesting_anything(self):
        script = r"""
const assert = require('node:assert/strict');
function openPage(kind, status = 'running', platform = 'xbox') {
  const window = {SGPlatformChoice:{getPlatform:()=>platform}}, document = {addEventListener(){}};
  %s
  const flow = window.SGXboxFlow, st = {job:{id:3, kind, status}, xboxCloud:{supported:true}};
  flow.bind({refresh(){}, request(){throw Error('reopening must not submit a request')}});
  flow.update(st);
  const first = flow.getStep();
  flow.go('operations');
  flow.update(st);
  assert.equal(flow.getStep(),'operations');
  return first;
}
for (const kind of ['xbox-upload','xbox-restore','xbox-putback']) {
  assert.equal(openPage(kind),'send');
  assert.equal(openPage(kind,'done'),'connect');
  assert.equal(openPage(kind,'running','ps5'),'connect');
}
for (const kind of ['patch','xbox-download','upload']) assert.equal(openPage(kind),'connect');
""" % (UI / 'xbox-download.js').read_text('utf-8')
        result = nodescript.run(['node', '-e', script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_percentage_note_is_on_a_verified_send_only(self):
        from test_xbox_helper_160 import PCT_NOTE
        self.assertIn(PCT_NOTE, self.out['sent'])
        for case in ('failed', 'restored', 'putBack', 'again'):
            self.assertNotIn(PCT_NOTE, self.out[case])

    def test_send_is_the_last_step_and_success_is_not_a_second_warning(self):
        for case in ('sent', 'failed', 'restored', 'putBack', 'again'):
            self.assertNotIn('>Next</button>', self.out[case])
            self.assertIn('>Previous</button>', self.out[case])
        self.assertNotIn('Nothing new to send:', self.out['sent'])
        self.assertIn('Your local copy couldn’t be updated.', self.out['refreshFailed'])

    def test_second_draft_can_be_sent(self):
        self.assertIn('data-xbox-action="upload" >', self.out['again'])
        self.assertNotIn('Sent and checked', self.out['again'])

    def test_only_the_confirmed_completed_patch_can_start_one_upload(self):
        for case in ('different', 'selection', 'skipped', 'rejected', 'empty'):
            with self.subTest(case=case):
                self.assertEqual(self.out[case]['writes'], [])
                self.assertNotIn('Sent and checked', self.out[case]['html'])
                self.assertIn('role="alert"', self.out[case]['html'])
        self.assertEqual(len(self.out['lag']['writes']), 1)
        uploads = self.out['normal']['writes']
        self.assertEqual(len(uploads), 1)
        self.assertTrue(uploads[0]['confirmed'])
        self.assertEqual(uploads[0]['batch'], 'download')
        self.assertEqual(self.out['unhandled'], [])

    def test_a_lost_post_reply_only_rejoins_the_same_request(self):
        same = self.out['dropped']
        self.assertEqual(len(same['writes']), 1)
        self.assertIn('Sent and checked', same['html'])
        for case in ('otherTab', 'reused'):
            other = self.out[case]
            self.assertEqual(len(other['writes']), 1)
            self.assertNotIn('Sent and checked', other['html'])
            self.assertIn('role="alert"', other['html'])

    def test_only_the_matching_job_can_finish_before_the_send_reply(self):
        for case in ('lateOk', 'lateFail'):
            with self.subTest(case=case):
                seen = self.out[case]
                self.assertEqual(len(seen['writes']), 1)
                for other in ('otherTab', 'otherAction'):
                    self.assertIn('sgxb-elapsed', seen[other])
                    self.assertNotIn('Sent and checked', seen[other])
                self.assertNotIn('sgxb-elapsed', seen['before'])
                self.assertIn('Sent and checked' if case == 'lateOk' else 'role="alert"', seen['before'])
                self.assertEqual(seen['before'], seen['after'])
        self.assertEqual(self.out['unhandled'], [])

    def test_transfer_stages_are_distinct_and_localised(self):
        pages = self.out['progress']
        self.assertEqual(len(set(pages.values())), len(pages))
        for page in pages.values():
            self.assertIn('role="status"', page)
            self.assertNotIn('Sent and checked', page)
        for path in (UI / 'i18n').glob('*.json'):
            words = json.loads(path.read_text('utf-8'))
            for label in ('Preparing the transfer', 'Connecting to Xbox…', 'Backing up your Xbox saves…',
                          'Sending to Xbox…', 'Checking the saves on Xbox…', 'Refreshing your download…',
                          'Your local copy couldn’t be updated. Download your saves again before making more edits.'):
                self.assertIn(label, words, (path.stem, label))

    def test_a_verified_send_isnt_offered_again_when_refresh_failed(self):
        page = self.out['refreshFailed']
        self.assertIn('Sent and checked', page)
        self.assertIn('Download your saves again', page)
        self.assertIn('data-xbox-go="download"', page)
        self.assertIn('data-xbox-action="restore"', page)
        self.assertNotIn('data-xbox-action="upload" >', page)

    def test_a_possibly_applied_write_does_not_suggest_a_retry(self):
        import test_problem_cards as cards
        problem = cards.node('''console.log(JSON.stringify(problemOf({code:'xbox_broker_closed'},
          {kind:'xbox',xboxUncertain:true,retry:['upload','Try again']})));''')
        self.assertIn('Xbox may have received', problem['why'])
        self.assertNotIn('Try again', ' '.join(problem['steps']))
        self.assertFalse(problem.get('fix'))
