"""A user's Studio presets survive browser changes and failed updates."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))
import studio_presets as presets


class StudioPresets(unittest.TestCase):
    def test_merge_migration_delete_and_write_failure(self):
        item = {'id': 'first', 'name': 'My fitment', 'model': '0123abcd', 'items': [[None, 42, '0123abcd']]}
        with tempfile.TemporaryDirectory() as data:
            self.assertEqual(presets.update(data, {'add': [item, item]}), [item])
            self.assertEqual(presets.update(data, {'add': [item]}), [item])
            self.assertEqual(presets.read(data), [item])
            with patch.object(presets.updater, 'write_json', side_effect=OSError), self.assertRaises(OSError):
                presets.update(data, {'remove': 'first'})
            self.assertEqual(presets.read(data), [item])
            with self.assertRaises(presets.PresetError):
                presets.update(data, {'add': [dict(item, items=[[None, -1, '0123abcd']])]})
            self.assertEqual(presets.update(data, {'remove': 'first'}), [])
