"""Model destination dialogs preserve cancellation, paths and local-only access."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))
import folder_picker


class FolderPickerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    @unittest.skipIf(sys.platform == "win32", "Double quotes are invalid Windows directory names")
    def test_mac_paths_are_arguments_and_missing_default_uses_existing_parent(self):
        destination = self.root / "Studio Å ' \" $ folders"
        destination.mkdir()
        with mock.patch.object(folder_picker.sys, 'platform', 'darwin'), mock.patch.object(
                folder_picker.subprocess, 'run', return_value=mock.Mock(returncode=0, stdout=str(destination)+'/\n')) as run:
            self.assertEqual(folder_picker.choose(self.root/'not-created'/'models'), str(destination))
        args = run.call_args.args[0]
        self.assertEqual(args[-1], str(self.root))
        self.assertNotIn(str(destination), args[2])
        self.assertFalse((self.root/'not-created').exists())

    def test_cancel_leaves_location_untouched(self):
        with mock.patch.object(folder_picker.sys, 'platform', 'darwin'), mock.patch.object(
                folder_picker.subprocess, 'run', return_value=mock.Mock(returncode=0, stdout='\n')):
            self.assertIsNone(folder_picker.choose(self.root))
        self.assertEqual(list(self.root.iterdir()), [])

    def test_failure_and_timeout_release_single_picker_lock(self):
        for result in (subprocess.TimeoutExpired('picker', 300), OSError('unavailable')):
            with mock.patch.object(folder_picker.sys, 'platform', 'darwin'), mock.patch.object(
                    folder_picker.subprocess, 'run', side_effect=result):
                with self.assertRaisesRegex(folder_picker.PickerError, 'picker_failed'):
                    folder_picker.choose(self.root)
            self.assertFalse(folder_picker.LOCK.locked())

    def test_second_request_cannot_open_another_dialog(self):
        with folder_picker.LOCK, mock.patch.object(folder_picker.sys, 'platform', 'darwin'):
            with self.assertRaisesRegex(folder_picker.PickerError, 'picker_busy'):
                folder_picker.choose(self.root)

    def test_windows_path_is_data_and_cancel_is_empty(self):
        initial = self.root / "Studio Å ' $ folders"
        initial.mkdir()
        with mock.patch.object(folder_picker.sys, 'platform', 'win32'), mock.patch(
                'xbox_cloud.native_bridge.powershell', return_value='system-powershell'), mock.patch.object(
                folder_picker.subprocess, 'run', return_value=mock.Mock(returncode=0, stdout='')) as run:
            self.assertIsNone(folder_picker.choose(initial))
        self.assertEqual(run.call_args.kwargs['env']['SAVEGARAGE_PICKER_FOLDER'], str(initial))
        self.assertNotIn(str(self.root), run.call_args.args[0][-1])
        self.assertIn('-STA', run.call_args.args[0])

    def test_windows_zip_accepts_only_existing_archives_and_keeps_paths_as_data(self):
        archive = self.root / "Tester Å ' $ (1).ZIP"
        archive.touch()
        with mock.patch.object(folder_picker.sys, 'platform', 'win32'), mock.patch(
                'xbox_cloud.native_bridge.powershell', return_value='system-powershell'), mock.patch.object(
                folder_picker.subprocess, 'run', return_value=mock.Mock(returncode=0, stdout=str(archive))) as run:
            self.assertEqual(folder_picker.choose(self.root, 'zip'), str(archive))
            self.assertIn('OpenFileDialog', run.call_args.args[0][-1])
            self.assertIn('-STA', run.call_args.args[0])
            self.assertEqual(run.call_args.kwargs['env']['SAVEGARAGE_PICKER_KIND'], 'zip')
            self.assertNotIn(str(archive), run.call_args.args[0][-1])
            run.return_value.stdout = ''
            self.assertIsNone(folder_picker.choose(self.root, 'zip'))
            for invalid in (self.root, self.root / 'missing.zip', self.root / 'text.txt'):
                run.return_value.stdout = str(invalid)
                with self.assertRaisesRegex(folder_picker.PickerError, 'bad_zip'):
                    folder_picker.choose(self.root, 'zip')

    def test_import_folder_and_zip_have_distinct_modes(self):
        folder = self.root / 'models'
        folder.mkdir()
        archive = folder / 'm.zip'
        archive.touch()
        with mock.patch.object(folder_picker.sys, 'platform', 'darwin'), mock.patch.object(
                folder_picker.subprocess, 'run', return_value=mock.Mock(returncode=0, stdout=str(folder)+'\n')) as run:
            self.assertEqual(folder_picker.choose(self.root, 'folder'), str(folder))
            self.assertEqual(run.call_args.kwargs['env']['SAVEGARAGE_PICKER_KIND'], 'folder')
            run.return_value.stdout = str(archive)+'\n'
            self.assertEqual(folder_picker.choose(self.root, 'zip'), str(archive))
            with self.assertRaisesRegex(folder_picker.PickerError, 'no_folder'):
                folder_picker.choose(self.root, 'folder')
            with self.assertRaisesRegex(folder_picker.PickerError, 'bad_request'):
                folder_picker.choose(self.root, 'anything_else')
