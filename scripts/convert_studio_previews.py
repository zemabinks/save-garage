"""Convert reviewed local Studio colour sidecars to and from lossless PNGs and a layout manifest.

Use split on an sgpreview_<model>.json and a new private directory. Use build on
that directory and a new output file. A new hash still requires separate review
before the editor will load it. Neither operation changes an editor installation.
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re

MAX = 16 << 20
PNG = b'\x89PNG\r\n\x1a\n'


def read(path, limit=MAX):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > limit:
        raise ValueError(f'Invalid input {path.name}')
    return path.read_bytes()


def validate(pack):
    if pack.get('format') != 'sg-preview-colour-v1' or not isinstance(pack.get('layout'), list):
        raise ValueError('Missing preview format or layout')
    rows = pack['rows']
    if not isinstance(rows, dict) or not rows or len(rows) > 1024:
        raise ValueError('Invalid colour row count')
    for key in (pack['model'], pack['spec'], pack['slot'], *rows):
        if not re.fullmatch('[a-f0-9]{8}', key):
            raise ValueError('Expected eight-digit hexadecimal identifiers')


def encode(pack):
    data = (json.dumps(pack, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()
    if len(data) > MAX:
        raise ValueError('Preview pack too large')
    return data


def split(data):
    pack = json.loads(data)
    validate(pack)
    images = {}
    for word, row in pack['rows'].items():
        image = base64.b64decode(row.pop('data'), validate=True)
        if not image.startswith(PNG):
            raise ValueError(f'Expected a PNG for {word}')
        images[word] = image
    return pack, images


def build(pack, load):
    validate(pack)
    rows = {}
    remaining = MAX
    for word, row in pack['rows'].items():
        image = load(word, remaining)
        if not image.startswith(PNG) or 'data' in row:
            raise ValueError(f'Invalid input for {word}')
        remaining -= len(image)
        rows[word] = dict(row, data=base64.b64encode(image).decode('ascii'))
    return encode(dict(pack, rows=rows))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['split', 'build'])
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.action == 'split':
        metadata, images = split(read(args.source))
        args.output.mkdir(mode=0o700)
        (args.output / 'layout.json').write_bytes(encode(metadata))
        for word, image in images.items():
            (args.output / (word + '.png')).write_bytes(image)
    else:
        metadata = json.loads(read(args.source / 'layout.json'))
        data = build(metadata, lambda w, n: read(args.source / (w + '.png'), n))
        with args.output.open('xb') as out:
            out.write(data)
        print(len(data), hashlib.sha256(data).hexdigest())
