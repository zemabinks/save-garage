"""Store personal Studio presets independently of the browser and game saves."""
import json
from pathlib import Path
import re

import updater


class PresetError(ValueError):
    pass


def read(data):
    path = Path(data) / 'studio-presets.json'
    try:
        records = json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        return []
    if not isinstance(records, list) or not all(isinstance(p, dict) and 'id' in p for p in records):
        raise PresetError('preset_storage')
    return records


def validate(p):
    def hex_id(value):
        return isinstance(value, str) and re.fullmatch('[a-f0-9]{8}', value)
    def word(value):
        return type(value) is int and 0 <= value <= 0xffffffff
    if not isinstance(p, dict) or not isinstance(p.get('id'), str) or not re.fullmatch('[a-zA-Z0-9_-]{1,80}', p['id']):
        raise PresetError('invalid_preset')
    if not (hex_id(p.get('model')) and isinstance(p.get('name'), str) and 0 < len(p['name']) <= 80
            and isinstance(p.get('items'), list) and 0 < len(p['items']) <= 2000):
        raise PresetError('invalid_preset')
    standard = p.get('format') == 'standard'
    if p.get('format') not in (None, 'standard'):
        raise PresetError('invalid_preset')
    for item in p['items']:
        if standard:
            valid = (isinstance(item, list) and len(item) == 2
                     and ((hex_id(item[0]) and (item[1] == '' or hex_id(item[1])))
                          or (item[0] == '' and hex_id(item[1]))))
        else:
            valid = (isinstance(item, list) and len(item) == 3 and (item[0] is None or word(item[0]))
                     and word(item[1]) and hex_id(item[2]))
        if not valid:
            raise PresetError('invalid_preset')
    return {k: p[k] for k in ('id', 'model', 'name', 'items', 'at', 'shared', 'format') if k in p}



def update(data, body):
    lock = updater.FileLock(Path(data) / '.studio-presets.lock')
    if not lock.acquire(wait=2):
        raise PresetError('busy')
    try:
        records = read(data)
        if isinstance(body.get('replaceStandard'), list):
            additions = [validate(p) for p in body['replaceStandard']]
            if any(p.get('format') != 'standard' for p in additions):
                raise PresetError('invalid_preset')
            if len({p['id'] for p in additions}) != len(additions):
                raise PresetError('invalid_preset')
            records = additions + [p for p in records if p.get('format') != 'standard']
        elif 'add' in body and isinstance(body['add'], list):
            existing = {p['id'] for p in records}
            additions = []
            for item in body['add']:
                preset = validate(item)
                if preset['id'] not in existing:
                    additions.append(preset)
                    existing.add(preset['id'])
            records = additions + records
        elif isinstance(body.get('remove'), str):
            records = [p for p in records if p['id'] != body['remove']]
        else:
            raise PresetError('invalid_preset')
        if len(json.dumps(records)) > 16 * 1024 * 1024:
            raise PresetError('preset_storage')
        updater.write_json(Path(data) / 'studio-presets.json', records)
        return records
    finally:
        lock.release()
