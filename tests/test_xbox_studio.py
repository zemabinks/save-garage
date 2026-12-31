"""Send an edited garage after restarting, then restore both original saves. Offline only."""
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_xbox_save_153 as saves
import test_xbox_cloud as cloud
from test_garage_upgrades import _make_garage_save
from test_garage_studio_329 import swap
import app
import featurelib as fl
import garage
import xboxsave


def garage_slot(cash=12):
    raw = _make_garage_save([
        dict(model=model, spot=i, key=0x1001 + i, plate=plate)
        for i, (model, plate) in enumerate([('chavosxs', b'EN4  76T'), ('comet7', b'AR2  28X'), ('tulip', b'NEW  CAR')])
    ])
    # The Xbox fixtures also need the cash stats group and a script ledger.
    entries, sections, *_ = app.money._load(raw)
    blocks = {e[0]: data for e, data in zip(entries, sections)}
    stats = fl.payload(blocks[fl.STATS], fl.STATS)
    stats.update(fl.payload(fl.Save(cloud.cash_save((cash, 34))).text(fl.STATS), fl.STATS))
    blocks[fl.STATS] = cloud.section(fl.CODE, fl.STATS, stats)
    ledger = cloud.section(cloud.SCRIPT, app.money.SEC_LEDGER, {'$0x45a134ec': {}})
    return cloud.jsav_like(list(blocks.items()), [(app.money.SEC_LEDGER, ledger)])


class GarageSend(saves.Base):
    def storage(self):
        with patch.object(cloud, 'story_jsav', garage_slot):
            return cloud.MemoryStorage()

    def downloaded(self):
        result = {}
        for save in self.c.saves:
            name = save['container']
            manifest, _ = self.c.storage.manifest(name)
            data = {a['name']: self.c.storage.download(a['atom']) for a in manifest['atoms']}
            self.assertEqual(data[xboxsave.BLOB_HEADER], xboxsave.save_game_header(data[xboxsave.BLOB_DATA]))
            result[name] = xboxsave.decode(data[xboxsave.BLOB_DATA], saves.KEYS)[0]
        return result

    def test_only_the_edited_save_is_sent_and_the_backup_restores_it(self):
        slot, save = self.open()
        original = self.downloaded()
        target = save['container']
        request, part = swap(original[target], '00001001')
        cars = garage.read(original[target])['vehicles']
        request['plates'] = [{'key': car['key'], 'from': car['plate'], 'to': 'ZE   MAN'} for car in cars]
        app.job_patch(slot['file'], {'garage': request})
        edited = self.in_download(save)
        after = garage.read(edited)['vehicles']
        self.assertEqual([v['plate'] for v in after], ['ZE   MAN'] * 3)
        self.assertIn(part, after[0]['mods']['words'])
        self.assertNotIn('11111111', after[0]['mods']['words'])
        self.assertEqual([v['mods']['words'] for v in after[1:]], [v['mods']['words'] for v in cars[1:]])
        c = self.restart()
        self.assertEqual(c.public()['pending'], 1)
        self.assertEqual(self.downloaded(), original)
        c.upload()
        self.assertEqual(c.transfer['status'], 'verified')
        self.assertEqual(c.storage.writes, [target])
        self.assertEqual(self.downloaded(), {**original, target: edited})
        c.upload(restore=True)
        self.assertEqual(c.transfer['status'], 'verified')
        self.assertEqual(self.downloaded(), original)
