"""Build the single private Studio ZIP from a reviewed garage-pack archive and inspection export.

Usage: python scripts/build_studio_library.py reviewed/mm-hq.zip Vehicle-inspection.json output/mm-hq.zip
Never import data from this script into the application or put the input files in Git.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine'))
import mmhq
import convert_studio_previews as previews

REVIEWED = '98cdda3e3dd6318fca5da6ad736b8d8486a0a7e7eae8b2be7f537dc4d29bd2f3'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate_links(z):
    """Match each registered preview to the actual model, slot, geometry and texture layout."""
    names = set(z.namelist())

    def read(name):
        return json.loads(z.read('mm-hq/' + name))

    cars = read('index.json')['cars']
    mapping = read('sgpreview_map.json')
    result = {}
    for asset, target in mapping['cars'].items():
        require(cars[target['model']] == asset and 'mm-hq/' + asset + '.glb' in names, asset)
        for slot, link in target['slots'].items():
            require(link['id'] == '%08x' % mmhq.joaat(slot), slot)
            for word in link['options']:
                part = mapping['parts'][word]
                require(part['slot'] == link['id'] and part['geometry']['pieces'], word)
                for piece in part['geometry']['pieces']:
                    require('mm-hq/' + piece['asset'] + '.glb' in names, word)
            result.setdefault(asset, {})[slot] = len(link['options'])
    for model, asset in cars.items():
        name = 'sgpreview_' + model + '.json'
        if 'mm-hq/' + name not in names:
            continue
        raw = z.read('mm-hq/' + name)
        meta, images = previews.split(raw)
        require(previews.build(meta, lambda word, limit: images[word]) == raw, 'Conversion mismatch ' + name)
        pack = json.loads(raw)
        opts, parts = read(asset + '.opts.json'), read(asset + '_parts.opts.json')
        require(pack['format'] == 'sg-preview-colour-v1' and pack['model'] == model
                and pack['asset'] == opts['model'] == parts['asset'] == asset, asset)
        key = str(int(pack['slot'], 16))
        words = next(c['options'] for c in opts['categories'] if str(c['id']) == key)
        for word, row in pack['rows'].items():
            num = int(word, 16)
            require(num in words, word)
            decal, = parts['partGeometry'][key][str(num)]['effects']['decals']
            require(decal['layout'] == pack['layout'] and decal['asset'] == row['expected']
                    and 'mm-hq/' + decal['asset'] not in names and decal['key'] == row['key']
                    and decal['order'] == 1 and decal.get('finish') == row.get('finish')
                    and decal.get('response') == row.get('response'), word)
        result.setdefault(asset, {})['art'] = len(pack['rows'])
    return result


def build(source, inspection, output):
    require(not output.exists() and not output.is_symlink(), 'Choose a new destination')
    require(inspection.stat().st_size <= 16 << 20, 'Catalog too large')
    data = inspection.read_bytes()
    require(hashlib.sha256(data).hexdigest() == mmhq.INSPECTION_SHA, 'Unknown inspection export')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / 'mm-hq.zip'
        shutil.copyfile(source, stage)
        with stage.open('rb') as f:
            require(hashlib.file_digest(f, 'sha256').hexdigest() == REVIEWED, 'Unknown base ZIP')
        with zipfile.ZipFile(stage, 'a') as z:
            links = validate_links(z)
            entry = zipfile.ZipInfo('mm-hq/sgpreview_inspect.json')
            z.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED)
        with zipfile.ZipFile(stage) as z:
            found = mmhq._find_zip(str(stage), z)
            require(len(found['files']) == len(z.infolist()) - len(mmhq.MADE)
                    and z.read(found['files']['sgpreview_inspect.json']) == data, 'Incomplete import')
            print(len(found['cars']), 'models,', len(found['files']), 'payloads,', len(links), 'preview hosts')
            for key in ('steering', 'plaques', 'art'):
                print(key, sum(key in d for d in links.values()), 'hosts,',
                      sum(d.get(key, 0) for d in links.values()), 'links')
        os.link(stage, output)  # Atomic, same filesystem, cannot overwrite an existing destination.


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('source', 'inspection', 'output'):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    build(args.source, args.inspection, args.output)
