"""Summarise the quantities in the save. No inferred sender or predicted transaction."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest

import synth
import money
import test_money_pending as fixture


class Accounts(unittest.TestCase):
    def test_confirmed_ledger_shape_and_unmatched_totals(self):
        def row(n):
            return json.loads(money._pending_entry_bytes(n, 0xc0000002, 100, '0x12345678'))
        unknown = row(2)
        unknown['$0xf0e40798']['$data'] = '0x12345678'
        completed = row(3)
        completed[money.K_BALANCE] = 100
        for amount, expected in [(200, 1), (250, None)]:
            data = fixture.make_save(pending_qty=amount, pending_entries=[row(1), unknown, completed])
            account = next(x for x in money.scan(data)['items'] if x['kind']=='pending')
            self.assertEqual(account['entries'], 2)
            self.assertEqual(account.get('noSender'), expected)
            self.assertNotIn('12345678', json.dumps(account))

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_excludes_pending_and_refuses_ambiguous_totals(self):
        root = Path(__file__).resolve().parents[1]
        subprocess.run(['node', '-e', r"""
const assert = require('node:assert/strict');
const src=require('node:fs').readFileSync('ui/app.js','utf8');
const start=src.indexOf('  function balanceBreakdown(');
assert(start>0);
const build=eval('('+src.slice(start,src.indexOf('  function panelMoney(',start))+')');
const wallet={kind:'cash',inv:0,idx:1,value:20};
const records=[wallet,{...wallet, inv:1,value:30},{kind:'bank',inv:0,idx:2,value:150,stuck:40},
               {kind:'pending',inv:0,idx:3,value:9999},{kind:'stash',inv:0,idx:4,value:40},
               {kind:'savings',inv:0,idx:5,value:100},{kind:'other',value:1}];
assert.equal(build(records),340);
for (const x of [wallet, {...wallet,idx:8}, {...wallet,inv:2}, {...wallet,value:-1},
                 {...wallet,value:1.5}, {...wallet,kind:'bank'}, {...wallet,value:Number.MAX_SAFE_INTEGER}]) {
  assert.equal(build([...records,x]),null);
}
assert.equal(build([{kind:'pending',inv:0,idx:1,value:1}]),null);
assert.equal(build([wallet,{...wallet,kind:'bank'}]),null);
assert.equal(build([wallet,{...wallet,inv:1,value:Number.MAX_SAFE_INTEGER}]),null);
"""], cwd=root, check=True)
