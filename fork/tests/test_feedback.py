"""Fork feedback fixtures. No GitHub writes, real logs or accounts."""
import json
from pathlib import Path
import runpy
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[2]
BOT = runpy.run_path(str(ROOT / '.github/feedback.py'))
URL = 'https://github.com/zemabinks/save-garage'
FORMS = ROOT / '.github/ISSUE_TEMPLATE'


class Feedback(unittest.TestCase):
    def test_form_links_and_labels(self):
        readme = (ROOT / 'README.md').read_text(encoding='utf-8')
        for file in ('bug_report', 'feature_request', 'update_request', 'technical_support'):
            template = (FORMS / (file + '.yml')).read_text(encoding='utf-8')
            self.assertIn(f'{URL}/issues/new?template={file}.yml', readme)
            self.assertIn('📨 Needs Triage', template)
            labels = [kind for kind in BOT['FORMS'] if kind in template]
            self.assertEqual(len(labels), 1)
            self.assertIn('label: ' + BOT['FORMS'][labels[0]][0], template)
            self.assertIn('id: evidence', template)
            self.assertIn('zema’s unofficial fork', template)
            self.assertNotIn('github.com/NotHGM/', template)
        self.assertIn('blank_issues_enabled: false', (FORMS / 'config.yml').read_text(encoding='utf-8'))
        for page in [readme, (ROOT / 'CONTRIBUTING.md').read_text(encoding='utf-8')]:
            self.assertNotIn('NotHGM/save-garage/issues/new', page)

    def test_allowlist_and_prefills(self):
        result = subprocess.check_output(['node', '-e', r"""
          global.window = {};
          require('./ui/fork-feedback.js');
          const f = window.SGForkFeedback;
          const bad = 'user/secret & IP=10.1.1.1 # token=' + 'X'.repeat(100000);
          const input = {version:'1.64.0-dev.1',platform:'macOS',view:'connect',
                         code:'pair_failed',stage:'console_connected',detail:bad};
          const catalog = {pair_failed:{}};
          console.log(JSON.stringify([f.prepare(input,catalog), f.prepare({...input,version:bad,
            platform:bad,view:bad,code:'secret',stage:bad,confirmed:bad},catalog)]));
        """], cwd=ROOT)
        good, bad = json.loads(result)
        from urllib.parse import urlparse, parse_qs
        self.assertEqual(bad['text'], 'Save Garage · zema')
        self.assertNotIn('secret', str([good, bad]))
        self.assertIn('%C2%B7', good['links']['bug'])
        for key, link in good['links'].items():
            self.assertTrue(link == URL if key == 'repo' else link.startswith(URL + '/'))
            if key in ('support', 'bug', 'feature', 'update'):
                query = parse_qs(urlparse(link).query)
                template = (FORMS / query.pop('template')[0]).read_text(encoding='utf-8')
                for field in query:
                    self.assertIn('id: ' + field + '\n', template)
                if key in ('bug', 'support'):
                    self.assertEqual(query['system'], ['macOS'])
                    self.assertEqual(query['build'], ['1.64.0-dev.1'])
                    self.assertIn('PS5 pairing · Error pair_failed · Stage console_connected', query['diagnostics'][0])

    def test_typed_replies_and_duplicate_protection(self):
        for kind, (heading, thanks) in BOT['FORMS'].items():
            with self.subTest(kind=kind):
                event = dict(action='opened', repository=dict(full_name=BOT['REPO'], id=1491077250), issue=dict(number=15))
                comments = []
                writes = []
                def api(path, data=None):
                    if data is None:
                        if '/comments?' in path:
                            return comments
                        return dict(labels=[], body=f'### {heading}\r\n\r\nOther\r\n\r\n### Problem\n\n$(whoami) 🔴 Critical')
                    writes.append(data)
                    if 'body' in data:
                        comments.append(dict(user=dict(login='github-actions[bot]'), body=data['body']))
                BOT['handle'](event, api)
                BOT['handle'](event, api)
                self.assertEqual(len(writes), 2)
                self.assertEqual(writes[0]['labels'], [kind, '📨 Needs Triage', 'Other'])
                self.assertIn(thanks, writes[1]['body'])
                self.assertNotIn('whoami', str(writes))

    def test_upstream_and_unknown_are_ignored(self):
        event = dict(action='opened', repository=dict(full_name='NotHGM/save-garage', id=12), issue=dict(number=1))
        BOT['handle'](event, lambda *_: self.fail('Contacted upstream'))
        event['repository'] = dict(full_name=BOT['REPO'], id=1491077250)
        BOT['handle'](event, lambda path: dict(labels=[], body='🔴 Critical'))

    def test_packaging_source(self):
        self.assertIn('src="fork-feedback.js"', (ROOT / 'ui/index.html').read_text(encoding='utf-8'))
        self.assertIn('AppSupportURL=' + URL + '/issues/new/choose',
                      (ROOT / 'fork/desktop/windows.iss').read_text(encoding='utf-8'))
