"""1.70.0 (mfuery on Discord, 27 Dec 2026, Xbox): money given in chapter 1 is gone when chapter 2 starts, except Family
Savings. The Money section says so in a save that is still in chapter 1, and only there."""
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]
import app                                                                             # noqa: E402
import featurelib as fl                                                                 # noqa: E402
import socialposts as S                                                                # noqa: E402
import synth                                                                           # noqa: E402

JS = (ROOT / 'ui/app.js').read_text(encoding='utf-8')


def save(*tags):
    entries = [{S.K_TAG_ID: {'$data': '0x%08x' % t}} for t in tags]
    return synth.container([(S.SEC_TAGS, json.dumps({S.CODE: {fl.key(S.SEC_TAGS): {S.K_ACTIVE_TAGS: entries}}}).encode())])


class ChapterOne(unittest.TestCase):
    def test_only_a_save_in_chapter_1(self):
        tag = {n: h for h, n in S.CHAPTER_TAGS.items()}
        done = {n: h for h, n in S.CHAPTER_DONE_TAGS.items()}
        self.assertTrue(app.in_first_chapter(save(tag[1])))
        self.assertFalse(app.in_first_chapter(save(tag[2], done[1])))
        self.assertFalse(app.in_first_chapter(save()))
        self.assertFalse(app.in_first_chapter(b'not a save'))

    def test_the_page_says_it_in_every_language(self):
        i = JS.index('${items.length && s.firstChapter ? `<p class="note warn mg3-ch1">')
        text = JS[JS.index('mg3-ch1">', i) + 9:JS.index('</p>', i)]
        self.assertIn('Family Savings stay', text)
        for f in sorted((ROOT / 'ui/i18n').glob('*.json')):
            self.assertIn(text, json.loads(f.read_text(encoding='utf-8')), f.name)


if __name__ == '__main__':
    unittest.main()
