"""Optional Community Creations API v1. Development transport is restricted to IPv4 loopback."""
import http.client
import json
import os
import re

import creations
import vehicleshare

MAX_REPLY = 256 * 1024
KINDS = ('outfit', 'vehicle', 'character', 'preset')
PUBLIC = ('name', 'tags', 'description', 'author')
UNSAFE = re.compile(r'[<>@/\\]|://|\b(?:\d{1,3}\.){3}\d{1,3}\b|\b[0-9a-f]{16,}\b|[\w-]+:\s*\\', re.I)


def enabled():
    port = os.environ.get('SAVEGARAGE_COMMUNITY_PORT', '')
    return bool(re.fullmatch('[0-9]{4,5}', port) and 1024 <= int(port) <= 65535)


def publisher():
    return enabled() and bool(re.fullmatch('[a-zA-Z0-9_-]{43,96}', os.environ.get('SAVEGARAGE_COMMUNITY_OWNER', '')))


def entry(source):
    """Only these public fields can cross the service boundary, in either direction."""
    check = creations.require
    check(isinstance(source, dict) and set(source) == set(PUBLIC) | {'kind', 'value'})
    out = {k: creations.text(source[k], creations.FIELDS[k]) for k in PUBLIC}
    check(out['name'] and not any(UNSAFE.search(v) for v in out.values()))
    kind = source['kind']
    value, target, count = creations.parse(kind, source['value'])
    if kind == 'vehicle':
        car = vehicleshare.decode(value)
        car['plate'] = vehicleshare.PLACEHOLDERS[0]
        value = vehicleshare.encode(car)
    if kind in ('character', 'preset'):
        # File-internal names can differ from the title approved for publication.
        value = dict(value, name=out['name'][:40])
    out.update(kind=kind, value=value)
    check(len(json.dumps(out)) <= creations.LIMIT)
    return out, target, count


def validate(body):
    check = creations.require
    check(isinstance(body, dict))
    op = body.get('op')
    if op == 'browse':
        check(set(body) <= {'op', 'kind', 'query', 'page', 'mine'} and body.get('kind', '') in ('', *KINDS))
        page = body.get('page', 0)
        check(type(page) is int and 0 <= page <= 10000 and type(body.get('mine', False)) is bool)
        return dict(op=op, kind=body.get('kind', ''), query=creations.text(body.get('query', ''), 80),
                    page=page, mine=body.get('mine', False))
    required = {'publish': {'entry'}, 'edit': {'id', 'entry'}, 'get': {'id'},
                'report': {'id', 'reason'}, 'delete': {'id'}}
    check(isinstance(op, str) and op in required and set(body) == required[op] | {'op'})
    if 'id' in body:
        check(isinstance(body['id'], str) and re.fullmatch('[a-f0-9]{32}', body['id']))
    if 'reason' in body:
        check(body['reason'] in ('spam', 'unsafe', 'other'))
    return dict(body, entry=entry(body['entry'])[0]) if 'entry' in body else body


def request(body):
    if not enabled():
        raise ValueError('community_disabled')
    if isinstance(body, dict) and body.get('op') == 'prepare':
        return validate(dict(body, op='publish'))
    command = validate(body)
    owner = os.environ.get('SAVEGARAGE_COMMUNITY_OWNER', '')
    headers = {'Content-Type': 'application/json'}
    if publisher():
        headers['Authorization'] = 'Bearer ' + owner
    connection = http.client.HTTPConnection('127.0.0.1', int(os.environ['SAVEGARAGE_COMMUNITY_PORT']), timeout=3)
    try:
        connection.request('POST', '/v1/creations', json.dumps(command).encode(), headers)
        response = connection.getresponse()
        raw = response.read(MAX_REPLY + 1)
        if response.status != 200 or len(raw) > MAX_REPLY:
            raise ValueError('community_rejected')
        result = json.loads(raw)
        if not isinstance(result, dict) or result.get('version') != 1:
            raise ValueError('community_version')
        if command['op'] in ('publish', 'edit', 'get'):
            item = result['item']
            safe, target, count = entry({k: item[k] for k in (*PUBLIC, 'kind', 'value')})
            result['item'] = {**summary(item), **safe, 'target':target, 'count':count}
        if command['op'] == 'browse':
            creations.require(isinstance(result['items'], list) and len(result['items']) <= 12)
            result['items'] = [summary(x) for x in result['items']]
        return result
    except (OSError, http.client.HTTPException, KeyError, TypeError, RecursionError) as err:
        raise ValueError('community_unavailable') from err
    finally:
        connection.close()


def summary(x):
    creations.require(isinstance(x, dict) and x['kind'] in KINDS and isinstance(x['target'], str) and
                      re.fullmatch('lucia|jason|[a-f0-9]{8}', x['target']) and type(x['count']) is int)
    validate({'op': 'get', 'id': x['id']})
    for k in PUBLIC:
        creations.text(x[k], creations.FIELDS[k])
    creations.require(type(x['mine']) is bool and type(x['hq']) is bool and
                      all(type(x[k]) is int and 0 <= x[k] < 2**53 for k in ('published', 'modified')))
    return {k:x[k] for k in (*PUBLIC, 'kind', 'id', 'mine', 'published', 'modified', 'hq', 'target', 'count')}
