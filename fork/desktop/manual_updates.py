"""Notify about contribution-fork builds. Installation remains a manual action."""
import json
import re
import threading
import time
import urllib.request

RELEASES = 'https://github.com/zemabinks/save-garage/releases'
FEED = 'https://api.github.com/repos/zemabinks/save-garage/releases?per_page=30'


def version_key(text):
    match = re.fullmatch(r'v?(\d+)\.(\d+)\.(\d+)-dev\.(\d+)', text or '')
    return tuple(map(int, match.groups())) if match else ()


class ManualUpdater:
    def __init__(self, version):
        self.version = version
        self.chosen = None
        self.lock = threading.Lock()
        self.latest = self.checked = self.error = None
        self.checking = False

    def public(self):
        with self.lock:
            status = 'available' if self.latest else 'checking' if self.checking else 'idle'
            return dict(auto=False, mode='notify', why='fork_manual', flavour=None, status=status,
                        current=self.version, latest=self.latest, error=self.error, progress=None, total=None,
                        checked=self.checked, installed=None, notes=RELEASES, phase=None, skip=None,
                        chosen=None, action=None)

    def notes(self):
        return dict(version=self.latest, title='Unofficial development downloads', notes='', cut=False, url=RELEASES)

    def _check(self):
        try:
            request = urllib.request.Request(FEED, headers={'User-Agent': 'GarageDevBuild-update-notifier'})
            with urllib.request.urlopen(request, timeout=8) as response:
                releases = json.loads(response.read(2 << 20))
            tags = [r['tag_name'] for r in releases if r.get('prerelease') and not r.get('draft') and version_key(r.get('tag_name'))]
            latest = max(tags, key=version_key, default='')
            with self.lock:
                self.latest = latest.lstrip('v') if version_key(latest) > version_key(self.version) else None
                self.error = None
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            with self.lock:
                self.error = 'network'
        finally:
            with self.lock:
                self.checked = int(time.time())
                self.checking = False

    def check_now(self):
        with self.lock:
            if self.checking or (self.checked and time.time() - self.checked < 60):
                return
            self.checking = True
        threading.Thread(target=self._check, daemon=True).start()

    def start(self):
        self.check_now()

    def set_auto(self, on):
        pass

    def set_skip(self, version):
        pass

    def ready(self):
        return False

    def install_now(self):
        return 'no_update'
