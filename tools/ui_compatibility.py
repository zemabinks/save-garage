"""Read-only local and sync checks for the two fork interfaces.

The reviewed sources, not origin/main (which can advance on failure), are the
baseline. Compare Git blobs, not just literal data-act values. A moved button,
a translation, a CSS visibility rule and a changed handler all require review.
The token index is for triage only. It never grants compatibility.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
RECORD = 'fork/ui-review.json'
CONTROLS = 'fork/desktop/gui/paired-controls.json'
RAILS = 'fork/desktop/gui/paired-rails.json'
HGM = 'https://github.com/NotHGM/save-garage.git'
OBJECT = re.compile(r'[a-f0-9]{40}')
# Include unknown file types in application directories. This also covers
# conditional server responses and controls constructed by the native shells.
SURFACES = ('ui/', 'desktop/', 'fork/desktop/', 'engine/', 'vendor/')
SECTIONS = frozenset('world body npcswap wardrobe garage ammo consumables money completion missions '
                     'trophies stats teleport builder fix all data'.split())
MEDIA = ('.webp', '.png', '.jpg', '.jpeg', '.woff', '.woff2', '.ico', '.icns', '.gif')
SIGNALS = re.compile(
    r'''data-[\w-]+\s*=\s*['"][\w.:/-]+|(?:\.dataset\.|data-)[\w-]+'''
    r'''|<(?:button|label|input|form|details|summary|dialog|a|textarea|select|option|nav)\b'''
    r'''|(?:SECTIONS|TASKS|aria-[\w-]+|tabindex|createElement|addEventListener|keydown|keyup|click|disabled|hidden|inert)\b'''
    r'''|\b(?:key|code|a|act)\s*===?\s*['"][^'"\r\n]{1,60}['"]'''
    r'''|\b(?:function|def)\s+\w+''', re.I)


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def valid(oid):
    if not isinstance(oid, str) or not OBJECT.fullmatch(oid):
        raise ValueError('Expected a full Git object id')
    return oid


def ancestor(before, after):
    if subprocess.run(['git', 'merge-base', '--is-ancestor', valid(before), valid(after)], cwd=ROOT).returncode:
        raise ValueError('Missing or divergent review history. Check both source histories.')


def integrated_hgm(candidate):
    """Pin the last unambiguous HGM commit actually merged into this tree."""
    if git('remote', 'get-url', 'upstream').decode().strip() != HGM:
        raise ValueError('Check the official upstream URL before reviewing the UI.')
    official = valid(git('rev-parse', '--verify', 'refs/remotes/upstream/main^{commit}').decode().strip())
    bases = git('merge-base', '--all', official, valid(candidate)).decode().splitlines()
    if len(bases) != 1:
        raise ValueError('The integrated HGM history is ambiguous.')
    return valid(bases[0])


def require_hgm(tip, candidate):
    if integrated_hgm(candidate) != valid(tip):
        raise ValueError('Pin the most recent integrated HGM main revision. Check the independently fetched history.')


def surface(path):
    if path.startswith(('fork/desktop/gui/', 'tests/', 'fork/tests/')):
        return False
    if path.startswith(SURFACES):
        return not path.lower().endswith(MEDIA + ('.md',))
    return path.endswith(('.html', '.js', '.mjs', '.css', '.ts', '.tsx', '.jsx', '.swift', '.cs'))


def snapshot(tree):
    files = {}
    for entry in git('ls-tree', '-r', '-z', valid(tree)).split(b'\0'):
        if not entry:
            continue
        header, name = entry.split(b'\t', 1)
        path = name.decode('utf-8')
        if not surface(path):
            continue
        mode, kind, oid = header.decode('ascii').split()
        if kind != 'blob' or mode not in ('100644', '100755'):
            raise ValueError('Unexpected UI entry ' + path)
        files[path] = valid(oid)
    if not files:
        raise ValueError('Empty UI inventory')
    return files


def tokens(oid):
    if not oid:
        return Counter()
    data = git('cat-file', 'blob', valid(oid))
    if b'\0' in data[:4096]:
        return Counter()
    return Counter(SIGNALS.findall(data.decode('utf-8', 'replace')))


def changes(before, after):
    """Report differences, including name changes and moves with zero token delta."""
    result = []
    for path in sorted(before.keys() | after.keys()):
        old, new = before.get(path), after.get(path)
        if old == new:
            continue
        left, right = tokens(old), tokens(new)
        result.append(dict(path=path, change='added' if not old else 'removed' if not new else 'changed',
                           before=old, after=new, removed=dict(left-right), added=dict(right-left)))
    return result


def compare(record, previous, tip, candidate):
    reviewed = valid(record['upstream'])
    ancestor(reviewed, tip)
    ancestor(tip, candidate)
    ancestor(previous, candidate)
    # Even an already-merged candidate, a renamed control or a failed sync
    # with an up-to-date mirror must pass both comparisons independently.
    latest = snapshot(candidate)
    upstream = changes(snapshot(reviewed), snapshot(tip))
    fork = changes(record['sources'], latest)
    return dict(candidate=candidate, previous=previous, upstream=tip, reviewed=reviewed,
                incoming=upstream, unreviewed=fork, merged=changes(snapshot(previous), latest),
                approved_sources=not upstream and not fork)


def paired(data, candidate):
    """Only accept the complete, committed two-profile journey."""
    if data.get('candidate') != candidate or data.get('stagedCandidate') != candidate or data.get('status') != 'passed':
        return False
    sections = data.get('sections', {})
    reviewed = json.loads(git('show', valid(candidate) + ':' + CONTROLS))
    if set(sections) != SECTIONS or set(reviewed) != SECTIONS:
        return False
    layouts = json.loads(git('show', valid(candidate) + ':' + RAILS))
    if not layouts or not set(layouts) <= SECTIONS or not all(layouts.values()):
        return False
    if data.get('rails') != {tab: dict(desktop=sorted(rows), compact=sorted(rows))
                             for tab, rows in layouts.items()}:
        return False
    for tab, s in sections.items():
        counts = reviewed[tab].values()
        if not counts or any(type(n) is not int or n < 1 for n in counts):
            return False
        if not all(type(s.get(key)) is int for key in ('controls', 'visible', 'enabled')):
            return False
        if not (sum(counts) == s['controls'] >= s['visible'] >= s['enabled'] > 0):
            return False
        help_tested = s.get('helpTested', {})
        if set(help_tested) != {'Default', 'Zema'} or any(type(n) is not int or n < 0 for n in help_tested.values()):
            return False
    if data.get('journeys') != ['rail', 'compact', 'search-empty', 'dialog-cancel', 'dynamic-tab', 'escape', 'plate-reset']:
        return False
    expected_plate = {'invalid': True, 'edited': True, 'reset': True}
    if data.get('plate') != {'Default': expected_plate, 'Zema': expected_plate}:
        return False
    if data.get('builder') != {name: dict(placed=1, undone=True, focused=True) for name in ('Default', 'Zema')}:
        return False
    expected_subtabs = dict(
        garage=['share', 'props', 'special', 'police', 'add', 'trunks', 'mine', 'merge'],
        wardrobe=['weapons', 'outfits', 'editor', 'fursuit', 'barber', 'tools', 'clothing'],
    )
    if data.get('subtabs') != {name: expected_subtabs for name in ('Default', 'Zema')}:
        return False
    # Each shortcut must land on its reviewed filter group. Equal lists
    # alone would accept a group silently missing from both journeys.
    prefix = 'input checkbox group-on='
    groups = sorted(key[len(prefix):] for key in reviewed['teleport'] if key.startswith(prefix))
    if not groups or data.get('map') != {name: groups for name in ('Default', 'Zema')}:
        return False
    if data.get('showroom') != dict(sameRecord=True, installedAgain=True, privateBuffersFreed=True, reducedMotion=True):
        return False
    update = data.get('update', {})
    expected = [dict(width=w, opened=True, guarded=True, count=1) for w in (1440, 520)]
    return (update.get('Default') == update.get('Zema') == expected and
            update.get('rejected') == ['missing', 'unreachable'])


def require_release(directory, candidate, version=None):
    """Recheck the downloaded reports against the exact release and local history."""
    valid(candidate)
    paths = [directory / name for name in ('ui-compatibility.json', 'paired-ui.json')]
    if any(p.is_symlink() or not p.is_file() for p in paths):
        raise ValueError('Missing compatibility evidence. Supply the two reports for this release.')
    report, journey = [json.loads(p.read_bytes()) for p in paths]
    if (not isinstance(report, dict) or report.get('candidate') != candidate or
            report.get('status') != 'passed' or report.get('review_unchanged') is not True or
            report.get('paired') is not True or report.get('approved_sources') is not True or
            not isinstance(journey, dict) or not paired(journey, candidate) or
            (version is not None and journey.get('stagedVersion') != version)):
        raise ValueError('Incomplete or mismatched UI compatibility evidence.')
    record = json.loads(git('show', candidate + ':' + RECORD))
    reviewed = compare(record, candidate, integrated_hgm(candidate), candidate)
    if not reviewed['approved_sources'] or any(report.get(k) != v for k, v in reviewed.items()):
        raise ValueError('The compatibility report does not match the reviewed release history.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--upstream', help='Full verified HGM main commit')
    source.add_argument('--release', action='store_true', help='Check a prepared build against its reviewed HGM base')
    parser.add_argument('--previous', help='Full pre-merge fork develop commit')
    parser.add_argument('--output', type=Path, help='Require browser evidence and save the comparison here')
    parser.add_argument('--propose', action='store_true', help='Print a review record for the staged tree, no writes')
    args = parser.parse_args()
    candidate = git('rev-parse', 'HEAD').decode().strip()
    if args.propose:
        if args.output or args.previous or args.release:
            parser.error('A proposal cannot run as a check')
        tip = valid(args.upstream)
        require_hgm(tip, candidate)
        tree = git('write-tree').decode().strip()
        print(json.dumps(dict(upstream=tip, sources=snapshot(tree)), indent=2, sort_keys=True))
        return 0
    record = json.loads(git('show', candidate + ':' + RECORD))
    if args.release:
        if args.previous or not args.output:
            parser.error('A release requires paired evidence from this commit')
        args.previous = candidate
        # A reviewed base may predate a documentation-only sync. Compare
        # actual integrated upstream changes with the record in both paths.
        tip = integrated_hgm(candidate)
    else:
        tip = valid(args.upstream)
        require_hgm(tip, candidate)
    report = compare(record, args.previous or candidate, tip, candidate)
    ok = report['approved_sources']
    if args.output:
        if not args.previous:
            parser.error('A sync requires its original develop commit')
        if git('status', '--porcelain', '--untracked-files=no').strip():
            raise ValueError('The tested files differ from the committed candidate.')
        # A merge may not grant itself approval by replacing the review record.
        # Intentional review updates are integrated on the fork first.
        unchanged = not git('diff', '--name-only', args.previous, candidate, '--', RECORD).strip()
        report['review_unchanged'] = unchanged
        evidence = args.output / 'paired-ui.json'
        report['paired'] = evidence.is_file() and paired(json.loads(evidence.read_text(encoding='utf-8')), candidate)
        ok = ok and report['paired'] and unchanged
        report['status'] = 'passed' if ok else 'integration_required'
        (args.output / 'ui-compatibility.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    else:
        print(json.dumps(report, indent=2))
    if not ok:
        print('UI integration required. Check both histories and browser evidence. See fork/UI-COMPATIBILITY.md.',
              file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
