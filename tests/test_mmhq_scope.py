# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE. See LICENSE.
"""Host-specific preview hints and local library rollback on synthetic files."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
import mmhq  # noqa: E402
import nodescript  # noqa: E402


APP = (ROOT / 'ui/app.js').read_text(encoding='utf-8')


def clip(start, end):
    lo = APP.index(start)
    return APP[lo:APP.index(end, lo)]


def run_js(source):
    check = "const assert = require('node:assert/strict'), crypto = require('node:crypto').webcrypto;\n"
    result = nodescript.run(['node', '-e', check + source], capture_output=True, text=True, timeout=30)
    if result.returncode:
        raise AssertionError(result.stderr[:2000])


def pair(name):
    category = {'id': mmhq.RIM_CAT, 'label': 'Rims', 'options': [1234, 5678]}
    return {
        name + '.glb': name.encode(),
        name + '.opts.json': json.dumps({'model': name, 'categories': [category]}).encode(),
        name + '_parts.opts.json': json.dumps({'asset': name, 'labels': {'1234': 'Shared', '5678': 'Universal'}}).encode(),
    }


def lookup(folder):
    s = json.loads((folder / 'search.json').read_bytes())
    return {m: [s['words'][i] for j in js for i in s['lists'][j]] for m, js in zip(s['cars'], s['has'])}


class TestScopedRim(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.files = {**pair('early'), **pair('late'), 'rim_1234.glb': b'limited', 'rim_5678.glb': b'universal',
                      'sgpreview_map.json': b'{}'}
        for name, value in self.files.items():
            (self.root / name).write_bytes(value)

    def scope(self, host):
        def proof(name):
            value = self.files[name]
            return len(value), hashlib.sha256(value).hexdigest()

        return patch.object(mmhq, 'RIM_PREVIEW_HOSTS', {'1234': (proof('rim_1234.glb'),
                            {host: {n: proof(n) for n in pair(host)}})})

    def check_library(self, expected):
        mmhq.build_index(str(self.root))
        index = json.loads((self.root / 'index.json').read_bytes())
        self.assertEqual(index.get('rimHosts'), expected)
        primary = (self.root / 'search.json').read_bytes()
        mmhq.build_search(str(self.root))
        self.assertEqual((self.root / 'search.json').read_bytes(), primary)
        rows = lookup(self.root)
        self.assertEqual(len(rows), 2)
        for model, asset in index['cars'].items():
            allowed = expected is None or asset in expected['1234']
            self.assertEqual(rows[model], [[1234, 0, 'Shared', int(allowed)], [5678, 0, 'Universal', 1]])

    def test_scoped_word_preserves_both_options_in_either_host_order(self):
        for host in ('early', 'late'):
            with self.subTest(host=host), self.scope(host):
                self.check_library({'1234': [host]})
        self.check_library(None)

    def test_wrong_payload_and_mismatched_host_fail_closed(self):
        with self.scope('early'):
            for name in ['rim_1234.glb', *pair('early')]:
                with self.subTest(name=name):
                    p = self.root / name
                    original = self.files[name]
                    p.write_bytes(original.replace(b'early', b'other') if 'early' in name else b'LIMITED')
                    self.check_library({'1234': []})
                    p.write_bytes(original)
            self.check_library({'1234': ['early']})

    def test_no_authorized_body_keeps_menu_but_clears_preview(self):
        # Both ordinary cars remain installed. Neither is the qualified host.
        # Neither the wrong donor nor a permissive seed index may authorize it.
        with self.scope('late'):
            (self.root / 'late.glb').rename(self.root / 'missing')
            for name, value in pair('peer').items():
                (self.root / name).write_bytes(value)
            (self.root / 'index.json').write_text(json.dumps({'rimHosts': {'1234': ['early', 'peer']}}))
            self.check_library({'1234': []})
            (self.root / 'missing').rename(self.root / 'late.glb')
            for name in pair('peer'):
                (self.root / name).unlink()
            self.check_library({'1234': ['late']})

    def test_scoped_word_survives_without_its_rim_file(self):
        with self.scope('late'):
            (self.root / 'rim_1234.glb').unlink()
            mmhq.build_index(str(self.root))
            for items in lookup(self.root).values():
                self.assertEqual(items, [[1234, 0, 'Shared', 0], [5678, 0, 'Universal', 1]])
            (self.root / 'rim_1234.glb').write_bytes(self.files['rim_1234.glb'])
            self.check_library({'1234': ['late']})

    def test_old_library_has_no_restriction_or_extra_index_field(self):
        with self.scope('late'):
            (self.root / 'sgpreview_map.json').unlink()
            self.check_library(None)

    @unittest.skipUnless(shutil.which('node'), 'requires Node.js')
    def test_scoped_search_and_mapped_rear_word(self):
        # Feed the actual Studio search the importer's own output. The same
        # word stays selectable on each host even if only one can draw it.
        with self.scope('late'):
            self.check_library({'1234': ['late']})
        library = [json.loads((self.root / name).read_bytes()) for name in ('index.json', 'search.json')]
        source = (clip('  const ST_CH =', '  function stChDraws(')
                  + clip('  const ST_CATS_HQ =', '  const stNameSort =')
                  + ''.join(line + '\n' for line in APP.splitlines() if line.startswith(
                      ('  const pmNorm = ', '  const MM_TYRE_DECAL = ')))
                  + clip('  const STS = {state:', '  function stSearch(s,')
                  + clip('  function mmHqHasRim(', '  // the look of a car from its words'))
        check = """
const MMHQ = {...index, files:new Set(index.files), data:{}, game:{rimr:{9000:1234}}};
const T = String, geRefresh = () => {};
const fetch = async (url, opts) => {
  assert.equal(url, 'mm-hq/search.json');
  assert.equal(opts.cache, 'no-store');
  return {ok:true, json:async () => table};
};
(async () => {
  assert.equal(stsLoad(), false);
  await STS.ready;
  assert.equal(stsLoad(), true);
  const hits = (all, model) => stsFind('shared', all, model).groups
    .flatMap(g => stsTargets(g).map(({ci}) => MMHQ.cars[STS.cars[ci]])).sort();
  for (const model of table.cars) {
    assert.deepEqual(hits(true, model), ['early', 'late']);
    assert.deepEqual(hits(false, model), ['late']);
    assert.deepEqual(hits(true, model), ['early', 'late']);
    const asset = MMHQ.cars[model];
    assert.equal(mmHqHasRim(1234, asset), asset === 'late');
    assert.equal(mmHqRimFile(9000, true, asset), asset === 'late' ? 1234 : null);
    assert.equal(mmHqRimFile(9000, false, asset), 1234);
    assert(mmHqHasRim(5678, asset));
  }
  assert(!mmHqHasRim(1234));
  MMHQ.rimHosts = {};
  assert.equal(mmHqRimFile(9000, true, 'early'), 1234);
})().catch(err => { console.error(err); process.exitCode = 1; });
"""
        run_js('const [index, table] = ' + json.dumps(library) + ';\n' + source + check)

    @unittest.skipUnless(shutil.which('node'), 'requires Node.js')
    def test_preview_extension_checks_model_and_file_content(self):
        # Exercise the real validation code with a tiny synthetic manifest.
        # Only the test process knows the fixture hashes. No library is needed.
        def digest(value):
            if not isinstance(value, bytes):
                value = json.dumps(value, separators=(',', ':')).encode()
            return hashlib.sha256(value).hexdigest()

        source = clip('  let stPreviewMap =', '  function stPreviewUi(')
        name = 'rim_1154309618.glb'
        data = {'version': 1, 'scope': 'preview only', 'cars': {}}
        expected = {
            '9ef33df27ce86e83df9f1127d0c86b070c1b187ccdedfd85172bc2135f7168ab': digest(data),
            'b36431ac0730713cde52230e6d63bd35f9402d20fc13a463934f377cd6fa34a0': digest(sorted([name, 'sgpreview_map.json'])),
            'ffab17fcbca749c91dc8078b7f3141a641b7e7807abba700884158af41a59833': digest([['00000001', 'example']]),
            '58fda3a6d8b02bd3abc62b2a42d11883a2f4dd60974f5fcc98a223c34b4a49e2': digest(bytes(733288)),
        }
        for original, test in expected.items():
            self.assertEqual(source.count(original), 1)
            source = source.replace(original, test)
        run_js('const data = ' + json.dumps(data) + ';\n' + source + """
const MMHQ = {cars:{'00000001':'example'}};
const name = 'rim_1154309618.glb', files = new Set([name, 'sgpreview_map.json']);
const rim = new Uint8Array(733288);
let partial = false, missing = false, reads = 0;
const fetch = async (url, opts) => {
  assert.equal(opts.cache, 'no-store');
  assert.equal(opts.redirect, 'error');
  const map = url === 'mm-hq/sgpreview_map.json';
  if (!map) { assert.equal(url, 'mm-hq/' + name); reads++; }
  const bytes = map ? new TextEncoder().encode(JSON.stringify(data).padEnd(207503)) : rim;
  return {ok: map || !missing, headers:{get: () => String(bytes.length)},
    arrayBuffer: async () => (!map && partial ? bytes.slice(1) : bytes).buffer};
};
(async () => {
  assert.equal((await stCheckedPreview(data, files)).files, files);
  assert.equal((await stBundledMap(files)).files, files);
  assert.equal(reads, 2);
  assert.equal(await stBundledMap(new Set([...files, 'unexpected.glb'])), null);
  await assert.rejects(stCheckedPreview({...data, cars:{other:1}}, files));
  MMHQ.cars['00000001'] = 'wrong';
  assert.equal(await stBundledMap(files), null);
  MMHQ.cars['00000001'] = 'example';
  assert.equal(reads, 2);
  missing = true;
  assert.equal(await stBundledMap(files), null);
  missing = false; partial = true;
  assert.equal(await stBundledMap(files), null);
  partial = false; rim[0] = 1;
  assert.equal(await stBundledMap(files), null);
  await assert.rejects(stCheckedPreview(data, files));
  rim[0] = 0;
  assert.equal((await stBundledMap(files)).files, files);
})().catch(err => { console.error(err); process.exitCode = 1; });
""")
