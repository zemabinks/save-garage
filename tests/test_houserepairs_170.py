"""The repairs at Jason's Key Lento house (engine/houserepairs.py, GitHub #637): read only."""
import json
import pathlib
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth
import houserepairs as H

ROOT = pathlib.Path(__file__).resolve().parent.parent
h32 = lambda n: {'$data': '0x%08x' % n}


def save(done=(True, False, True, False, False), labels=H.REPAIRS, bag=True, left=0):
    rows = [{H.K_LABEL: h32(k), '$0x212d5801': h32(0), H.K_DONE: d} for k, d in zip(labels, done)]
    wait = {'$0xe30a73b2': h32(H.SNAKE if left else 0), '$0x66434d1d': h32(0), '$0xbed4d535': left, '$0x5f11b9dd': bool(left)}
    block = {'$0x34a29c0e': {'$0xa432f0fd': [wait], '$0x047f70c2': [{'$0xe30a73b2': h32(x)} for x in ([0x812bb28b] + [H.BAG] * bag)]}}
    raw = lambda k, v: json.dumps({'$0x24d043f2': {'$0x%08x' % k: v}}, separators=(',', ':')).encode()
    return synth.container([(H.SEC, raw(H.SEC, {H.K_BOX: {H.K_ROWS: rows}})), (H.SEC_BLOCK, raw(H.SEC_BLOCK, block))])


class Reader(unittest.TestCase):
    def test_repairs(self):
        r = H.read(save())
        self.assertEqual([(x['name'], x['done']) for x in r['repairs']],
                         [('Fix the railing', True), ('Fix the leaky roof', False), ('Fix the steps', True), ('Fix the wall', False), ('Paint the wall', False)])
        self.assertEqual((r['done'], r['total'], r['punchingBag'], r['snakeMinutes']), (2, 5, True, 0))

    def test_bag_and_snake(self):
        self.assertFalse(H.read(save(bag=False))['punchingBag'])
        self.assertEqual(H.read(save(left=2867953))['snakeMinutes'], 48)     # GitHub #637: right after feeding her
        self.assertEqual(H.read(save(left=1000))['snakeMinutes'], 1)

    def test_another_layout_is_said(self):
        self.assertEqual(H.read(save(labels=(1, 2, 3, 4, 5))), {'problem': 'layout_changed'})
        self.assertEqual(H.read(synth.container([(1, b'{}')])), {'problem': 'layout_changed'})

    def test_page_and_api(self):
        self.assertIn("('houseRepairs', lambda: houserepairs.read(b))", (ROOT / 'engine' / 'app.py').read_text('utf-8'))
        self.assertTrue('houseRepairs(s) + leftToPlay(s)' in (ROOT / 'ui' / 'app.js').read_text('utf-8'))


if __name__ == '__main__':
    unittest.main()
