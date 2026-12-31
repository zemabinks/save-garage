# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""1.70.0 (kebbe., Discord, Windows): changing a setting ended with "Problem: internal ... POST /api/update/settings:
FileNotFoundError in write_private". Windows' Controlled Folder Access answers "file not found" when a program may not
create a file in a folder that is there, so nothing said what to do. It is data_folder_denied now, whose card names the
antivirus and Controlled Folder Access; a data folder that is really gone is made again. No PS5 or GarlicSaves needed."""
import errno
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))
import app


class BlockedWrite(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = Path(tmp.name) / 'SaveGarage'
        self.data.mkdir()
        p = patch.object(app, 'DATA', self.data)
        p.start()
        self.addCleanup(p.stop)

    def test_a_new_file_windows_will_not_make_is_a_refused_write(self):
        real = os.open

        def refuse(path, flags, *a, **k):
            if flags & os.O_CREAT:
                raise FileNotFoundError(errno.ENOENT, 'No such file or directory', str(path))
            return real(path, flags, *a, **k)
        with patch.object(app.os, 'open', refuse), self.assertRaises(OSError) as c:
            app.write_private(self.data / 'config.json', '{}')
        self.assertIsInstance(c.exception, PermissionError)
        self.assertEqual(app.os_fail(c.exception).code, 'data_folder_denied')
        self.assertEqual(list(self.data.iterdir()), [])

    def test_a_folder_that_is_gone_is_made_again(self):
        self.data.rmdir()
        app.write_private(self.data / 'config.json', json.dumps({'a': 1}))
        self.assertEqual(json.loads((self.data / 'config.json').read_text('utf-8')), {'a': 1})
        self.assertEqual([p.name for p in self.data.iterdir()], ['config.json'])


if __name__ == '__main__':
    unittest.main()
