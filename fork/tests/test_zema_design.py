"""Fork-only design. Keep the existing colour-vision choices and the real editor."""
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[2]
UI = ROOT / 'ui'


def clean_revision():
    if subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=no'], cwd=ROOT).strip():
        raise AssertionError('Use a clean committed candidate for compatibility evidence')
    if subprocess.check_output(['git', 'ls-files', '--others', '--exclude-standard', '--',
                                'ui', 'engine', 'vendor', 'fork/desktop/gui'], cwd=ROOT).strip():
        raise AssertionError('Untracked sources are not included in the release build')
    return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()


class ZemaDesign(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Needs Node')
    def test_design_before_first_paint_and_across_profiles(self):
        subprocess.run(['node', '-e', r"""
const assert = require('node:assert/strict');
const cv = require('fs').readFileSync('ui/colour-vision.js','utf8');
const key = 'save-garage-design';
const profile = (store, denied) => {
  const events = {}, attrs = {}, document = {readyState:'loading', addEventListener(){},
    getElementById(){return null;}, documentElement:{
      getAttribute:k=>attrs[k] ?? null, setAttribute:(k,v)=>attrs[k]=v, removeAttribute:k=>delete attrs[k]}};
  const window = {get localStorage() {
    if (denied === 'read') throw Error('denied');
    return {getItem:k=>store.get(k) ?? null, removeItem:k=>store.delete(k),
      setItem(k,v){if(denied) throw Error('denied');store.set(k,v);}};
  }, addEventListener(e,fn){(events[e] ||= []).push(fn);}};
  require('vm').runInNewContext(cv,{window,document});
  return {api:window.SGColourVision, zema:()=>attrs['data-design']==='zema',
    change:()=>events.storage.forEach(fn=>fn({key}))};
};
const store = new Map(), first = profile(store);
assert(first.zema(), 'a new installation starts in zema before render');
assert.equal(store.size,0,'reading layout never records a view');
assert(first.api.claimDesignWelcome());
assert(!first.api.claimDesignWelcome());
assert.equal(store.get(key),'zema');
const next = profile(store);
assert(next.zema());
assert(!next.api.claimDesignWelcome());
first.api.chooseDesign(false);
next.change();
assert(!next.zema());
assert.equal(store.get(key),'default');
assert(!profile(store).zema());
assert(!profile(store).api.claimDesignWelcome());
next.api.chooseDesign(true);
first.change();
assert(first.zema());
// A first start can restore an active session instead of visiting Connect.
// A reload must preserve both the layout and the opportunity to see the hint.
const restored = new Map();
const active=profile(restored);
active.api.rememberDesignStart();
restored.set('save-garage-support','{"since":1234}');
const restoredAgain=profile(restored);
assert(restoredAgain.zema());
restoredAgain.api.rememberDesignStart();
assert(restoredAgain.api.claimDesignWelcome());
assert.equal(restored.get(key),'zema');
assert(!profile(restored).api.claimDesignWelcome());
const corrupt = new Map([[key,'unknown']]);
const repair=profile(corrupt);
assert(repair.zema());
assert(repair.api.claimDesignWelcome());
assert.equal(corrupt.get(key),'zema');
const old = new Map([['save-garage-support','{"since":1234}']]);
const returning = profile(old);
assert(!returning.zema());
assert(returning.api.claimDesignWelcome());
assert(!profile(old).api.claimDesignWelcome());
assert.equal(old.get(key),'default');
const other = new Map();
const a=profile(other),b=profile(other);
a.api.chooseDesign(false);
b.api.rememberDesignStart();
assert(!b.api.claimDesignWelcome(), 'a stale page cannot overwrite another window');
assert.equal(other.get(key),'default');
for (const v of ['default','classic','zema']) {
  const saved = new Map([[key,v]]);
  const c=profile(saved);
  assert.equal(c.zema(),v==='zema');
  assert(!c.api.claimDesignWelcome());
}
for (const denial of ['read','write']) {
  const c=profile(new Map(),denial);
  assert(c.zema());
  assert(!c.api.claimDesignWelcome(),'no repeat welcome in a storage-restricted window');
  c.api.chooseDesign(false);
  assert(!c.zema());
}
"""], cwd=ROOT, check=True, timeout=30)

    @unittest.skipUnless(shutil.which('node'), 'Needs Node')
    def test_turntable_waits_for_a_resting_selection_but_manual_preview_is_immediate(self):
        # Step through animation frames without depending on wall time or a GPU.
        subprocess.run(['node', '-e', r"""
const assert = require('node:assert/strict');
const frames = new Set(), timers = new Set(), starts = [];
const step = queue => { for (const fn of [...queue]) { queue.delete(fn); fn(); } };
const node = () => ({
  dataset:{}, isConnected:true, setAttribute(){}, removeAttribute(){}, hasAttribute(){return false},
  remove(){}, append(){}, replaceChildren(){}, querySelector(){return null},
  addEventListener(type, cb){this[type] = cb;}, removeEventListener(){}
});
const stage = node(), toggle = node(), window = {};
require('node:vm').runInNewContext(require('node:fs').readFileSync(process.argv[1], 'utf8'), {
  window, AbortController, MessageChannel, matchMedia:node,
  MutationObserver:class {observe(){} disconnect(){}},
  document:{...node(),documentElement:node(),body:node(),createElement:tag=>tag==='button'?toggle:node()},
  requestAnimationFrame:cb=>{frames.add(cb);return cb;}, cancelAnimationFrame:id=>frames.delete(id),
  setTimeout:cb=>{timers.add(cb);return cb;}, clearTimeout:id=>timers.delete(id)
});
const room = window.SGZemaVehicle.create(stage, text => text);
function choose(key) {
  room.show({key, auto:true, valid:()=>true, motionOK:()=>true,
    prepare(signal) { starts.push({key,signal}); return null; }}, stage);
  step(frames);
}
for (let key=0; key<10; key++) choose(key);
assert.equal(starts.length, 0, 'intermediate rows must not fetch meshes');
assert.equal(timers.size, 1);
step(timers); step(frames);
assert.deepEqual(starts.map(s=>s.key), [9]);
choose(10);
assert(starts[0].signal.aborted);
toggle.click(); step(frames);
assert.equal(timers.size, 0);
assert.deepEqual(starts.map(s=>s.key), [9,10]);
toggle.click();
assert(starts[1].signal.aborted);
choose(11);
room.close(); step(timers); step(frames);
assert.deepEqual(starts.map(s=>s.key), [9,10], 'leaving the page cancels queued work');
""", str(UI / 'zema-vehicle.js')], check=True, timeout=15)

    @unittest.skipUnless(shutil.which('node'), 'Needs Node')
    def test_outfit_metadata_arriving_after_category_change_keeps_the_clothing_grid(self):
        js = (UI / 'app.js').read_text(encoding='utf-8')
        loaders = js[js.index('  function gmIndex()'):js.index('  const gmNote =')]
        subprocess.run(['node', '--input-type=module', '-e', loaders + r"""
import assert from 'node:assert/strict';
const S = {tab:'wardrobe', wd:{sub:'clothing'}};
const document = {documentElement:{dataset:{design:'zema'}}};
let GMX, grid = true, paints = 0;
const $ = selector => grid && selector === '#wd-main .gg3-wtile';
const wardrobeReady = () => true, viewFor = () => 'edit', renderMain = () => paints++;
const api = async () => ({garments:[{id:'a',note:'loaded'}],items:{a:'picture'}});
const load = async () => {
  S.garments = S.outfitArt = null;
  paints = 0;
  await Promise.all([gmLoad(), oaLoad()]);
  assert.equal(gmIndex().byId.get('a').note, 'loaded');
  assert.equal(S.outfitArt.items.a, 'picture');
  return paints;
};
assert.equal(await load(), 0, 'unrelated requests must leave the grid in place');
grid = false;
assert.equal(await load(), 2, 'the plain item list still receives garment notes');
grid = true;
S.wd.sub = 'outfits';
assert.equal(await load(), 2, 'the outfits panel still receives artwork');
S.wd.sub = 'clothing';
document.documentElement.dataset.design = 'default';
assert.equal(await load(), 2, 'preserve Default updates');
"""], check=True, timeout=15)

    @unittest.skipUnless(shutil.which('node'), 'Needs Node')
    def test_closet_reads_once_per_revision_even_if_models_finish_first(self):
        js = (UI / 'app.js').read_text(encoding='utf-8')
        editor = js[js.index('  const needsDetail ='):js.index('  function renderCounts()')]
        subprocess.run(['node', '--input-type=module', '-e', editor + r"""
import assert from 'node:assert/strict';
const S = {tab:'wardrobe', slot:'a', detail:{}, items:{}}, SECTIONS = [['wardrobe']];
const slotOf = file => ({file}), viewFor = () => 'edit', pendingDec = () => false;
const gmLoad = () => {}, oaLoad = () => {}, m3dLoad = () => {};
const catalogues = [], inventories = [], paints = [], prunes = [];
const api = () => new Promise(resolve => catalogues.push(resolve));
const itemsGet = () => new Promise((resolve,reject) => inventories.push({resolve, reject}));
const renderMain = () => paints.push(S.items.a?.id), ofPrune = f => prunes.push(f);
const previous = afterEdit(), duplicate = afterEdit();
assert.equal(catalogues.length, 1);
assert.equal(inventories.length, 1);
S.detail = {}; S.items = {};
const current = afterEdit();
inventories[1].resolve({id: 2});
catalogues[1]({edition: 2});
await current;
inventories[0].reject({code: 'stale'});
catalogues[0]({edition: 1});
await Promise.all([previous, duplicate]);
assert.deepEqual(S.items.a, {id: 2});
assert.equal(S.catalog.edition, 2);
assert.deepEqual(paints, [2]);
assert.deepEqual(prunes, ['a']);
delete S.items.a;
const failed = afterEdit();
inventories[2].reject({code: 'missing'});
await failed;
assert.equal(S.items.a.failed, 'missing');
delete S.items.a;
const retry = afterEdit();
inventories[3].resolve({id: 3});
await retry;
assert.equal(S.items.a.id, 3);
assert.deepEqual(prunes, ['a', 'a']);
"""], check=True, cwd=ROOT)

    @unittest.skipUnless(shutil.which('node'), 'Needs Node')
    def test_crew_switches_share_parsing_and_paint_the_last_tab_once(self):
        js = (UI / 'app.js').read_text(encoding='utf-8')
        editor = js[js.index('  const needsDetail ='):js.index('  function renderCounts()')]
        subprocess.run(['node', '--input-type=module', '-e', editor + r"""
import assert from 'node:assert/strict';
const S = {slot:'a', detail:{}, items:{}}, SECTIONS = [['npcswap'], ['body'], ['wardrobe']];
const slotOf = file => ({file}), viewFor = () => 'edit', pendingDec = () => false;
const reads = [], paints = [], prunes = [];
const itemsGet = () => new Promise((resolve, reject) => reads.push({resolve, reject}));
const renderMain = () => paints.push(S.tab), ofPrune = f => prunes.push(f);
function open(tab) { S.tab = tab; return afterEdit(); }
const initial = ['npcswap', 'body', 'npcswap', 'body'].map(open);
assert.equal(reads.length, 1);
reads[0].resolve({id: 1});
await Promise.all(initial);
assert.deepEqual(paints, ['body']);
assert.deepEqual(prunes, ['a']);
S.items = {}; S.detail = {};
const stale = open('body');
S.items = {}; S.detail = {};
const fresh = open('npcswap');
reads[2].reject({code: 'missing'});
await fresh;
reads[1].resolve({id: 2});
await stale;
assert.equal(S.items.a.failed, 'missing');
assert.deepEqual(paints, ['body', 'npcswap']);
assert.deepEqual(prunes, ['a']);
delete S.items.a;
const retry = open('npcswap');
S.tab = 'wardrobe';
reads[3].resolve({id: 3});
await retry;
assert.equal(S.items.a.id, 3);
assert.deepEqual(paints, ['body', 'npcswap']);
assert.deepEqual(prunes, ['a', 'a']);
"""], check=True, cwd=ROOT, timeout=15)

    def test_design_switch_and_preview(self):
        index = (UI / 'index.html').read_text(encoding='utf-8')
        cv = (UI / 'colour-vision.js').read_text(encoding='utf-8')
        preview = (UI / 'editor-example-runtime.js').read_text(encoding='utf-8')
        self.assertIn('zema design', cv)
        self.assertIn('save-garage-design', cv)
        self.assertIn('save-garage-design', preview)
        self.assertLess(index.index('src="zema-design.js"'), index.index('src="app.js"'))
        self.assertNotIn('data-design=', index)
        for file in ('zema-design.js', 'zema-panels.js', 'zema-vehicle.js', 'zema-settings.js', 'zema-studio.js'):
            self.assertIn(f'src="{file}"', index)
            code = (UI / file).read_text(encoding='utf-8')
            self.assertNotRegex(code, r'\b(?:fetch|XMLHttpRequest|sendBeacon|eval|new Function)\s*\(')
            self.assertNotRegex(code, r'\b(?:location|history)\s*\.')
            self.assertNotRegex(code, r'\b(?:main|panel)\.innerHTML\s*=')
        sheets = ('zema-design.css', 'zema-panels.css', 'zema-sections.css',
                  'zema-outfit.css', 'zema-menu.css', 'zema-settings.css', 'zema-studio.css')
        for sheet in sheets:
            self.assertIn(f'href="{sheet}"', index)
        css = '\n'.join((UI / name).read_text(encoding='utf-8') for name in sheets)
        self.assertIn('prefers-reduced-motion', css)
        self.assertNotRegex(css, r'url\([\'"]?(https?:|data:)')
        for path in re.findall(r'url\(["\']?([^)"\']+)', css):
            self.assertTrue((UI / path).is_file(), path)

    @unittest.skipUnless(shutil.which('node'), 'Needs Node')
    def test_garage_refresh_keeps_only_the_same_live_strip(self):
        source = (UI / 'app.js').read_text(encoding='utf-8')
        strip = source[source.index('  const garageStrips ='):source.index('  function renderMain()')]
        subprocess.run(['node', '-e', strip + r"""
const assert = require('node:assert/strict');
const S = {garage:{one:{}, two:{}}, models3d:{loading:true}};
const document = {activeElement:{}};
let live;
const main = {querySelector:() => live};
function render(file, markup, change) {
  const old = live, restore = keepGarageStrip({file});
  live = {outerHTML:markup, contains:x=>x===document.activeElement, replaceWith(el){ live=el; }};
  assert.equal(restore(),change ? document.activeElement : undefined);
  assert.equal(live===old,change);
}
render('one','A',false);
live.outerHTML='A with unsaved interaction';
S.models3d.manifest={};
render('one','A',true);
render('one','A',false);
S.models3d={failed:true};
render('one','B',false);   // changed conditional controls
S.models3d={};
render('two','B',false);   // same labels, different save
S.garage.two={};
S.models3d={};
render('two','B',false);   // same file, new garage records
"""], check=True, timeout=30)

    @unittest.skipUnless(shutil.which('node'), 'Needs Node')
    def test_late_handling_data_only_updates_the_current_preview(self):
        source = (UI / 'app.js').read_text(encoding='utf-8')
        read = source[source.index('  const SD ='):source.index('  const stCarData =')]
        preview = source[source.index('  function selectedWorkshop('):source.index('  // ---- after the edit view renders')]
        subprocess.run(['node', '--input-type=module', '-e', r"""
import assert from 'node:assert/strict';
for (const mode of ['parked','detached','replaced','normal','studio','failed']) {
""" + read + preview + r"""
  const S={garage:{f:{}},slot:'f',tab:'garage',ga:{open:{}}}, ST={on:false};
  const gaPlan=()=>({spots:new Map([['a',{car:{v:{model:'car',perf:{}}}}]])});
  const gaDraft=()=>({remove:{a:true}}), gaUpgradeCtl=()=>'controls', gaStatsCtl=()=>'stats';
  const calls=[], gaRender=()=>calls.push('normal'),geRefresh=()=>calls.push('studio');
  let requests=0;
  const fetch=async()=>{requests++;return {ok:mode!=='failed',json:()=>({format:SD_FORMAT,cars:{},names:{},fit:{},slots:{}})}};
  const first=selectedWorkshop('a','1');
  assert.equal(first.html,'controls');
  const host={isConnected:true,insertAdjacentHTML:(where,stats)=>calls.push(where+':'+stats)};
  const late=first.addStats(host);
  if(mode==='detached') host.isConnected=false;
  if(mode==='replaced') S.garage.f={};
  if(mode==='normal'||mode==='studio') {
    host.isConnected=false;
    ST.on=mode==='studio';
    stData();
  }
  await late;
  assert.equal(requests,1);
  assert.deepEqual(calls,mode==='parked'?['beforeend:stats']:['normal','studio'].includes(mode)?[mode]:[]);
  if(mode==='parked')assert.equal(selectedWorkshop('a','1').html,'controlsstats');
}
"""], check=True, timeout=30)

    def test_save_data_only_paints_the_current_read(self):
        source = (UI / 'app.js').read_text(encoding='utf-8')
        start = source.index('  async function sdOpen(')
        read = source[start:source.index('  function onRaw(', start)]
        subprocess.run(['node', '--input-type=module', '-e', read + r"""
import assert from 'node:assert/strict';
const S = {sd: {file: {}}}, sd = S.sd.file;
const document = {documentElement: {dataset: {design: 'zema'}}};
const queue = [], errors = [], renders = [];
const api = url => new Promise((resolve, reject) => queue.push({url, resolve, reject}));
const problemToast = error => errors.push(error);
const renderMain = () => renders.push(sd.cur);
const open = (id, append = false) => sdOpen('file', 'items', [id], id, append);
const a = open('a'), b = open('b');
const fail = new Error('test failure');
queue[1].reject(fail);
await b;
assert.equal(sd.cur.problem, fail);
assert.deepEqual(errors, []);
const retry = open('b');
queue[2].resolve({items: ['item'], offset: 0});
await retry;
assert.equal(sd.cur.problem, undefined);
const before = renders.length;
queue[0].resolve({items: ['stale']});
await a;
assert.equal(renders.length, before);
assert.deepEqual(sd.node.items, ['item']);
const first = open('b', true), second = open('b', true);
assert.match(queue[3].url, /&offset=1$/);
queue[4].resolve({items: ['next'], offset: 1});
await second;
queue[3].resolve({items: ['next'], offset: 1});
await first;
assert.deepEqual(sd.node, {items: ['item', 'next'], offset: 0});
assert.equal(renders.length, before + 1);
const late = open('c');
S.sd.file = {};
queue[5].reject(fail);
await late;
assert.deepEqual(errors, []);
document.documentElement.dataset.design = undefined;
const original = open('a');
queue[6].reject(fail);
await original;
assert.deepEqual(errors, [fail]);
assert.equal(S.sd.file.cur.problem, undefined);
"""], check=True, timeout=30)

    @unittest.skipUnless(shutil.which('node'), 'Needs Node')
    def test_file_step_focus_uses_the_heading_without_stealing_later_focus(self):
        source = (UI / 'zema-design.js').read_text(encoding='utf-8')
        helper = source[source.index('  function focusFileStep('):source.index('  function beforeXbox(')]
        subprocess.run(['node', '-e', helper + r"""
const assert = require('node:assert/strict');
const body = {}, main = {}, document = {activeElement: body};
let zema = false, picked = false;
const enabled = () => zema;
const calls = [];
const card = {scrollIntoView: o => calls.push(o.block)};
const heading = {
  hasAttribute: () => false, focus() { calls.push('title'); }, closest: () => card
};
const tile = {
  hasAttribute: k => k === 'tabindex', tabIndex: 0,
  focus() { calls.push('tile'); }, closest: () => null,
  scrollIntoView: o => calls.push(o.block)
};
const $ = s => s.includes('#rf-h') ? (picked ? null : heading) : tile;
focusFileStep();
zema = true;
document.activeElement = {};
focusFileStep();
assert.deepEqual(calls, []);
document.activeElement = body;
focusFileStep();
assert.equal(heading.tabIndex, -1);
picked = true;
focusFileStep();
assert.equal(tile.tabIndex, 0);
assert.deepEqual(calls, ['title', 'start', 'tile', 'nearest']);
"""], check=True, timeout=15)

    @unittest.skipUnless(shutil.which('node'), 'Needs Node')
    def test_transfer_focus_follows_only_the_same_control(self):
        source = (UI / 'zema-design.js').read_text(encoding='utf-8')
        xbox = source[source.index('  function beforeXbox('):source.index('  function beforeSwitch(')]
        app = (UI / 'app.js').read_text(encoding='utf-8')
        logs = app[app.index('  function keepLogs('):].split('\n  }\n', 1)[0] + '\n  }'
        subprocess.run(['node', '-e', xbox + logs + r"""
const assert = require('node:assert/strict');
const body = {}, main = {}, document = {body, activeElement: body, documentElement: {dataset: {design: 'zema'}}};
const enabled = () => document.documentElement.dataset.design === 'zema';
const control = (id, value) => ({id, value, focus() { document.activeElement = this; }, scrollIntoView() { this.seen = true; }});
const screen = () => ({dataset: {sgxbScreen:'operations'}, contains: () => true});
let page, next;
const $ = (sel, node) => node === main ? page : sel === '#' + next.id ? next : null;
for (const id of ['xbox-place-save', 'xbox-place-slot']) {
  for (const change of ['same', 'disabled', 'value', 'screen', 'focus']) {
    page = screen();
    document.activeElement = control(id, '7');
    const restore = beforeXbox();
    page = screen();
    if (change === 'screen') page.dataset.sgxbScreen = 'send';
    next = control(id, change === 'value' ? '1' : '7');
    next.disabled = change === 'disabled';
    const current = document.activeElement = change === 'focus' ? {} : body;
    restore();
    assert.equal(document.activeElement, change === 'same' ? next : current);
    assert.equal(!!next.seen, change === 'same');
  }
}
const job = {matches: () => true, contains: () => true, querySelectorAll: () => [],
  querySelector: s => s === 'button[data-act="job-alerts"]:enabled' ? next : null};
for (const change of ['same', 'focus', 'removed', 'other', 'default']) {
  document.documentElement.dataset.design = change === 'default' ? 'default' : 'zema';
  document.activeElement = {tagName: 'BUTTON', dataset: {act: change === 'other' ? 'unrelated' : 'job-alerts', on: '1'}};
  const restore = keepLogs(job);
  next = change === 'removed' ? null : {...control('', ''), dataset: {on:'0'}};
  const current = document.activeElement = change === 'focus' ? {} : body;
  restore();
  assert.equal(document.activeElement, change === 'same' ? next : current);
}
"""], check=True, timeout=30)

    @unittest.skipUnless(shutil.which('node'), 'Needs Node')
    def test_save_action_follows_its_file_without_stealing_later_focus(self):
        source = (UI / 'app.js').read_text(encoding='utf-8')
        helper = source[source.index('  function saveReturn('):source.index('  async function removeSave(')]
        subprocess.run(['node', '-e', helper + r"""
const assert = require('node:assert/strict');
const S = {state: {selectionId: 7}, shownView: 'edit', tab: 'overview'};
const opener = {dataset: {act:'remove-save', file:'sample'}};
const document = {documentElement: {dataset: {design:'zema'}}, activeElement: opener, body: {}};
const CSS = {escape: s => s}, calls = [];
const main = {querySelector: selector => ({selector, getClientRects: () => [{}]})};
function revealSaveControl(target) { calls.push(target.selector); }
const restore = saveReturn(opener);
document.activeElement = {};
restore();
document.activeElement = document.body;
S.state.selectionId++;
restore();
S.state.selectionId--;
S.tab = 'garage';
restore();
assert.deepEqual(calls, []);
S.tab = 'overview';
restore();
assert.deepEqual(calls, ['[data-act="put-back-save"][data-file="sample"]']);
document.activeElement = opener;
opener.dataset.act = 'put-back-save';
const back = saveReturn(opener);
document.activeElement = document.body;
back();
assert.equal(calls[1], '[data-act="slot"][data-file="sample"]');
document.documentElement.dataset.design = 'default';
document.activeElement = opener;
assert.equal(saveReturn(opener), undefined);
"""], check=True, timeout=30)

    @unittest.skipUnless(shutil.which('node'), 'Needs Node')
    def test_outfit_check_reattaches_focused_undo_only_in_the_current_slot(self):
        source = (UI / 'zema-design.js').read_text(encoding='utf-8')
        helper = source[source.index('  function keepOutfitNotice('):source.index('  function returnToOutfit(')]
        subprocess.run(['node', '-e', helper + r"""
const assert = require('node:assert/strict');
const calls = [];
const undo = {focus() { calls.push('focus'); }, scrollIntoView() { calls.push('reveal undo'); }};
const note = {contains: el => el === undo, remove() { calls.push('detach'); },
  scrollIntoView() { calls.push('reveal notice'); }};
const document = {activeElement: undo}, main = {};
let available = true;
const enabled = () => true, $ = () => note;
function placeOutfitNotice(n) { assert.equal(n, note); return available && undo; }
const restore = keepOutfitNotice();
assert.deepEqual(calls, ['detach'], 'Keep the notice out of the editor’s positional DOM patch');
document.activeElement = {};  // the transient fallback while replacing the previous controls
restore();
assert.deepEqual(calls, ['detach', 'focus', 'reveal undo', 'reveal notice']);
calls.length = 0;
keepOutfitNotice()();  // the user already tabbed out of the notice
document.activeElement = undo;
available = false;
keepOutfitNotice()();  // the edited slot is no longer visible
assert.deepEqual(calls, ['detach', 'detach']);
"""], check=True, timeout=30)

    @unittest.skipUnless(shutil.which('node'), 'Needs Node')
    def test_share_feedback_stays_with_latest_copy(self):
        source = (UI / 'wardrobe/share.js').read_text(encoding='utf-8')
        helper = source[source.index('  function say('):source.index('  // a fresh picture for the card')]
        subprocess.run(['node', '-e', helper + r"""
const assert = require('node:assert/strict');
const status = {}, notes = [];
const document = {createElement() {
  return {setAttribute(k, v) { this[k] = v; }, scrollIntoView() { this.revealed = true; }};
}};
const group = {append(x) { notes.push(x); }};
const button = {closest() { return group; }};
const dlg = {open: true, querySelector(q) {
  if (q === '[data-wdx-share-live]') return status;
  if (q === '[data-wdx-share-act="copy-code"]') return button;
}};
let live = '', notice = null;
say('Default', null);
assert.equal(status.textContent, 'Default');
assert.equal(notes.length, 0);
document.activeElement = button;
const earlier = {name: 'copy-pic'};
notice = {name: 'copy-code'};
say('Try again', notice);
assert.equal(notes.length, 1);
assert.equal(notes[0].textContent, 'Try again');
assert.equal(notes[0]['aria-hidden'], 'true');
assert.equal(notes[0].revealed, true);
say('Old result', earlier);
assert.equal(status.textContent, 'Try again');
assert.equal(notes.length, 1);
document.activeElement = {};
showNotice();  // card completed, so the sheet was rebuilt
assert.equal(notes[1].textContent, 'Try again');
assert.equal(notes[1].revealed, undefined);
dlg.open = false;
say('Closed', notice);
assert.equal(status.textContent, 'Try again');
assert.equal(notes.length, 2);
"""], check=True, timeout=30)

    @unittest.skipUnless(shutil.which('node'), 'Needs Node')
    def test_character_switch_only_dresses_the_last_request(self):
        source = (UI / 'wardrobe' / 'index.js').read_text(encoding='utf-8')
        helper = source[source.index('async function setWho('):source.index('// 1.60.0 (editpremade)', source.index('async function setWho('))]
        subprocess.run(['node', '-e', helper + r"""
const assert = require('node:assert/strict');
const syncBar = () => {}, drawFooter = syncBar, charsCard = syncBar;
const models = [], items = [], drawn = [], events = [];
const stage = {dataset:{}, setAttribute(k,v) {this[k]=v;}};
const state = {who:'lucia',ui:{busy:0}};
const ctx = {
  t: s => s, announce() {}, region: () => ({closest: () => stage}),
  store: {get: () => state, set: patch => Object.assign(state,patch), outfit: who => ({pieces:[who]})},
  bus: {emit: k => events.push(k)}, builder: {}, browse: {refresh(){}},
  data: {load: () => new Promise(resolve => items.push(resolve))},
  viewer: {
    setCharacter: (who, opts) => new Promise(resolve => {assert(opts.deferDress); models.push(resolve);}),
    dress: async pieces => drawn.push(...pieces)
  }
};
(async () => {
  const first = setWho(ctx,'jason'), duplicate = setWho(ctx,'jason');
  assert.equal(models.length,1);
  assert.equal(items.length,1);
  const middle = setWho(ctx,'lucia'), last = setWho(ctx,'jason');
  assert.equal(models.length,3);
  models[1](); items[1](); await middle;
  assert.equal(stage['aria-busy'],'true');
  assert.equal(stage.dataset.wdxChanging,'Dressing Jason.');
  items[2](); models[2]();
  assert.equal(await last,true);
  models[0](); items[0]();
  assert.deepEqual(await Promise.all([first,duplicate]),[false,false]);
  assert.deepEqual(drawn,['jason']);
  assert.equal(stage['aria-busy'],'false');
  assert.equal(stage.dataset.wdxChanging,undefined);
  ctx.data.load = async () => { throw Error('missing catalogue'); };
  assert.equal(await setWho(ctx,'lucia'),false);
  assert.equal(events.at(-1),'error');
  assert.equal(stage['aria-busy'],'false');
  assert.deepEqual(drawn,['jason']);
})().catch(err => {console.error(err); process.exitCode = 1;});
"""], check=True, timeout=30)

    def test_browser(self):
        destination = os.environ.get('FORK_SYNC_OUTPUT')
        evidence = Path(destination) / 'paired-ui.json' if destination else None
        if evidence:
            evidence.unlink(missing_ok=True)
            candidate = clean_revision()
        node = shutil.which('node')
        test = ROOT / 'fork' / 'desktop' / 'gui' / 'zema-design.cjs'
        if not node or subprocess.run([node, '-e', "require('playwright-core')"], cwd=test.parent,
                                      capture_output=True, timeout=30).returncode:
            if evidence:
                self.fail('Compatibility requires Node and the locked Playwright Core')
            self.skipTest('Playwright Core not installed')
        report = self.exercise(node, test, ROOT)
        if evidence:
            # Packaging rewrites the update handlers and replaces the engine's
            # updater. Test the actual overlay in a separate disposable profile.
            with tempfile.TemporaryDirectory() as work:
                spec = importlib.util.spec_from_file_location('paired_build', ROOT / 'fork/desktop/build.py')
                build = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(build)
                build.BUILD = Path(work)
                engine = (ROOT / 'engine/app.py').read_text(encoding='utf-8')
                upstream = re.search(r"^VERSION = '([^']+)'", engine, re.M).group(1)
                version = os.environ.get('FORK_RELEASE_VERSION') or upstream + '-dev.1'
                staged = build.stage(version)
                metadata = json.loads((staged / 'fork-build.json').read_text(encoding='utf-8'))
                self.assertEqual(metadata['sourceCommit'], candidate)
                self.assertEqual(metadata['version'], version)
                self.assertEqual(self.exercise(node, test, staged), report)
            self.assertEqual(clean_revision(), candidate)
            report.update(candidate=candidate, stagedCandidate=metadata['sourceCommit'], stagedVersion=version)
            evidence.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')

    def exercise(self, node, test, source):
        with tempfile.TemporaryDirectory() as tmp:
            with socket.socket() as sock:
                sock.bind(('127.0.0.1', 0))
                port = sock.getsockname()[1]
            env = dict(os.environ, SAVEGARAGE_DATA=tmp, GARAGEDEV_DATA_DIR=tmp,
                       SAVEGARAGE_NO_BROWSER='1', SAVEGARAGE_ASSET_GRANT_URL='off',
                       SAVEGARAGE_HOST='127.0.0.1', SAVEGARAGE_ALLOW='127.0.0.1/32')
            (Path(tmp) / 'config.json').write_text('{"autoUpdate": false}', encoding='utf-8')
            for key in ('SAVEGARAGE_TOKEN', 'SAVEGARAGE_DESKTOP', 'SAVEGARAGE_SHELL', 'SAVEGARAGE_DEV_PREVIEW',
                        'SAVEGARAGE_DEV_WORKER_KEY', 'SAVEGARAGE_UPDATE_TRIAL', 'SAVEGARAGE_UPDATE_CHOSEN',
                        'GITHUB_TOKEN', 'GH_TOKEN'):
                env.pop(key, None)
            app = subprocess.Popen([sys.executable, str(source / 'engine' / 'main.py'), '--port', str(port)],
                                   cwd=source, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                for _ in range(250):
                    if app.poll() is not None:
                        self.fail('Disposable engine exited')
                    try:
                        socket.create_connection(('127.0.0.1', port), timeout=.2).close()
                        break
                    except OSError:
                        time.sleep(.1)
                # The inventory now covers both designs, all editor sections,
                # map, sub-tabs, wardrobe and showroom in each build. Bound
                # the full pass separately from individual interaction limits.
                profile = 'source' if source == ROOT else 'packaged overlay'
                try:
                    result = subprocess.run([node, str(test), 'http://127.0.0.1:%d/' % port], cwd=ROOT, env=env,
                                            capture_output=True, text=True, timeout=720)
                except subprocess.TimeoutExpired as exc:
                    trace = (exc.stderr or b'').decode('utf-8', 'replace')
                    self.fail(f'{profile} UI timed out after {exc.timeout}s. Last steps\n{trace[-3000:]}')
                self.assertEqual(result.returncode, 0, (profile + '\n' + result.stdout + result.stderr)[-3000:])
                if os.environ.get('FORK_SYNC_OUTPUT'):
                    print(profile, result.stderr, file=sys.stderr, flush=True)
                report = json.loads(result.stdout)
                self.assertEqual(report['status'], 'passed')
                self.assertTrue(report['sections'])
                return report
            finally:
                app.terminate()
                try:
                    app.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    app.kill()
                    app.wait()
