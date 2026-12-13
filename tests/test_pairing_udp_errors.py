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
    def run_pair(self, error):
        discovery, command, client = [MagicMock() for _ in range(3)]
        for sock in (discovery, command, client):
            sock.__enter__.return_value = sock
        discovery.recvfrom.side_effect = error
        command.accept.return_value = client, ('127.0.0.1', 1234)
        prefix, host_id = bytes(range(32)), bytes.fromhex('0123456789ab')
        with tempfile.TemporaryDirectory() as d:
            destination = Path(d) / 'pairing.bin'
            options = dict(ps5Ip='127.0.0.1', hostId=host_id.hex(), systemVersion='0A4F0000',
                           oracleHost='127.0.0.1', oraclePort=1, prefixPath=str(destination), duration=30)
            with patch.object(dt_pair.socket, 'socket', side_effect=[discovery, command]), \
                    patch.object(dt_pair.select, 'select', side_effect=[([discovery], [], []), ([command], [], [])]), \
                    patch.object(dt_pair, 'receive_prefix', return_value=(prefix, host_id)) as receive, \
                    patch.object(dt_pair, 'drop_privileges_from_environment'), patch.object(dt_pair, 'emit'):
                dt_pair.pair(options, bind_ip='127.0.0.1')
                receive.assert_called_once()
                self.assertEqual(destination.read_bytes(), prefix)

    def test_windows_icmp_reset_keeps_pairing_listener_alive(self):
        error = ConnectionResetError('ICMP port unreachable from an earlier announcement')
        error.winerror = 10054
        self.run_pair(error)

    def test_other_socket_errors_still_propagate(self):
        for error in (ConnectionRefusedError('connection refused'), PermissionError('socket permission denied')):
            with self.subTest(error=type(error).__name__), self.assertRaises(type(error)) as caught:
                self.run_pair(error)
            self.assertIs(caught.exception, error)


if __name__ == '__main__':
    unittest.main()
