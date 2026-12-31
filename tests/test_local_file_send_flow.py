"""A file from disk can be sent without a dummy edit; a PS5 download is still required."""
import json
from pathlib import Path
import shutil
import unittest

import nodescript

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which('node')

SCRIPT = r'''
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const js = fs.readFileSync(process.argv[1], 'utf8');
const cut = (a, b) => js.slice(js.indexOf(a), js.indexOf(b, js.indexOf(a)));
const buttons = cut('  const canExportSave =', '  const stillSelected =');
const bar = cut('  function renderPendingBar() {', '\n  // the bar leaves when');
function render(local, modified, platform = 'ps5', sentEdits = false, xbox = false) {
  const slot = {file:'sdimg_SAVEDATASARC0013', inner:'SARC0013', modified, sentEdits};
  const draft = Object.fromEntries(['money','ammo','stats','world','raw','completion','guns','items',
    'removeItems','consumables','missingAmmo','outfits','equip','outfitEditor'].map(k => [k, {}]));
  const pending = {hidden:true, dataset:{}, innerHTML:'', querySelector:()=>null,
    classList:{contains:()=>false, remove(){}, add(){}}};
  const ctx = {noteOf:()=>null,onThisComputer:()=>true,pendingDec:()=>false,ic:()=>'',S:{state:{hasSession:true,selectionId:'active',localEdit:local, platform:{source:platform}, job:{}}, world:{},comp:{},detail:{},outfits:{},preview:{},consumables:{},guns:{},items:{}},
    slotOf:()=>slot, draftOf:()=>draft, editCount:()=>0, dirty:()=>false,
    keepLogs:()=>()=>{}, window:{SGXboxFlow:{getStep:()=> 'edit'}}, xboxUI:()=>xbox, viewFor:()=> 'edit', running:()=>false,
    main:{querySelector:()=>null}, pendingEl:pending, hideBar:()=>{pending.hidden=true;},
    otherPlatform:x=>x && x!=='ps5', esc:String, slotLine:()=>'', localErrLine:()=>'',
    nf:new Intl.NumberFormat('en'), nf2:new Intl.NumberFormat('en'),
    AUTOSAVE:'sdimg_sce_sdmemory', console, Set, Date, Number, String, Boolean, Object, Math, Array};
  // Empty draft dependencies: evaluate the real renderer, including its initial
  // hide decision and actual buttons, without loading unrelated editors or a DOM.
  for (const m of bar.matchAll(/(?<![\w$])([A-Za-z_$][\w$]*)\(/g)) {
    if (!['if','for','while','switch','function'].includes(m[1]) && !(m[1] in ctx)) ctx[m[1]]=m[1].endsWith('Review') ? ()=>[] : ()=>0;
  }
  ctx.ofWho=()=>({place:{},clear:[],add:[]}); ctx.oeDraftMask=()=>false; ctx.motionOK=()=>false;
  vm.runInNewContext(buttons+bar+'\nrenderPendingBar();pendingEl.actions=editActions(slotOf());',ctx);
  return pending;
}
const clean = render(true, false);
assert(clean.hidden && clean.actions.includes('data-act="local-return"'));
assert(clean.actions.includes('data-act="local-export"'));
assert(!clean.innerHTML.includes('data-act="save"'));
const unedited = render(false,false);
assert(unedited.hidden && unedited.actions.includes('data-act="local-export"'));
assert(!unedited.actions.includes('data-act="local-return"'));
assert(!unedited.innerHTML.includes('data-act="save"'));
assert(render(true,true).actions.includes('data-act="local-return"'));
assert(!render(true,false,'xbox').actions.includes('data-act="local-return"'));
const saved = render(false,true);
assert(!saved.hidden && saved.innerHTML.includes('data-view="send"'));
assert(!saved.innerHTML.includes('data-act="local-export"'));

assert(saved.innerHTML.includes('Edits waiting to be sent'));
const received = render(false,true,'ps5',true);
assert(received.innerHTML.includes('Edits sent to the PS5'));
assert(!received.innerHTML.includes('Edits waiting to be sent'));
const xbox = render(false,true,'xbox',true,true);
assert(!xbox.innerHTML.includes('PS5') && xbox.innerHTML.includes('Xbox'));
const pc = render(true,true,'pc');
assert(pc.innerHTML.includes('data-act="local-goto-export"') && !pc.hidden);
assert(!pc.innerHTML.includes('data-act="local-return"'));
assert(render(true,true).hidden);

const local = cut('  async function localFileAction(action) {','\n  // the Edit step for a file open');
const auto = cut('  function autoPackReturn(st) {','\n  // a decrypted file open');
const note = cut('  const returnNote = () =>','\n\n  // the picker\'s list:');
async function handoff(hasSession) {
  const slot = {file:'local',inner:'SARC0013'}, calls=[], imports=[];
  const next = {console:{},hasSession,paired:true,garlic:{signedIn:true},selectionId:'base',
    slots:hasSession?[{file:'sdimg_SAVEDATASARC0013',inner:'SARC0013'}]:[]};
  const ctx = {S:{state:{localEdit:true,selectionId:'file',platform:{source:'ps5'}},slot:'local'},
    slotOf:()=>slot, running:()=>false, dirty:()=>false, pickSay(){},pickError:e=>{throw e;},
    fetch:async()=>({ok:true,blob:async()=>new Blob(['synthetic save bytes'])}),
    api:async(p,b)=>{calls.push(p);assert(p==='/api/local-close');return next;},
    onState:s=>{ctx.S.state=s;},window:{scrollTo(){}},
    mustSignIn:s=>!s.garlic?.signedIn,otherPlatform:x=>!!x&&x!=='ps5',
    recoverIntoSlot:(file,slot,id)=>imports.push({file,slot,id}),
    pendingDec:()=>false,slotLabel:String,T:x=>x,esc:String,journey:()=>'',URLSearchParams,Blob,File:require('buffer').File};
  vm.runInNewContext('let returnFile=null,returnFrom=null,returnTarget=null,pendingReturnAfterSave=false;'+
    auto+local+note+'\nthis.run=()=>localFileAction("local-return");this.note=()=>returnNote();',ctx);
  await ctx.run();
  assert.deepStrictEqual(calls,['/api/local-close']); // No edit or transfer request.
  if (hasSession) {
    assert.strictEqual(imports.length,1);
    assert.strictEqual(imports[0].file.name,'SARC0013');
    assert.strictEqual(await imports[0].file.text(),'synthetic save bytes');
    assert.strictEqual(imports[0].slot.inner,'SARC0013');
    assert.strictEqual(imports[0].id,'base');
  } else {
    assert.strictEqual(imports.length,0);
    const text=ctx.note();
    assert(text.includes('SARC0013'));
    assert(text.includes('one download from your PS5'));
    assert(text.includes('inside its own copy of your saves'));
    assert(text.includes('Choose an earlier PS5 download'));
    assert(text.includes('other saves back too'));
  }
}
(async()=>{await handoff(false);await handoff(true);console.log(JSON.stringify({passed:true}));})()
  .catch(e=>{console.error(e);process.exit(1);});
'''


@unittest.skipUnless(NODE, 'Node is required for the page flow')
class LocalFileSendFlow(unittest.TestCase):
    def test_clean_file_bar_and_both_handoffs(self):
        result = nodescript.run([NODE, '-e', SCRIPT, str(ROOT / 'ui/app.js')],
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {'passed': True})


if __name__ == '__main__':
    unittest.main()
