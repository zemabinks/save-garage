"""1.70.0: a code that needs drawing data, put into a saved outfit (Vicki's shorts, Discord): the page says it is added on saving
(outfitdrawing.py, GitHub #822)."""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'engine'))
import charlookshash as H

APP = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')


class Drawn(unittest.TestCase):
    def test_lookup_knows_the_drawing_data(self):
        for kit in ('02c8d406', '25a82663'):
            self.assertIs(H.check('lucia', 'piece', kit)['cache'], True)
        self.assertIs(H.check('lucia', 'piece', 'deadbeef')['cache'], False)

    def test_editor_says_it_adds_it(self):
        self.assertIn('const OE_DRAWN = ', APP)
        import outfitdrawing
        for kit in ('02c8d406', '25a82663'):
            self.assertTrue(outfitdrawing.garment(kit))
        self.assertIn("if (force && !tr && !np?.confirmed)", APP)
        self.assertIn("?.cache === true) drawn = T(OE_DRAWN)", APP)
        self.assertIn("else if (drawn) say(", APP)


if __name__ == '__main__':
    unittest.main()
