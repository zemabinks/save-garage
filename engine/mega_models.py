"""Read the public MM-HQ mirror. No login, persistent ticket or caller-supplied URL."""
import base64
import json
import re
import subprocess
import uuid

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

import model_download as md
import updater


def _ticket(handle, size, configured):
    api = 'https://g.api.mega.co.nz/cs?id=' + str(uuid.uuid4().int % 1000000000)
    proxy, _ = md.system_proxy(api, configured)
    # Only the public file ID travels to the API. Resolve a fresh ticket on retries.
    payload = json.dumps([{'a': 'g', 'g': 1, 'p': handle, 'ssl': 2}])
    args = [updater.curl_path(), '-q', '-fsS', '--proto', '=https', '--max-time', '20',
            '--max-filesize', '65536', '-H', 'Content-Type: application/json', '--data-binary', payload]
    if proxy:
        args += ['--proxy', proxy]
    try:
        res = subprocess.run([*args, api], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, timeout=25, creationflags=updater.NOWIN, env=md.curl_env())
    except subprocess.TimeoutExpired:
        raise md.DownloadError('download_timeout', retry=True) from None
    except OSError:
        raise md.DownloadError('download_client') from None
    if res.returncode:
        raise md._curl_error(res.returncode)
    try:
        result = json.loads(res.stdout)
        if not isinstance(result, list) or len(result) != 1:
            raise ValueError()
        item = result[0]
        if isinstance(item, int):
            if item in (-17, -24):
                raise md.DownloadError('mega_quota')
            raise md.DownloadError('mega_unavailable', retry=item in (-3, -4, -18))
        if not isinstance(item, dict) or item.get('s') != size:
            raise ValueError()
        url = item.get('g')
        if not isinstance(url, str) or not re.fullmatch(
                r'https://[a-zA-Z0-9-]+\.userstorage\.mega\.(?:co\.nz|nz)(?::443)?/[a-zA-Z0-9_./~?&%+=-]{1,4096}', url):
            raise ValueError()
        return url
    except (ValueError, UnicodeError):
        raise md.DownloadError('mega_unavailable') from None


class MegaTransport:
    name = 'MEGA via system curl'

    def __init__(self, link, proxy=''):
        match = re.fullmatch(r'https://mega\.nz/file/([A-Za-z0-9_-]{8})#([A-Za-z0-9_-]{43})', link)
        if not match:
            raise md.DownloadError('mega_unavailable')
        self.handle = match[1]
        self.proxy = proxy
        share = base64.urlsafe_b64decode(match[2] + '=')
        # Standard MEGA public file link format, with the supplied file key.
        self.key = bytes(a ^ b for a, b in zip(share[:16], share[16:]))
        self.nonce = share[16:24]

    def request(self, url, start, end, size, validator, cache, stop, write, tick, *, ipv4=False):
        if stop.is_set():
            raise md.DownloadError('cancelled')
        ticket = _ticket(self.handle, size, self.proxy)
        if stop.is_set():
            raise md.DownloadError('cancelled')
        proxy, _ = md.system_proxy(ticket, self.proxy)
        block, skip = divmod(start, 16)
        cipher = Cipher(algorithms.AES(self.key), modes.CTR(self.nonce + block.to_bytes(8, 'big'))).decryptor()
        cipher.update(bytes(skip))

        def accept(chunk, _remote):
            # Tickets can change on each request. Only the pinned ZIP digest proves identity.
            write(cipher.update(chunk), '')

        try:
            md.CurlTransport(proxy).request(ticket, start, end, size, '', cache, stop, accept, tick,
                                            ipv4=ipv4, ticket=True)
        except md.DownloadError as exc:
            if exc.http in (509, 429):
                raise md.DownloadError('mega_quota', http=exc.http) from None
            raise
        cipher.finalize()
