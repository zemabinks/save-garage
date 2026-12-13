"""Windows PS5 first use. No real network, power requests or firewall changes."""
from pathlib import Path
import ipaddress
import json
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / name) for name in ('engine', 'vendor', 'tests')]
import app
from poc import dt_discovery
import test_winfirewall as fw


def test_skip_persists_without_elevation(tmp_path, monkeypatch):
    monkeypatch.setattr(app, 'DATA', tmp_path)
    monkeypatch.setattr(app, 'CFG', {})
    monkeypatch.setattr(app.winfirewall, 'supported', lambda: True)
    monkeypatch.setattr(app.winfirewall, 'status', lambda program: {'supported': True})
    call = fw.Api().call
    with patch.object(app.winfirewall, 'allow') as allow:
        assert not call('GET', '/api/firewall')[1].get('setupSkipped')
        assert call('POST', '/api/firewall/skip')[0] == 200
        assert json.loads((tmp_path / 'config.json').read_text('utf-8')) == {'ps5FirewallSkipped': True}
        assert call('GET', '/api/firewall')[1]['setupSkipped']
        allow.assert_not_called()


def test_firewall_local_only(monkeypatch):
    monkeypatch.setattr(app, 'ALLOW_NETS', [ipaddress.ip_network('192.168.1.0/24')])
    h = app.H.__new__(app.H)
    h.client_address = ('192.168.1.26', 50000)
    h.headers = {'Host': 'localhost'}
    for suffix in ('', '/skip', '/allow', '/disable', '/network-settings'):
        h.path = '/api/firewall' + suffix
        assert not h._local_only(token=False)


def test_network_settings_target_is_fixed(monkeypatch):
    monkeypatch.setattr(app.winfirewall, 'supported', lambda: True)
    with patch.object(app.os, 'startfile', create=True) as launch:
        assert fw.Api().call('POST', '/api/firewall/network-settings', {'target': 'ignored'})[0] == 200
        launch.assert_called_once_with('ms-settings:network-status')


def test_private_network_is_distinct_from_missing_private_rules():
    for category in ('Public', 'Private', 'DomainAuthenticated', ''):
        status = app.winfirewall.evaluate({'profiles': [{'category': category}]}, 'GarageEngine.exe')
        assert status['privateActive'] == (category == 'Private')
        assert status['needsRules']


def test_packaged_windows_uses_same_discovery_without_child(tmp_path, monkeypatch):
    console = dict(host='192.168.1.50', name='PS5', hostId='ABCDEF123456', firmware='0A000001')
    monkeypatch.setattr(app, 'DATA', tmp_path)
    monkeypatch.setattr(app, 'FROZEN', True)
    monkeypatch.setattr(app, 'local_ipv4s', lambda: [('192.168.1.40', '192.168.1.255')])
    with patch.object(sys, 'platform', 'win32'), patch.object(app, 'run_tool', side_effect=AssertionError), \
            patch.object(dt_discovery, 'discover_routes', return_value=[console]) as discover:
        assert app.discover() == [console]
        discover.assert_called_once_with([('', '255.255.255.255'), ('192.168.1.40', '192.168.1.255')], 3)
        assert app.probe_host(console['host']) == console
        discover.assert_called_with([('', console['host'])], 3)
        discover.return_value = [dict(console, hostId='abcdef')]
        assert app.discover() == []
        assert app.probe_host(console['host']) is None
        discover.return_value = []
        assert app.probe_host(console['host']) is None
        with patch.object(app, 'sweep', return_value=[console]) as sweep:
            assert app.discover() == [console]
            sweep.assert_called_once_with()
