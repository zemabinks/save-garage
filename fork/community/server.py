"""Development-only, loopback Community Creations service. Never opens a game save."""
import argparse
from collections import deque
from contextlib import closing
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import re
import secrets
import sqlite3
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'engine'))
import community_client as schema
import creations

RATE = 90


def database(path):
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS posts (
            id TEXT PRIMARY KEY, owner TEXT NOT NULL, kind TEXT, search TEXT,
            published INTEGER, modified INTEGER, detail TEXT, payload TEXT, hidden INTEGER DEFAULT 0);
        CREATE INDEX IF NOT EXISTS recent ON posts(hidden, published DESC, id);
        CREATE TABLE IF NOT EXISTS reports (
            post TEXT, reporter TEXT, reason TEXT, PRIMARY KEY(post,reporter));
        """)
    return path


def reports(path):
    with closing(sqlite3.connect(path)) as db:
        return db.execute('SELECT post,reason,count(*) FROM reports GROUP BY post,reason').fetchall()


def hide(path, key):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute('UPDATE posts SET hidden=1 WHERE id=?', (key,))


def handle(path, body, owner):
    cmd = schema.validate(body)
    op, key = cmd['op'], cmd.get('id')
    now = time.time_ns() // 1000000
    check = creations.require
    with closing(sqlite3.connect(path)) as db, db:
        if op == 'browse':
            check(not cmd['mine'] or owner)
            where, args = ['hidden=0'], []
            for column, value in [('kind', cmd['kind']), ('owner', owner if cmd['mine'] else '')]:
                if value:
                    where.append(column+'=?')
                    args.append(value)
            if cmd['query']:
                where.append('instr(search,?)>0')
                args.append(cmd['query'].casefold())
            rows = db.execute('SELECT detail,owner FROM posts WHERE '+' AND '.join(where)+
                              ' ORDER BY published DESC,id LIMIT 13 OFFSET ?', (*args, cmd['page']*12)).fetchall()
            return dict(items=[dict(json.loads(x), mine=o == owner) for x,o in rows[:12]], more=len(rows)>12)
        if key:
            row = db.execute('SELECT detail,payload,owner,hidden FROM posts WHERE id=?', (key,)).fetchone()
            check(row and (not row[3] or op == 'delete'))
            detail = json.loads(row[0])
            if op == 'get':
                return dict(item=dict(detail, value=json.loads(row[1]), mine=owner == row[2]))
            if op == 'report':
                db.execute('INSERT OR IGNORE INTO reports VALUES(?,?,?)', (key, owner, cmd['reason']))
                return dict(reported=True)
            check(owner and secrets.compare_digest(owner, row[2]))
            if op == 'delete':
                db.execute('DELETE FROM posts WHERE id=?', (key,))
                db.execute('DELETE FROM reports WHERE post=?', (key,))
                return dict(deleted=True)
        check(owner)
        public, target, count = schema.entry(cmd['entry'])
        value = public.pop('value')
        published = detail['published'] if key else now
        unique = key or secrets.token_hex(16)
        info = dict(public, id=unique, published=published, modified=now, count=count, target=target,
                    hq=public['kind']=='preset' and not value.get('format'))
        search = ' '.join(public.values()).casefold()
        db.execute("""INSERT INTO posts (id,owner,kind,search,published,modified,detail,payload) VALUES(?,?,?,?,?,?,?,?)
                      ON CONFLICT(id) DO UPDATE SET kind=excluded.kind,search=excluded.search,modified=excluded.modified,
                      detail=excluded.detail,payload=excluded.payload WHERE owner=excluded.owner AND hidden=0""",
                   (unique, owner, public['kind'], search, published, now, json.dumps(info), json.dumps(value)))
        return dict(item=dict(info, value=value, mine=True))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        check = creations.require
        try:
            check(self.path == '/v1/creations' and self.headers.get('Host') == '127.0.0.1:'+str(self.server.server_port))
            check('Origin' not in self.headers and 'Transfer-Encoding' not in self.headers and
                  self.headers.get('Content-Type') == 'application/json')
            n = int(self.headers.get('Content-Length', 0))
            check(0 < n <= 160 * 1024)
            log = self.server.recent
            now = time.monotonic()
            while log and now-log[0] > 60:
                log.popleft()
            if len(log) >= RATE:
                return self.reply(429, {'error':'busy'})
            log.append(now)
            auth = self.headers.get('Authorization', '')
            check(not auth or re.fullmatch('Bearer [a-zA-Z0-9_-]{43,96}', auth))
            owner = hashlib.sha256(auth.encode()).hexdigest() if auth else ''
            body = json.loads(self.rfile.read(n))
            result = handle(self.server.database, body, owner)
        except (OSError, ValueError, TypeError, RecursionError, KeyError, sqlite3.Error):
            return self.reply(400, {'error':'rejected'})
        self.reply(200, result)

    def reply(self, status, result):
        data = json.dumps(dict(result, version=1)).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class LocalServer(HTTPServer):
    def get_request(self):
        client, address = super().get_request()
        client.settimeout(4)
        return client, address


def make_server(path, port):
    db = database(path)
    httpd = LocalServer(('127.0.0.1', port), Handler)
    httpd.database = db
    httpd.recent = deque()
    return httpd


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('database', type=Path)
    parser.add_argument('--port', type=int, default=18674)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument('--reports', action='store_true')
    actions.add_argument('--hide')
    args = parser.parse_args()
    if args.reports:
        print(reports(args.database))
    elif args.hide:
        hide(args.database, args.hide)
    else:
        with make_server(args.database, args.port) as httpd:
            httpd.serve_forever()
