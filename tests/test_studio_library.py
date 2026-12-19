"""Synthetic Studio library checks. No installed model pack required."""
import base64
import hashlib
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'scripts')]
import mmhq
import convert_studio_previews as preview


class StudioLibraryTests(unittest.TestCase):
    def test_only_the_reviewed_catalog_is_advertised(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / mmhq.INSPECTION
            self.assertFalse(mmhq._inspection(folder))
            target.write_bytes(b'{}')
            self.assertFalse(mmhq._inspection(folder))
            with patch.object(mmhq, 'INSPECTION_SHA', hashlib.sha256(b'{}').hexdigest()):
                self.assertTrue(mmhq._inspection(folder))
                target.write_bytes(b'{"modified":true}')
                self.assertFalse(mmhq._inspection(folder))

    def test_preserve_layout_during_lossless_conversion(self):
        pack = {'format': 'sg-preview-colour-v1', 'model': '00000001', 'spec': '00000002',
                'slot': '00000003', 'layout': [3, 1, [0, 1]], 'rows': {'00000004': {
                    'response': [2], 'finish': None, 'key': '123',
                    'data': base64.b64encode(preview.PNG + b'opaque test bytes').decode()}}}
        data = preview.encode(pack)
        meta, images = preview.split(data)
        self.assertNotIn('data', meta['rows']['00000004'])
        self.assertEqual(preview.build(meta, lambda word, limit: images[word]), data)
        with self.assertRaises(ValueError):
            preview.build(meta, lambda word, limit: b'wrong format')
        meta['rows'] = {'../other': {}}
        with self.assertRaises(ValueError):
            preview.build(meta, lambda *_: self.fail('unexpected file read'))
