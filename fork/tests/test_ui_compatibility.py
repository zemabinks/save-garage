"""Synthetic integration history. No network, remote repositories or real files."""
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location('ui_compatibility', ROOT / 'tools/ui_compatibility.py')
gate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate)


class Compatibility(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.ui = self.root / 'ui'
        self.ui.mkdir()
        swap = patch.object(gate, 'ROOT', self.root)
        swap.start()
        self.addCleanup(swap.stop)
        self.git('init', '-q', '-b', 'main')
        self.git('config', 'user.name', 'Test')
        self.git('config', 'user.email', 'test@example.invalid')
        self.git('config', 'commit.gpgsign', 'false')
        (self.ui / 'app.js').write_text('const heading = "Tools";\n')
        self.up = self.commit()
        self.git('remote', 'add', 'upstream', gate.HGM)
        self.git('update-ref', 'refs/remotes/upstream/main', self.up)
        self.git('switch', '-qc', 'develop')
        controls = self.root / gate.CONTROLS
        controls.parent.mkdir(parents=True)
        rows = {tab: {'button': 2, 'input': 1} for tab in gate.SECTIONS}
        rows['teleport'] = {'button': 2, 'input checkbox group-on=places': 1}
        controls.write_text(json.dumps(rows))
        (controls.parent / 'paired-rails.json').write_text(json.dumps({'garage': {'mine': '#ga-stage'}}))
        (self.ui / 'zema-design.js').write_text('const placement = "Tools";\n')
        (self.ui / 'fork.js').write_text('const button = \'<button data-act="fork-only">Fork</button>\';\n')
        self.before = self.commit()
        self.record = dict(upstream=self.up, sources=gate.snapshot(self.before))

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.root, text=True).strip()

    def commit(self):
        self.git('add', '.')
        self.git('commit', '-qm', 'Synthetic update')
        return self.git('rev-parse', 'HEAD')

    def test_only_the_integrated_official_history_can_be_pinned(self):
        gate.require_hgm(self.up, self.before)
        with self.assertRaisesRegex(ValueError, 'HGM'):
            gate.require_hgm(self.before, self.before)
        self.git('switch', '-q', 'main')
        (self.ui / 'another.js').write_text('const newOption = true;')
        new = self.commit()
        self.git('update-ref', 'refs/remotes/upstream/main', new)
        gate.require_hgm(self.up, self.before)
        self.git('switch', '-q', 'develop')
        self.git('merge', '--no-ff', '-qm', 'Integrate option', new)
        candidate = self.git('rev-parse', 'HEAD')
        with self.assertRaisesRegex(ValueError, 'HGM'):
            gate.require_hgm(self.up, candidate)
        gate.require_hgm(new, candidate)
        self.git('remote', 'set-url', 'upstream', 'https://example.invalid/unreviewed')
        with self.assertRaisesRegex(ValueError, 'official'):
            gate.require_hgm(new, candidate)

    def test_upstream_update_and_retry_with_mirror_already_advanced(self):
        self.git('switch', '-q', 'main')
        with (self.ui / 'app.js').open('a') as f:
            f.write('const row = \'<button data-act="example-open">Inspect space</button>\';\n')
            f.write('if (allowed) { const extra = document.createElement("button"); '
                    'extra.dataset.act = "example-apply"; }\n')
        tip = self.commit()
        self.git('switch', '-q', 'develop')
        self.git('merge', '--no-ff', '-qm', 'Synthetic integration', tip)
        candidate = self.git('rev-parse', 'HEAD')
        for previous in (self.before, candidate):
            report = gate.compare(self.record, previous, tip, candidate)
            self.assertFalse(report['approved_sources'])
            self.assertEqual(report['unreviewed'][0]['path'], 'ui/app.js')
            signals = report['incoming'][0]['added']
            self.assertTrue(any('example-open' in token for token in signals))
            self.assertIn('.dataset.act', signals)
        # Approving only one side can never mask an unresolved integration.
        reviewed = dict(upstream=tip, sources=gate.snapshot(candidate))
        for key in reviewed:
            partial = {**self.record, key: reviewed[key]}
            self.assertFalse(gate.compare(partial, self.before, tip, candidate)['approved_sources'])
        self.assertTrue(gate.compare(reviewed, self.before, tip, candidate)['approved_sources'])
        # Losing a fork-only feature during a subsequent merge is also a failure.
        (self.ui / 'fork.js').unlink()
        changed = gate.compare(reviewed, candidate, tip, self.commit())
        self.assertFalse(changed['approved_sources'])
        self.assertEqual(changed['unreviewed'][0]['change'], 'removed')

    def test_source_changes_even_when_the_action_names_stay_identical(self):
        original = self.ui / 'fork.js'
        for change in ['document.addEventListener("keydown", handle);', 'if (safe) doIt();',
                       'banner.before(button);', 'button.disabled = true;', 'button.textContent = "Moved";']:
            original.write_text('const button = \'<button data-act="fork-only">Fork</button>\';\n' + change)
            report = gate.compare(self.record, self.before, self.up, self.commit())
            self.assertFalse(report['approved_sources'], change)
        original.rename(self.ui / 'moved.ts')
        (self.ui / 'feature.xyz').write_text('generated dialog')
        (self.ui / 'style.css').write_text('button { display: none; }')
        (self.ui / 'de.json').write_text('{"label":"Test"}')
        report = gate.compare(self.record, self.before, self.up, self.commit())
        self.assertFalse(report['approved_sources'])
        self.assertEqual({row['path'] for row in report['unreviewed']},
                         {'ui/fork.js', 'ui/moved.ts', 'ui/style.css', 'ui/feature.xyz', 'ui/de.json'})

    def test_docs_only_change_does_not_require_a_new_record(self):
        (self.root / 'README.md').write_text('A note')
        self.assertTrue(gate.compare(self.record, self.before, self.up, self.commit())['approved_sources'])

    def test_release_after_upstream_notes_uses_actual_integrated_history(self):
        self.git('switch', '-q', 'main')
        (self.root / 'README.md').write_text('New release notes')
        tip = self.commit()
        self.git('update-ref', 'refs/remotes/upstream/main', tip)
        self.git('switch', '-q', 'develop')
        self.git('merge', '--no-ff', '-qm', 'Documentation', tip)
        candidate = self.git('rev-parse', 'HEAD')
        self.assertEqual(gate.integrated_hgm(candidate), tip)
        self.assertTrue(gate.compare(self.record, candidate, tip, candidate)['approved_sources'])
        # A later code change still invalidates the old pin, even if a merge
        # resolution discarded that change from the resulting fork tree.
        self.git('switch', '-q', 'main')
        (self.ui / 'added.js').write_text('addEventListener("keydown", handle);')
        changed = self.commit()
        self.git('update-ref', 'refs/remotes/upstream/main', changed)
        self.git('switch', '-q', 'develop')
        self.git('merge', '-s', 'ours', '--no-ff', '-qm', 'Missed UI', changed)
        candidate = self.git('rev-parse', 'HEAD')
        self.assertEqual(gate.integrated_hgm(candidate), changed)
        self.assertFalse(gate.compare(self.record, candidate, changed, candidate)['approved_sources'])

    def test_owner_preparation_rechecks_both_reports_for_the_exact_release(self):
        (self.root / gate.RECORD).write_text(json.dumps(self.record))
        candidate = self.commit()
        evidence = self.root / 'checks'
        evidence.mkdir()
        journey = evidence / 'paired-ui.json'
        journey.write_text(json.dumps(self.evidence(candidate)))
        with patch.object(sys, 'argv', ['check', '--release', '--output', str(evidence)]):
            self.assertEqual(gate.main(), 0)
        gate.require_release(evidence, candidate)
        with self.assertRaises(ValueError):
            gate.require_release(evidence, candidate, '1.69.1-dev.2')
        journey.write_text(json.dumps(dict(self.evidence(candidate), stagedVersion='1.69.1-dev.2')))
        gate.require_release(evidence, candidate, '1.69.1-dev.2')
        with self.assertRaises(ValueError):
            gate.require_release(evidence, candidate, '1.69.1-dev.1')
        with self.assertRaises(ValueError):
            gate.require_release(evidence, self.before)
        path = evidence / 'ui-compatibility.json'
        good = path.read_bytes()
        for field in ('paired', 'approved_sources', 'review_unchanged'):
            path.write_text(json.dumps({**json.loads(good), field: False}))
            with self.assertRaises(ValueError):
                gate.require_release(evidence, candidate)
        path.write_bytes(good)
        for changes in (dict(candidate=self.before), dict(plate={}), dict(sections={}), dict(status='failed')):
            journey.write_text(json.dumps({**self.evidence(candidate), **changes}))
            with self.assertRaises(ValueError):
                gate.require_release(evidence, candidate)
        journey.unlink()
        with self.assertRaises(ValueError):
            gate.require_release(evidence, candidate)

    def test_native_vendor_behavior_is_reviewed(self):
        source = self.root / 'vendor' / 'poc' / 'dialog.py'
        source.parent.mkdir(parents=True)
        source.write_text('def select_folder(): return None')
        report = gate.compare(self.record, self.before, self.up, self.commit())
        self.assertFalse(report['approved_sources'])
        self.assertEqual(report['unreviewed'][0]['path'], 'vendor/poc/dialog.py')

    def test_sync_cannot_change_its_own_record(self):
        import json
        record = self.root / gate.RECORD
        record.parent.mkdir(exist_ok=True)
        record.write_text(json.dumps(self.record))
        previous = self.commit()
        (self.ui / 'fork.js').unlink()
        candidate = self.commit()
        record.write_text(json.dumps(dict(self.record, sources=gate.snapshot(candidate))))
        candidate = self.commit()
        evidence = self.root / 'checks'
        evidence.mkdir()
        (evidence / 'paired-ui.json').write_text(json.dumps(self.evidence(candidate)))
        with patch.object(sys, 'argv', ['check', '--upstream', self.up, '--previous', previous,
                                       '--output', str(evidence)]):
            self.assertEqual(gate.main(), 1)
        result = json.loads((evidence / 'ui-compatibility.json').read_text())
        self.assertTrue(result['paired'])
        self.assertFalse(result['review_unchanged'])

    @staticmethod
    def evidence(candidate):
        effects = [dict(width=w, opened=True, guarded=True, count=1) for w in (1440, 520)]
        return dict(candidate=candidate, stagedCandidate=candidate, status='passed',
                    rails={'garage': {'desktop': ['mine'], 'compact': ['mine']}},
                    sections={k: dict(controls=3, visible=2, enabled=1, helpTested=dict(Default=0, Zema=1))
                              for k in gate.SECTIONS},
                    plate={k: dict(invalid=True, edited=True, reset=True) for k in ('Default', 'Zema')},
                    subtabs={k: dict(garage='share props special police add trunks mine merge'.split(),
                                     wardrobe='weapons outfits editor fursuit barber tools clothing'.split())
                             for k in ('Default', 'Zema')},
                    showroom=dict(sameRecord=True, installedAgain=True, privateBuffersFreed=True, reducedMotion=True),
                    map={'Default': ['places'], 'Zema': ['places']},
                    builder={name: dict(placed=1, undone=True, focused=True) for name in ('Default', 'Zema')},
                    journeys=['rail', 'compact', 'search-empty', 'dialog-cancel', 'dynamic-tab', 'escape', 'plate-reset'],
                    update=dict(Default=effects, Zema=effects, rejected=['missing', 'unreachable']))

    def test_stale_incomplete_and_different_effects_block_publication(self):
        report = self.evidence(self.before)
        self.assertTrue(gate.paired(report, self.before))
        self.assertFalse(gate.paired(report, self.up))
        self.assertFalse(gate.paired({}, self.before))
        self.assertFalse(gate.paired({**report, 'sections': {}}, self.before))
        self.assertFalse(gate.paired({**report, 'journeys': []}, self.before))
        self.assertFalse(gate.paired({**report, 'plate': {}}, self.before))
        self.assertFalse(gate.paired({**report, 'showroom': {}}, self.before))
        for design in ('Default', 'Zema'):
            partial = self.evidence(self.before)
            partial['builder'][design]['undone'] = False
            self.assertFalse(gate.paired(partial, self.before))
            del partial['builder'][design]
            self.assertFalse(gate.paired(partial, self.before))
        for missing in ({}, {'Default': ['places'], 'Zema': []}, {'Default': ['wrong'], 'Zema': ['wrong']}):
            self.assertFalse(gate.paired({**report, 'map': missing}, self.before))
        self.assertFalse(gate.paired({**report, 'stagedCandidate': self.up}, self.before))
        self.assertFalse(gate.paired({**report, 'rails': {}}, self.before))
        partial = self.evidence(self.before)
        partial['rails']['garage']['compact'] = ['search']
        self.assertFalse(gate.paired(partial, self.before))
        partial = self.evidence(self.before)
        del partial['subtabs']
        self.assertFalse(gate.paired(partial, self.before))
        partial = self.evidence(self.before)
        del partial['subtabs']['Zema']
        self.assertFalse(gate.paired(partial, self.before))
        partial = self.evidence(self.before)
        for design in partial['subtabs'].values():
            design['wardrobe'].remove('barber')
        self.assertFalse(gate.paired(partial, self.before))
        for change in (dict(controls=2), dict(controls=4), dict(enabled=0), dict(helpTested={'Default': 0})):
            partial = self.evidence(self.before)
            partial['sections']['money'].update(change)
            self.assertFalse(gate.paired(partial, self.before))
        wrong_name = dict(report['sections'])
        wrong_name['unknown'] = wrong_name.pop('garage')
        self.assertFalse(gate.paired({**report, 'sections': wrong_name}, self.before))
        report['sections']['money'] = dict(controls=0, visible=0, enabled=0)
        self.assertFalse(gate.paired(report, self.before))
        report = self.evidence(self.before)
        report['update']['Zema'] = report['update']['Zema'][:1]
        self.assertFalse(gate.paired(report, self.before))
        with self.assertRaises(ValueError):
            gate.compare(self.record, self.before, 'HEAD', self.before)

    def test_real_gate_is_inside_testing_and_keeps_atomic_publication(self):
        source = (ROOT / 'tools/fork_sync.py').read_text(encoding='utf-8')
        gate_run = source.index("run(sys.executable, 'tools/ui_compatibility.py'")
        self.assertLess(source.index("'fork/tests'"), gate_run)
        self.assertLess(gate_run, source.index("'--atomic'"))
        self.assertIn("sha('HEAD') != report['candidate']", source)
        self.assertIn("report['enhanced_before'], 'HEAD', '--', *protected", source)
        self.assertIn('if fork_tests.returncode:', source)
        workflow = (ROOT / '.github/workflows/upstream-sync.yml').read_text(encoding='utf-8')
        self.assertIn('npm ci --ignore-scripts', workflow)
        self.assertIn('FORK_SYNC_OUTPUT:', workflow)
        self.assertIn('if: always()', workflow)
        release = (ROOT / '.github/workflows/development-downloads.yml').read_text(encoding='utf-8')
        self.assertIn('python tools/ui_compatibility.py --release --output', release)
        self.assertIn('FORK_SYNC_OUTPUT=', release)
        # A failed or unassigned OS must only block its own native job.
        # The paired browser journey still gates every public package.
        self.assertIn('::ZemaDesign::test_browser', release)
        self.assertIn('FORK_RELEASE_VERSION:', release)
        self.assertIn('name: paired-editor', release)
        for job, target in [('windows', 'windows-x64'), ('linux', 'linux-x64'),
                            ('intel', 'macos-x64'), ('arm', 'macos-arm64')]:
            source = release.split(f'\n  source_{job}:\n', 1)[1].split('\n\n', 1)[0]
            native = release.split(f'\n  native_{job}:\n', 1)[1].split('\n\n', 1)[0]
            self.assertNotIn('needs:', source)
            self.assertIn(f"inputs.platform == '{target}'", source)
            self.assertIn(f'TARGET: {target}', source)
            self.assertIn(f'TARGET: {target}', native)
            self.assertIn(f'needs: [compatibility, source_{job}]', native)
            self.assertNotIn('always()', native.split('steps:', 1)[0])
            self.assertIn('source_steps', source)
            self.assertIn('native_steps', native)
        self.assertIn('python -m pytest tests -q', release)
        self.assertIn('python -m pytest fork/tests -q', release)
        self.assertIn('fork/desktop/check-upgrade.py', release)
        self.assertIn('fork/desktop/check-existing-package.py', release)
        self.assertIn('development-${{ env.TARGET }}', release)
        fallback = (ROOT / '.github/workflows/mac-development-fallback.yml').read_text(encoding='utf-8')
        for workflow in (release, fallback):
            self.assertIn('git remote add upstream ' + gate.HGM, workflow)
            self.assertIn('git fetch --no-tags upstream refs/heads/main:refs/remotes/upstream/main', workflow)
            self.assertIn('python tools/ui_compatibility.py --release --output', workflow)
        self.assertIn('needs: compatibility', fallback)
