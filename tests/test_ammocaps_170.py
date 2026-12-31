"""Ammo limits as the game has them (GitHub #617): the launchers and throwables have a most of their own, 0 takes an ammo
type away the way the game does, and the consumables the game keeps but never shows are marked."""
import pathlib
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (adds engine/ to sys.path)
import ammo
import consumables
import featurelib as fl
import guns
import money as M
import savedit
from test_guns_155 import ammo_save

J = M.joaat


def rows(b):
    return {(a['inv'], a['type']): a for a in savedit.ammo(fl.Save(b).text(M.SEC_INV))}


class AmmoCaps(unittest.TestCase):
    def setUp(self):
        self.b = ammo_save({J('ammo_pistol'): 40, J('ammo_launched_rpg'): 2, J('ammo_smg'): 90}, {J('ammo_launched_rpg'): 9999, J('ammo_smg'): 30})

    def edit(self, inv, kind, new, more=None):
        a = rows(self.b)[(inv, kind)]
        return savedit.apply(self.b, {'ammo': [{'inv': inv, 'idx': a['idx'], 'value': a['value'], 'newValue': new}] + (more or [])})

    def test_every_type_has_its_most(self):
        full = {**savedit.AMMO_FULL, **savedit.AMMO_NONLETHAL, **savedit.AMMO_CAP}
        self.assertEqual(set(full), set(savedit.AMMO_ITEMS.values()))
        self.assertEqual((rows(self.b)[(0, 'launched_rpg')]['full'], rows(self.b)[(0, 'launched_rpg')]['max']), (5, 5))
        with self.assertRaises(savedit.SaveError):
            self.edit(0, 'launched_rpg', 6)
        self.assertEqual(rows(self.edit(1, 'launched_rpg', 5)[0])[(1, 'launched_rpg')]['value'], 5)     # 9,999 can come down

    def test_zero_takes_the_type_away(self):
        smg = rows(self.b)[(0, 'smg')]
        out, log = self.edit(0, 'pistol', 0, [{'inv': 0, 'idx': smg['idx'], 'value': 90, 'newValue': 300}])
        self.assertEqual([(x['type'], x['from'], x['to']) for x in log], [('pistol', 40, 0), ('smg', 90, 300)])
        now = {k: a['value'] for k, a in rows(out).items()}
        self.assertEqual(now, {(0, 'launched_rpg'): 2, (0, 'smg'): 300, (1, 'launched_rpg'): 9999, (1, 'smg'): 30})
        for inv, who in zip(guns._inventories(fl.Save(out).text(M.SEC_INV))[1], ('lucia', 'jason')):
            guns._view(inv, who)                                                 # still laid out as the game does it
        self.assertIn('pistol', [x['type'] for x in ammo.read(out)['characters'][0]['missing']])      # offered again
        back, _ = ammo.apply(out, {'lucia': ['%08x' % J('ammo_pistol')]})
        self.assertEqual(rows(back)[(0, 'pistol')]['value'], 100)
        with self.assertRaises(savedit.SaveError):
            self.edit(0, 'pistol', -1)

    def test_consumables_the_game_never_shows(self):
        lucia = consumables.read(self.b)['characters'][0]['consumables']
        self.assertEqual({x['key'] for x in lucia if x['unseen']}, {'trauma_kit', 'first_aid_kit', 'energy_bar', 'vet_pills'})


if __name__ == '__main__':
    unittest.main()
