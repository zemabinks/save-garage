"""The wearer index is made only from shipped names and model references."""
import json
import unittest

import synth  # noqa: F401
import app
import npcpiecedata


class GarmentSearch(unittest.TestCase):
    def test_static_aliases_are_exact_and_deduplicated(self):
        payload = app.garment_search()
        self.assertIs(payload, app.garment_search())
        words = json.loads(payload)
        self.assertEqual(set(words), set(npcpiecedata.PIECES))
        for code, (model, group, ix) in npcpiecedata.PIECES.items():
            expected = {model, group, *(npcpiecedata.PEOPLE[i][0] for i in ix)}
            self.assertEqual(set(words[code]), {v for v in expected if v})
            self.assertEqual(len(words[code]), len(set(words[code])))
