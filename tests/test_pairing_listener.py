"""A failed pairing bind cannot be a timeout. No PS5 or remote calls."""
import errno
import io
import json
from pathlib import Path
import shutil
import socket
import sys
import tempfile
import unittest
from contextlib import ExitStack, redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch

import synth  # noqa: F401
import app

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'vendor'))
from poc import dt_pair  # noqa: E402


class PairingPorts(unittest.TestCase):
    def events(self, directory, udp, tcp):
        request = dict(ps5Ip='127.0.0.1', hostId='AABBCCDDEEFF', systemVersion='14400005',
                       oracleHost='127.0.0.1', oraclePort=9, prefixPath=str(Path(directory) / 'prefix'),
                       discoveryPort=udp, commandPort=tcp, duration=1)
        output = io.StringIO()
        with patch.object(sys, 'argv', ['pair', '-']), patch.object(sys, 'stdin', io.StringIO(json.dumps(request))), \
                patch.object(dt_pair, 'choose_local_ipv4', return_value=('127.0.0.1', 'testing')), \
                patch.object(dt_pair, 'drop_privileges_from_environment', side_effect=AssertionError('unexpected listener')), \
                redirect_stdout(output), \
                self.assertRaises(SystemExit) as exc:
            dt_pair.main()
        self.assertEqual(exc.exception.code, 1)
        for private in [request['ps5Ip'], request['hostId'], request['prefixPath']]:
            self.assertNotIn(private, output.getvalue())
        return [json.loads(v) for v in output.getvalue().splitlines()]

    def from_engine(self, directory, udp, tcp, event):
        child = SimpleNamespace(stdout=iter([json.dumps(event)]), wait=lambda: 1)
        console = dict(host='127.0.0.1', hostId='AABBCCDDEEFF', firmware='14400005')
        with ExitStack() as stack:
            for name, value in dict(DATA=Path(directory), DT_PORTS={'command': tcp, 'discovery': udp, 'data': 1005},
                                    spawn=lambda *a, **k: child, relay=lambda: SimpleNamespace(port=9),
                                    log=lambda *a: None, stage=lambda *a: None, oracle_env=lambda: {},
                                    refused_key_request=lambda *a: None).items():
                stack.enter_context(patch.object(app, name, value))
            stack.enter_context(patch.dict(app.STATE, {'console': console}))
            stack.enter_context(patch.object(app.G, 'holds', return_value=False))
            with self.assertRaises(app.Fail) as exc:
                app.job_pair()
        return exc.exception

    def test_busy_tcp_or_udp_specific_result_and_no_other_process_action(self):
        for kind in (socket.SOCK_STREAM, socket.SOCK_DGRAM):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as d, \
                    socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp, \
                    socket.socket(socket.AF_INET, socket.SOCK_STREAM) as tcp:
                for s in (udp, tcp):
                    # Match the helper's wildcard listener. Windows can bind the
                    # wildcard and a single interface to the same port.
                    s.bind(('0.0.0.0', 0))
                tcp.listen(1)
                u, c = udp.getsockname()[1], tcp.getsockname()[1]
                if kind == socket.SOCK_STREAM:
                    udp.close()
                busy = u if kind == socket.SOCK_DGRAM else c
                events = self.events(d, u, c)
                self.assertEqual(len(events), 1)
                error = self.from_engine(d, u, c, events[0])
                self.assertEqual(error.code, 'port_in_use')
                self.assertEqual(error.info, {'port': busy})
                self.assertIn(str(busy), error.detail)
                self.assertNotIn('timed out', error.detail)
                self.assertEqual(tcp.getsockname()[1], c)

    @unittest.skipUnless(shutil.which('node'), 'Needs Node')
    def test_problem_card_retries_pairing_and_does_not_offer_to_end_a_process(self):
        import test_problem_cards as cards
        result = cards.node("""console.log(JSON.stringify(['mac', 'win', 'linux'].map(os =>
            problemOf({code:'port_in_use', port:1006}, {kind:'pair', os}))));""")
        for card in result:
            self.assertEqual(card['title'], 'Another program is using the PS5 connection')
            self.assertEqual(card['fix'], {'act': 'pair', 'label': 'Start pairing again'})

    def test_windows_busy_and_unrelated_bind_errors_stay_distinct(self):
        class FakeListener:
            def __init__(self, number):
                self.number = number

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def bind(self, addr):
                exc = OSError(errno.EINVAL, 'private address')
                exc.winerror = self.number
                raise exc

        for number, expected in ((10048, 'port_in_use'), (10049, 'pair_failed')):
            with self.subTest(winerror=number), tempfile.TemporaryDirectory() as d:
                with patch.object(dt_pair.socket, 'socket', return_value=FakeListener(number)):
                    event, = self.events(d, 37006, 37004)
                self.assertNotIn('private address', event['message'])
                error = self.from_engine(d, 37006, 37004, event)
                self.assertEqual(error.code, expected)
                if number == 10048:
                    self.assertEqual(error.info, {'port': 37006})

    def test_unrelated_address_error_is_still_pair_failed(self):
        with tempfile.TemporaryDirectory() as d, patch.object(dt_pair, 'pair', side_effect=OSError(errno.EADDRINUSE, 'private')):
            event, = self.events(d, 37006, 37004)
            self.assertNotIn('private', event['message'])
            self.assertEqual(self.from_engine(d, 37006, 37004, event).code, 'pair_failed')

    def test_never_trust_an_unknown_port_or_process_from_the_helper(self):
        with tempfile.TemporaryDirectory() as d:
            for port in (None, -1, 1005, True, '1004'):
                event = dict(type='error', code='port_in_use', port=port, ownTool={'pid': 999})
                error = self.from_engine(d, 1006, 1004, event)
                self.assertEqual((error.code, error.info), ('pair_failed', {}))
