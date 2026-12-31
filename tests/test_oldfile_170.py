"""oldfile-170: a file going back into a PS5 save that was made from an earlier copy of it (luhstunnaboo and burydabarbie on
Discord, 27 Dec 2026: a save edited in another program came back as an old one, with missions to do again). Each slot says
its time played (state.slots[].playedMs), which only grows in the game and which edits leave alone, and the page names both
times and asks before the older file replaces the save."""
import json
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]
import savedit
import nodescript

JS = (ROOT / 'ui' / 'app.js').read_text(encoding='utf-8')
HOUR = 3600000


def between(start, end):
    i = JS.index(start)
    return JS[i:JS.index(end, i)]


class TimePlayed(unittest.TestCase):
    def ask(self, entries):
        keep = savedit.featured
        savedit.featured = lambda sec: [{'id': 'other', 'entries': [{'owner': 0, 'value': 9}]}] + (
            [{'id': 'time_played', 'entries': [{'owner': o, 'value': v} for o, v in entries]}] if entries else [])
        try:
            return savedit.time_played(b'')
        finally:
            savedit.featured = keep

    def test_the_total_row_counts_else_the_two_together(self):
        self.assertEqual(self.ask([(0, 300), (1, 100), (2, 150)]), 300)
        self.assertEqual(self.ask([(1, 100), (2, 150)]), 250)

    def test_a_save_without_it_says_so(self):
        self.assertIsNone(self.ask([]))
        self.assertIsNone(self.ask([(0, 0)]))

    def test_every_slot_read_says_it(self):
        src = (ROOT / 'engine' / 'app.py').read_text(encoding='utf-8')
        body = src[src.index('def read_slot('):src.index('def draft_store(')]
        self.assertIn("'playedMs': played", body)


@unittest.skipUnless(shutil.which('node'), 'node not installed')
class Page(unittest.TestCase):
    def go(self, file_ms, save_ms, answers):
        src = between('  const OLDER_BY = ', '\n  // an earlier download, or one sent back already') + between('  const playedText = ', '  function saveInfo(s) {')
        script = r'''
const log = [], answers = %s, nf = new Intl.NumberFormat('en-US');
let returnPlayed = %s;
const T = s => s, S = {}, onState = () => {}, saveFilename = () => true, slotLabel = n => n, missionName = () => 'M';
const api = () => Promise.resolve(), confirm = q => { log.push(q); return answers.shift(); };
const act = url => log.push('act ' + url.split('?')[0]);
%s
recoverIntoSlot({name: 'SARC0000'}, {file: 'sdimg_SAVEDATASARC0000', inner: 'SARC0000', playedMs: %s}, 'sel');
console.log(JSON.stringify(log));
''' % (json.dumps(answers), json.dumps(file_ms), src, json.dumps(save_ms))
        r = nodescript.run(['node', '-e', script], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_an_older_file_is_named_with_both_times_and_cancel_keeps_the_save(self):
        log = self.go(20 * HOUR, 31 * HOUR + 5 * 60000, [False])
        self.assertEqual(len(log), 1)
        self.assertIn('Your file looks older than the save it replaces.', log[0])
        self.assertIn('Time played in your file: 20 h 0 min', log[0])
        self.assertIn('Time played in this save: 31 h 5 min', log[0])

    def test_going_on_asks_the_usual_question_and_sends(self):
        log = self.go(20 * HOUR, 31 * HOUR, [True, True])
        self.assertEqual(len(log), 3)
        self.assertIn('Replace this save’s story progress with your file?', log[1])
        self.assertEqual(log[2], 'act /api/recover-slot')

    def test_the_same_or_a_newer_file_or_one_that_does_not_say_gets_no_warning(self):
        for mine, its in ((31 * HOUR, 31 * HOUR), (31 * HOUR, 31 * HOUR + 60000), (40 * HOUR, 31 * HOUR), (None, 31 * HOUR), (31 * HOUR, None)):
            with self.subTest(mine=mine, its=its):
                log = self.go(mine, its, [True])
                self.assertEqual([x[:7] for x in log], ['Replace', 'act /ap'])

    def test_the_file_keeps_its_time_as_it_leaves_the_page(self):
        flow = between('  async function localFileAction(action) {', '  // the Edit step for a file open on its own')
        self.assertIn("returnPlayed = action === 'local-return' ? current.playedMs || null : null;", flow)
        self.assertIn('data-older-file', between('  function returnPanel(s) {', '\n  function viewConnect()'))


if __name__ == '__main__':
    unittest.main()
