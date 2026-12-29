"""Xbox Send back with a silent Windows helper or a slow cloud. No account, console or network."""
import sys
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_xbox_net_157 as net
import test_xbox_save_153 as saves
from xbox_cloud import errors


class SilentPipe(net.Pipe):
    """The broker stays open but stops answering; always let a blocked test thread out on cleanup."""
    def __init__(self, pause='read'):
        super().__init__()
        self.pause = pause
        self.entered, self.release, self.finished = threading.Event(), threading.Event(), threading.Event()

    def block(self):
        self.entered.set()
        if not self.release.wait(5):
            raise AssertionError('The Xbox job waited for the pipe indefinitely')

    def flush(self):
        if self.pause == 'flush':
            self.block()

    def readline(self):
        if self.pause == 'read':
            self.block()
        return super().readline()

    def close(self):
        super().close()
        self.finished.set()


class BrokerDeadline(unittest.TestCase):
    def stalled(self, pause='read'):
        slow, fresh = SilentPipe(pause), net.Pipe()
        self.addCleanup(slow.release.set)
        broker = net.make_broker(slow, fresh)
        broker.exchange_seconds = .25
        broker.close_seconds = .25
        storage, logs = net.make_storage(broker)
        return slow, fresh, broker, storage, logs

    def test_silent_lock_is_not_acquired_twice_and_can_be_released(self):
        slow, fresh, broker, storage, logs = self.stalled()
        with self.assertRaises(errors.NetFailure) as failure:
            storage.acquire_lock()
        self.assertTrue(slow.entered.is_set())
        self.assertEqual(failure.exception.code, 'xbox_broker_closed')
        self.assertIn('timed out', str(failure.exception))
        self.assertIn('not sent again', str(failure.exception))
        self.assertNotIn('xuid(', str(logs))
        self.assertEqual(len(net.sent(slow, '/lock?')), 1)
        self.assertTrue(broker.dropped)
        ext = storage.lock_ext
        storage.release_lock()
        self.assertEqual([(c['method'], c['headers']['x-xbl-lock-ext']) for c in net.sent(fresh)], [('DELETE', ext)])
        slow.release.set()
        self.assertTrue(slow.finished.wait(2))
        self.assertIs(broker.stream, fresh)

    def test_silent_update_is_never_replayed_even_if_the_flush_stalls(self):
        for pause in ('read', 'flush'):
            with self.subTest(pause=pause):
                slow, fresh, broker, storage, _ = self.stalled(pause)
                with self.assertRaises(errors.NetFailure) as failure:
                    storage.update({'fileName': 'SARC0003,savedGame'}, {'atoms': [
                        {'name': 'Save Game Data', 'atom': 'c57403dc-71fb-4b2c-a050-c30b133bbf00,binary'}]}, '"1"')
                self.assertIn('UpdateSavedGame', str(failure.exception))
                self.assertIn('not sent again', str(failure.exception))
                self.assertEqual(len(net.sent(slow)), 1)
                self.assertFalse(net.sent(fresh))
                self.assertTrue(broker.dropped)
                slow.release.set()
                self.assertTrue(slow.finished.wait(2))

    def test_read_can_reconnect_and_a_late_answer_stays_on_the_old_pipe(self):
        slow, fresh, broker, storage, _ = self.stalled()
        self.assertEqual(len(storage.list_containers()[0]), 2)
        self.assertEqual(broker.restarts, 1)
        slow.release.set()
        self.assertTrue(slow.finished.wait(2))
        self.assertIs(broker.stream, fresh)
        self.assertEqual(len(storage.list_containers()[0]), 2)
        self.assertEqual(len(net.sent(slow)), 1)
        self.assertEqual(len(net.sent(fresh)), 2)

    def test_shutdown_does_not_wait_forever_or_reconnect(self):
        slow, fresh, broker, _, _ = self.stalled()
        broker.close()
        self.assertIsNone(broker.stream)
        self.assertFalse(broker.dropped)
        self.assertFalse(fresh.sent)
        slow.release.set()
        self.assertTrue(slow.finished.wait(2))


class Progress(saves.Base):
    def test_send_and_restore_have_distinct_stages_in_order(self):
        slot, _ = self.open()
        saves.app.job_patch(slot['file'], self.cash_edit(slot, 777))
        for restore in (False, True):
            with self.subTest(restore=restore), patch.object(saves.app, 'stage') as stage:
                self.c.upload(restore=restore)
                stages = [call.args[0] for call in stage.call_args_list]
                self.assertEqual(stages, ['xbox_preparing', 'xbox_connecting', 'xbox_backing_up', 'xbox_uploading',
                                          'xbox_verifying', 'xbox_finishing', 'xbox_restored' if restore else 'xbox_uploaded'])
                self.assertEqual(self.c.transfer['status'], 'verified')

    def test_batch_and_editor_must_still_match_inside_the_job(self):
        slot, _ = self.open()
        saves.app.job_patch(slot['file'], self.cash_edit(slot, 777))
        confirmed = dict(confirmed=True, batch=self.c.batch.name, selectionId=saves.app.STATE['selectionId'])
        with patch('xbox_cloud.controller.os', SimpleNamespace(name='nt')), \
             patch.object(saves.app, 'start_job', lambda kind, run: run()):
            for field in ('batch', 'selectionId'):
                with self.subTest(field=field), self.assertRaises(saves.app.Fail) as error:
                    self.c.dispatch('upload', {**confirmed, field: 'other'})
                self.assertEqual(error.exception.code, 'selection_changed')
        self.assertEqual(self.c.storage.writes, [])

    def test_multiple_saves_refresh_once_after_the_last_verification(self):
        self.open()
        for slot in saves.app.STATE['slots']:
            saves.app.job_patch(slot['file'], self.cash_edit(slot, 789))
        with patch.object(saves.app, 'stage') as stage:
            self.c.upload()
        self.assertEqual(len(self.c.storage.writes), 2)
        stages = [call.args[0] for call in stage.call_args_list]
        self.assertEqual(stages.count('xbox_verifying'), 2)
        self.assertEqual(stages.count('xbox_finishing'), 1)
        self.assertEqual(stages[-3:], ['xbox_verifying', 'xbox_finishing', 'xbox_uploaded'])

    def test_verified_write_with_failed_local_refresh_keeps_the_undo_copy(self):
        slot, _ = self.open()
        saves.app.job_patch(slot['file'], self.cash_edit(slot, 777))
        with patch.object(self.c, 'adopt', side_effect=OSError('disk full')):
            self.c.upload()
        self.assertEqual(self.c.transfer['status'], 'verified')
        self.assertTrue(self.c.transfer['refreshFailed'])
        self.assertEqual(len(self.c.storage.writes), 1)
        self.assertTrue(self.c.public()['canRestore'])
        self.c.upload(restore=True)
        self.assertFalse(self.c.transfer.get('refreshFailed'))

    def test_only_a_valid_local_request_id_is_echoed_and_confirmation_is_still_required(self):
        ident = 'e63075a7c4124259912c4cd1515ead59'
        with patch('xbox_cloud.controller.os', SimpleNamespace(name='nt')), \
             patch.object(saves.app, 'start_job', return_value=33) as start:
            for action in ('upload', 'restore', 'putback'):
                with self.assertRaisesRegex(saves.app.Fail, 'xbox_confirm_needed'):
                    self.c.dispatch(action, {'requestId': ident})
                for bad in (None, {}, 'name', ident + 'a', 'z' * 32):
                    with self.assertRaisesRegex(saves.app.Fail, 'bad_request'):
                        self.c.dispatch(action, {'confirmed': True, 'requestId': bad})
                start.assert_not_called()
                result = self.c.dispatch(action, {'confirmed': True, 'requestId': ident})
                self.assertEqual(result, {'job': 33})
                self.assertEqual(start.call_args.kwargs, {'target': {'xboxRequest': ident}})
                start.reset_mock()
