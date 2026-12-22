"""Offline creations. No save files, credentials, imported images or file paths in the schema."""
from contextlib import closing
import json
from pathlib import Path
import re
import secrets
import sqlite3
import time

import featurelib
import outfitshare
import studio_presets
import vehicleshare

LIMIT = 128 * 1024
FIELDS = dict(name=64, description=600, author=64, collection=48, tags=120)


def require(ok):
    if not ok:
        raise ValueError('invalid_creation')


def text(value, limit):
    require(isinstance(value, str) and len(value) <= limit and
            not re.search(r'[\x00-\x1f\x7f-\x9f\ud800-\udfff\u202a-\u202e\u2066-\u2069]', value))
    return value.strip()


def metadata(meta):
    require(isinstance(meta, dict) and set(meta) == set(FIELDS) | {'favorite'} and type(meta['favorite']) is bool)
    fields = {k: text(meta[k], v) for k, v in FIELDS.items()}
    require(fields['name'])
    return dict(fields, favorite=meta['favorite'])


def outfit(code):
    require(isinstance(code, str) and len(code) <= 8192 and re.fullmatch(r'SG[12]-[LJ]-[a-zA-Z0-9_-]+', code))
    data = outfitshare.decode(code)
    require(data['kits'])
    canonical = outfitshare.encode(data['character'], data['kits'], data['label'], data['flag'])
    return canonical, data['character'], len(data['kits'])


def character(value):
    require(isinstance(value, dict) and set(value) == {'format', 'who', 'name', 'parts'} and
            value['format'] == 'save-garage-character/1' and value['who'] in ('lucia', 'jason'))
    require(text(value['name'], 64))
    parts, who = value['parts'], value['who']
    require(isinstance(parts, dict) and parts and
            set(parts) <= {'outfit', 'hair', 'nails', 'tattoos', 'body', 'eyes'})

    def word(v):
        return isinstance(v, str) and re.fullmatch('[a-f0-9]{8}', v)

    for k, v in parts.items():
        if k == 'outfit':
            code, target, _ = outfit(v)
            require(target == who and code == v)
        elif k == 'eyes':
            require(word(v))
        elif k == 'tattoos':
            require(isinstance(v, list) and 0 < len(v) <= 256 and all(map(word, v)) and len(set(v)) == len(v))
        else:
            require(isinstance(v, dict) and 0 < len(v) <= 64 and all(map(word, v.values())))
            if k == 'body':
                require(all(map(word, v)))
            elif k == 'hair':
                require(set(v) <= {'style', 'colour'} | ({'brows', 'lashes'} if who == 'lucia' else {'beard', 'beardColour'}))
            else:
                require(set(v) <= {'manicure', 'pedicure'})
    return value, who, len(parts)


def parse(kind, value):
    """Normalise legacy codes. Fitment and destination are checked later by the editor."""
    try:
        if kind == 'outfit':
            return outfit(value)
        if kind == 'character':
            return character(value)
        if kind == 'vehicle':
            require(isinstance(value, str) and len(value) <= vehicleshare.MAX_CODE and
                    re.fullmatch(r'SGV[12]-[a-zA-Z0-9_-]+', value))
            car = vehicleshare.decode(value)
            return vehicleshare.encode(car), car['model'], len(car['words'])
        if kind == 'preset':
            require(isinstance(value, dict) and set(value) <= {'name', 'format', 'model', 'items'})
            studio_presets.validate(dict(value, id='creation'))
            require(text(value['name'], 40))
            if value.get('format') == 'standard':
                require(len(value['items']) <= 255)
            else:
                require(len({x[2] for x in value['items']}) <= 255 and all(a or b for a, b, _ in value['items']))
            return value, value['model'], len(value['items'])
    except (featurelib.FeatureError, ValueError, TypeError, KeyError, IndexError, OverflowError) as err:
        raise ValueError('invalid_creation') from err
    raise ValueError('invalid_creation')


def vehicle_review(value):
    # Derive display facts locally. Never accept these from an import or send
    # them with a code. Edition, fit and destination checks still run on import.
    car = vehicleshare.decode(value)
    try:
        info = vehicleshare.catalogue_check(car)
    except featurelib.FeatureError as exc:
        return {'refused': str(exc)}
    summary = vehicleshare.summary(car)
    return dict(label=info['label'], parts=summary['parts'], installed=summary['installed'],
                upgrades=summary['upgrades'], notes=vehicleshare.notes(car), words=summary['words'],
                partIds=car['words'])


def detail(item, value):
    if item['kind'] == 'vehicle':
        item = dict(item, vehicle=vehicle_review(value))
    return {'item': dict(item, value=value)}


def request(data, body):
    require(isinstance(body, dict))
    op = body.get('op')
    fields = {'inspect': {'kind', 'value'}, 'list': set(), 'get': {'id'}, 'add': {'kind', 'value', 'meta'},
              'delete': {'id', 'revision'}, 'edit': {'id', 'revision', 'meta'}}
    require(isinstance(op, str) and op in fields and set(body) == fields[op] | {'op'})
    if 'meta' in body:
        meta = metadata(body['meta'])
    if 'id' in body:
        require(isinstance(body['id'], str) and re.fullmatch('[0-9a-f]{32}', body['id']))
    if 'revision' in body:
        require(type(body['revision']) is int)
    if op in ('add', 'inspect'):
        value, target, count = parse(body['kind'], body['value'])
        raw = json.dumps(value, separators=(',', ':'))
        require(len(raw) <= LIMIT)
        if op == 'inspect':
            return detail(dict(kind=body['kind'], target=target, count=count, version=1,
                               hq=body['kind'] == 'preset' and not value.get('format')), value)
    with closing(sqlite3.connect(Path(data) / 'creations.sqlite3', timeout=2)) as db, db:
        db.execute('CREATE TABLE IF NOT EXISTS creations (id TEXT PRIMARY KEY, detail TEXT, payload TEXT, modified INTEGER)')
        if op == 'list':
            return {'items': [json.loads(row[0]) for row in db.execute(
                'SELECT detail FROM creations ORDER BY modified DESC, rowid DESC')]}
        if op != 'get':
            db.execute('BEGIN IMMEDIATE')
        now = time.time_ns() // 1000000
        if op == 'add':
            require(db.execute('SELECT count(*) FROM creations').fetchone()[0] < 500)
            item = dict(meta, id=secrets.token_hex(16), version=1, revision=1, kind=body['kind'],
                        target=target, count=count, hq=body['kind'] == 'preset' and not value.get('format'),
                        created=now, modified=now)
            db.execute('INSERT INTO creations VALUES (?,?,?,?)', (item['id'], json.dumps(item), raw, now))
        else:
            row = db.execute('SELECT detail, payload FROM creations WHERE id=?', (body['id'],)).fetchone()
            if row is None:
                raise ValueError('creation_conflict')
            item = json.loads(row[0])
            require(item['version'] == 1)
            if op == 'get':
                return detail(item, parse(item['kind'], json.loads(row[1]))[0])
            if body['revision'] != item['revision']:
                raise ValueError('creation_conflict')
            if op == 'delete':
                db.execute('DELETE FROM creations WHERE id=?', (item['id'],))
                return {'deleted': True}
            item.update(meta, modified=now, revision=item['revision'] + 1)
            db.execute('UPDATE creations SET detail=?,modified=? WHERE id=?', (json.dumps(item), now, item['id']))
        return {'item': item}
