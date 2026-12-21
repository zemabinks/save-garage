"""A closed announcement port must not end Windows UDP discovery."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'vendor'))
from poc import dt_pair


class AnnouncementErrors(unittest.TestCase):
    def run_pair(self, error, method):
        discovery, command, client = [MagicMock() for _ in range(3)]
        for sock in (discovery, command, client):
            sock.__enter__.return_value = sock
        # Exercise both discovery paths on every host, including Windows without recvmsg.
        if method == 'recvfrom':
            del discovery.recvmsg
        receiver = getattr(discovery, method)
        receiver.side_effect = error
        command.accept.return_value = client, ('127.0.0.1', 1234)
        prefix, host_id = bytes(range(32)), bytes.fromhex('0123456789ab')
        with tempfile.TemporaryDirectory() as d:
            destination = Path(d) / 'pairing.bin'
            options = dict(ps5Ip='127.0.0.1', hostId=host_id.hex(), systemVersion='0A4F0000',
                           oracleHost='127.0.0.1', oraclePort=1, prefixPath=str(destination), duration=30)
            with patch.object(dt_pair.socket, 'IP_PKTINFO', 1, create=True), \
                    patch.object(dt_pair.socket, 'socket', side_effect=[discovery, command]), \
                    patch.object(dt_pair.select, 'select', side_effect=[([discovery], [], []), ([command], [], [])]), \
                    patch.object(dt_pair, 'receive_prefix', return_value=(prefix, host_id)) as receive, \
                    patch.object(dt_pair, 'drop_privileges_from_environment'), patch.object(dt_pair, 'emit'):
                try:
                    dt_pair.pair(options, bind_ip='127.0.0.1')
                finally:
                    receiver.assert_called_once()
                receive.assert_called_once()
                self.assertEqual(destination.read_bytes(), prefix)

    def test_windows_icmp_reset_keeps_pairing_listener_alive(self):
        error = ConnectionResetError('ICMP port unreachable from an earlier announcement')
        error.winerror = 10054
        for method in ('recvfrom', 'recvmsg'):
            with self.subTest(method=method):
                self.run_pair(error, method)

    def test_other_socket_errors_still_propagate(self):
        for error in (ConnectionRefusedError('connection refused'), PermissionError('socket permission denied')):
            for method in ('recvfrom', 'recvmsg'):
                with self.subTest(error=type(error).__name__, method=method):
                    with self.assertRaises(type(error)) as caught:
                        self.run_pair(error, method)
                    self.assertIs(caught.exception, error)


if __name__ == '__main__':
    unittest.main()
