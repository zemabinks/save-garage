"""1.70.0 (highpowe.r, manuel072597 and others on Discord, 28 Dec 2026: "where do I put the hashes"): a whole list of item
codes, as people share them in chats and pictures, goes in an outfit in one go (Outfit editor, Advanced options)."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest

UI = (Path(__file__).resolve().parents[1] / 'ui/app.js').read_text('utf-8')


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class ReadTheList(unittest.TestCase):
    def read(self, text):
        a = UI.index('  function oeListRead(text) {')
        code = UI[a:UI.index('  const OE_LIST_MAX', a)]
        js = "const AH_BASE='44e21c90',OE_LIST_MAX=40;%s;console.log(JSON.stringify(oeListRead(%s)))" % (code, json.dumps(text))
        return json.loads(subprocess.run(['node', '-e', js], capture_output=True, text=True, check=True, timeout=30).stdout)

    def test_a_shared_picture_typed_line_by_line(self):
        self.assertEqual(self.read('Patterned hoodie\nC6168438\nSTATE 9ED83011\nClear glasses CEE6F64D\nDEFAULT STATE 44E21C90'),
                         [['c6168438', '9ed83011'], ['cee6f64d', '']])

    def test_the_ways_a_line_is_written(self):
        self.assertEqual(self.read('0xC6168438 state: 0x9ED83011'), [['c6168438', '9ed83011']])
        self.assertEqual(self.read('=C6168438:9ED83011,=CEE6F64D'), [['c6168438', '9ed83011'], ['cee6f64d', '']])
        self.assertEqual(self.read('C6168438 9ED83011'), [['c6168438', '9ed83011']])
        self.assertEqual(self.read('C6168438, CEE6F64D'), [['c6168438', ''], ['cee6f64d', '']])

    def test_another_state_for_the_rest(self):
        self.assertEqual(self.read('C6168438\nCEE6F64D state 11111111\ndefault state 9ED83011'),
                         [['c6168438', '9ed83011'], ['cee6f64d', '11111111']])

    def test_state_in_a_name_is_no_state(self):
        self.assertEqual(self.read('CEE6F64D\nState hoodie C6168438'), [['cee6f64d', ''], ['c6168438', '']])

    def test_each_piece_once_and_nothing_else(self):
        self.assertEqual(self.read('CEE6F64D\ncee6f64d\n123456789\nnot a code\n1234567'), [['cee6f64d', '']])
        self.assertEqual(len(self.read('\n'.join('%08x' % (0xa0000000 + i) for i in range(60)))), 40)


class Page(unittest.TestCase):
    def test_only_pieces_save_garage_knows_go_in(self):
        a = UI.index('  async function oeAddList(')
        code = UI[a:UI.index("document.addEventListener('input'", a)]
        self.assertIn('if (!r?.known) left.unknown.push(id);', code)
        self.assertLess(code.index('left.unknown.push(id)'), code.index('await oeAddHash('))
        self.assertIn('hist.splice(at + 1)', code)                         # one Undo for the whole list

    def test_the_list_is_under_add_any_item_and_in_find(self):
        self.assertIn('${oeListHtml()}', UI)
        self.assertIn("['Add a whole list of item codes', [W_EDIT, W_WD, 'Outfit editor']", UI)
        self.assertIn('if (p.list) { W3E.adv = W3E.list.open = true; nw3Classic(); }', UI)

    def test_a_list_pasted_in_the_box_for_one_code_goes_in_the_list(self):
        a = UI.index("document.addEventListener('paste', e => {\n    if (e.target?.dataset?.oe !== 'hash') return;")
        self.assertIn('oeListRead(v).length < 2', UI[a:a + 400])

    def test_wear_it_now_is_in_find(self):
        """boyley (28 Dec 2026): Wear it now is the most important button and hidden away. Find opens it, and says when it is there."""
        line = next(x for x in UI.splitlines() if x.startswith("    ['Wear it now with this look', "))
        self.assertIn("find: 'Wear it now with this look'}", line)
        self.assertIn('Pick the look in NPC swap first, or save it.', line)


if __name__ == '__main__':
    unittest.main()
