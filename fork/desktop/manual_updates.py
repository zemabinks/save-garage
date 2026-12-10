"""Manual updates for the separately identified fork distribution; GPL-3.0 + NOTICE.

This never stages or installs an official build, and never uses NotHGM's release key.
The original updater remains unchanged in source/contribution branches.
"""
RELEASES = 'https://github.com/zemabinks/save-garage/releases'


class ManualUpdater:
    def __init__(self, version):
        self.version = version
        self.chosen = None

    def public(self):
        return dict(auto=False, mode='notify', why='fork_manual', flavour=None, status='idle',
                    current=self.version, latest=None, error=None, progress=None, total=None,
                    checked=None, installed=None, notes=RELEASES, phase=None, skip=None,
                    chosen=None, action=None)

    def notes(self):
        return dict(version=None, title='Unofficial development downloads', notes='', cut=False, url=RELEASES)

    def start(self):
        pass

    def check_now(self):
        pass

    def set_auto(self, on):
        pass

    def set_skip(self, version):
        pass

    def ready(self):
        return False

    def install_now(self):
        return 'no_update'
