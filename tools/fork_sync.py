"""Fork-only CI integration. Never force-push, submit a PR, or publish a release."""
import json
import os
from pathlib import Path
import subprocess
import sys

UPSTREAM = 'https://github.com/NotHGM/save-garage.git'


def synchronize(upstream=UPSTREAM, verify=None, output=None):
    output = Path(output or os.environ.get('FORK_SYNC_OUTPUT', '.fork-sync-output')).resolve()
    output.mkdir(parents=True, exist_ok=True)
    report = {'status': 'checking', 'upstream': upstream}
    log = []

    def run(*args, check=True):
        result = subprocess.run(args, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        log.append('$ ' + ' '.join(args) + '\n' + result.stdout)
        if check and result.returncode:
            raise RuntimeError('Command failed: ' + ' '.join(args))
        return result

    def git(*args, **kw):
        return run('git', *args, **kw)

    def sha(ref):
        return git('rev-parse', ref).stdout.strip()

    def ancestor(a, b):
        r = git('merge-base', '--is-ancestor', a, b, check=False)
        if r.returncode not in (0, 1):
            raise RuntimeError('Could not compare history')
        return r.returncode == 0

    try:
        if git('status', '--porcelain', '--untracked-files=no').stdout.strip():
            raise RuntimeError('Refusing to integrate over uncommitted changes')
        git('fetch', '--prune', 'origin')
        if git('remote', 'get-url', 'upstream', check=False).returncode:
            git('remote', 'add', 'upstream', upstream)
        elif git('remote', 'get-url', 'upstream').stdout.strip() != upstream:
            raise RuntimeError('Unexpected upstream URL')
        git('fetch', 'upstream', 'main')
        tip = sha('FETCH_HEAD')
        report.update(upstream_main=tip, mirror_before=sha('origin/main'), enhanced_before=sha('origin/develop'))
        if not ancestor('origin/main', tip):
            report['status'] = 'mirror_diverged'
            raise RuntimeError('main diverged; preserving both histories for manual review')
        if report['mirror_before'] != tip:
            git('push', 'origin', tip + ':refs/heads/main')
        report['mirror_after'] = tip
        before_doc = git('show', 'origin/develop:CONTRIBUTING.md').stdout
        upstream_doc = git('show', tip + ':CONTRIBUTING.md').stdout
        report['contributing_changed'] = before_doc != upstream_doc
        report['pull_requests_paused'] = 'PR-PAUSE-START' in upstream_doc or 'pull requests are paused' in upstream_doc.lower()
        report['branches_needing_update'] = []
        branches = git('for-each-ref', '--format=%(refname:short)', 'refs/remotes/origin/feature/', 'refs/remotes/origin/fix/').stdout.splitlines()
        for branch in branches:
            if not ancestor(tip, branch):
                report['branches_needing_update'].append(branch.removeprefix('origin/'))
        git('switch', '--detach', 'origin/develop')
        if not ancestor(tip, 'HEAD'):
            if git('merge', '--no-ff', '--no-edit', tip, check=False).returncode:
                report['status'] = 'merge_conflict'
                raise RuntimeError('Integration conflicted; develop was not pushed')
        report['candidate'] = sha('HEAD')
        report['status'] = 'testing'
        if verify:
            verify()
        else:
            run(sys.executable, '-m', 'pytest', 'fork/tests', '-q')
            run(sys.executable, '-m', 'pytest', 'tests', '-q')
            for name in git('ls-files', 'ui/*.js').stdout.splitlines():
                run('node', '--check', name)
        # Both references move together, only by a fast-forward. A concurrent update rejects this push.
        report['status'] = 'publishing'
        git('push', '--atomic', 'origin', 'HEAD:refs/heads/develop', 'HEAD:refs/heads/enhanced/last-known-working')
        report.update(status='passed', enhanced_after=sha('HEAD'))
        return 0
    except Exception as exc:
        if report['status'] == 'testing':
            report['status'] = 'tests_failed'
        elif report['status'] == 'publishing':
            report['status'] = 'publish_failed'
        elif report['status'] == 'checking':
            report['status'] = 'setup_failed'
        report['error'] = str(exc)
        return 1
    finally:
        (output / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
        (output / 'checks.log').write_text('\n'.join(log))
        summary = '# Save Garage fork compatibility\n\n' + '\n'.join('- **%s**: %s' % (k, v) for k, v in report.items()) + '\n'
        (output / 'summary.md').write_text(summary)
        if os.environ.get('GITHUB_STEP_SUMMARY'):
            with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as f:
                f.write(summary)
        print(json.dumps(report, indent=2))


if __name__ == '__main__':
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise SystemExit('This entry point is for an isolated GitHub Actions checkout only.')
    raise SystemExit(synchronize())
