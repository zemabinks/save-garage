# Managed library import adapted from expcodes/save-garage, GPL-3.0 with the additional terms in NOTICE.
"""Import high-quality Car Editor models into the selected runtime library and build its indexes.

THE FOLDER OR ZIP
  The player picks a folder or a .zip on this computer that holds the car files. Three layouts are read:
    named   the files under their own names: <car>.glb, <car>.opts.json, <car>_parts.opts.json, part_*.glb,
            rim_*.glb, tyre_*.glb, plate_*.glb, *.webp ... (the folder itself, or its cars/, data/cars/ or mm-hq/)
    cache   a download cache of <id>.meta + <id>.body pairs, where the meta is JSON whose "key" ends in the file's
            name (in the folder itself or one folder down)
    zip     a zip of the named files, at its top or in any one folder inside it (the one with the most cars)
  Only names of the form [a-z0-9_]+.glb|.webp|.png|.json|.opts.json are taken; nothing else is read or unpacked, and a
  name never carries a folder, so a zip can't write outside mm-hq.

WHAT IT DOES
  From a folder each file is hard-linked into the selected library’s staging directory (no second copy when both are on one drive), else copied;
  from a zip it is unpacked there. Files already there stay, so a second import adds to the first. Then
  mm-hq/index.json and the shared search catalogue are written: the cars that have a body and both of their lists, every file name, the rims' paint
  zones, which paint zone a respray category colours, and for each fitment and handling kind the car with the longest
  list of it (so another car can borrow it). The factory paint and the named colours come from the vehicle table
  (gta6-table.json) when the folder, its parent or the zip has one; else from an index.json that came with the files
  (a copied or zipped mm-hq folder); else the ones of an earlier import are kept.

Local only: no network, and the picked folder or zip is only read.
"""
import json
import os
import re
import shutil
import stat
import string
import struct
import threading
import time
import zipfile
import tempfile
import hashlib
from contextlib import nullcontext
from pathlib import Path

import model_download

NAME = re.compile(r'[a-z0-9_]+(\.opts)?\.(glb|json|webp|png)')   # png: the game's print pictures (tyre decals, aircraft liveries)
MADE = ('index.json', 'search.json')      # written here from the car files: never taken as car files themselves
RIM_CAT = 1606258253                # the rims' category: an option's model is rim_<word>.glb
TABLE = 'gta6-table.json'
MAX_MEMBER = 1 << 30                # one file of a zip: far above the largest car body, a stop for a zip made to fill the disk
HEX6 = re.compile(r'[0-9a-fA-F]{6}')    # a colour as the studio takes one: 'rrggbb' and nothing else
SUBDIRS = ('', 'cars', os.path.join('data', 'cars'), 'mm-hq')
HANDLING = {'Swap the handling ID': 'h_profile', 'Increases or Decreases max steering angle': 'h_steer', 'Engine': 'h_engine',
            'Torque + Weight Reduction': 'h_torque', 'Intakes': 'h_intake',
            'Slot for adding forced induction (turbo, supercharger)': 'h_induction',
            'Change the stats of the tyre handling': 'h_traction', 'Suspension': 'h_susp', 'Suspension Front': 'h_susp_f',
            'Suspension Rear': 'h_susp_r', 'Suspension Kits': 'h_suspkit', 'Brakes': 'h_brakes'}

MAX_FILES = 30000
MAX_TOTAL = 12 * 1024 * 1024 * 1024
MAX_JSON = 64 * 1024 * 1024
CANCEL = threading.Event()
LOCK = threading.Lock()
JOB = {'state': 'idle', 'stage': '', 'done': 0, 'total': 0, 'error': '', 'source': '', 'result': None}


class ImportError_(Exception):
    pass


def joaat(text):
    h = 0
    for ch in text.lower().encode():
        h = (h + ch) & 0xffffffff
        h = (h + (h << 10)) & 0xffffffff
        h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff
    h ^= h >> 11
    return (h + (h << 15)) & 0xffffffff


def _is_car_list(name):
    """<car>.opts.json, and not one of a car's other lists (<car>_parts / _tuning / _prints)."""
    m = re.fullmatch(r'([a-z0-9_]+)\.opts\.json', name)
    return m.group(1) if m and not re.search(r'_(parts|tuning|prints)$', m.group(1)) else None


def _cars_of(names):
    """The cars a set of file names can draw: a body and both of its lists."""
    out = []
    for f in names:
        a = _is_car_list(f)
        if a and a + '.glb' in names and a + '_parts.opts.json' in names:
            out.append(a)
    return sorted(out)


def _kinds(names):
    """How many of each kind a set of file names holds: part, rim, tyre and plate models, and textures."""
    k = {'parts': 0, 'rims': 0, 'tyres': 0, 'plates': 0, 'textures': 0}
    for f in names:
        if f.endswith(('.webp', '.png')):
            k['textures'] += 1
        elif f.endswith('.glb'):
            for pre, key in (('part_', 'parts'), ('rim_', 'rims'), ('tyre_', 'tyres'), ('plate_', 'plates')):
                if f.startswith(pre):
                    k[key] += 1
                    break
    return k


def _named(folder, data=None):
    """{file name: path} of the car files lying in folder under their own names."""
    out = {}
    try:
        with os.scandir(folder) as it:
            for e in it:
                if data and e.is_symlink() and NAME.fullmatch(e.name) and _inside(e.path, data):
                    raise ImportError_('cant_read')
                if e.name not in MADE and NAME.fullmatch(e.name) and e.is_file(follow_symlinks=False):
                    out[e.name] = e.path
    except OSError:
        pass
    return out


def _cached(folder, deep=True):
    """{file name: path of its .body} for a download cache: <id>.meta (JSON, "key" ends in the name) + <id>.body."""
    out = {}
    try:
        entries = list(os.scandir(folder))
    except OSError:
        return out
    for e in entries:
        if e.name.endswith('.meta') and e.is_file():
            body = e.path[:-5] + '.body'
            if not os.path.isfile(body):
                continue
            try:
                with open(e.path, encoding='utf-8') as fh:
                    key = json.load(fh).get('key') or ''
            except (OSError, ValueError, AttributeError):
                continue
            name = str(key).replace('\\', '/').rsplit('/', 1)[-1]
            if name not in MADE and NAME.fullmatch(name):
                out[name] = body
        elif deep and e.is_dir():
            for k, v in _cached(e.path, deep=False).items():
                out.setdefault(k, v)
    return out


def is_zip(path):
    return path.lower().endswith('.zip') and os.path.isfile(path)


def _find_zip(path, opened=None):
    """A zip of car files: the folder inside it (or its top) with the most of them. 'files' maps a name to its member."""
    best = {'layout': 'zip', 'files': {}, 'cars': [], 'table': '', 'index': '', 'folder': path, 'zip': path}
    try:
        with (nullcontext(opened) if opened is not None else zipfile.ZipFile(path)) as z:
            by_dir, table, index = {}, '', {}
            members = z.infolist()
            if len(members) > MAX_FILES or sum(i.file_size for i in members) > MAX_TOTAL:
                raise ImportError_('too_large')
            for info in members:
                if info.is_dir() or info.file_size > MAX_MEMBER:
                    continue
                d, _, name = info.filename.replace('\\', '/').rpartition('/')
                if name == TABLE:
                    table = table or info.filename
                elif name == 'index.json':
                    index[d] = info.filename
                elif name not in MADE and NAME.fullmatch(name):
                    by_dir.setdefault(d, {})[name] = info.filename
    except (OSError, zipfile.BadZipFile, RuntimeError, ValueError):
        raise ImportError_('bad_zip')
    for d, files in by_dir.items():
        cars = _cars_of(set(files))
        if (len(cars), len(files)) > (len(best['cars']), len(best['files'])):
            best.update(files=files, cars=cars, index=index.get(d, ''))
    best['table'] = table
    return best


def find(path, data=None):
    """What a picked folder or zip holds: {'layout', 'files': {name: where}, 'cars': [asset], 'table', 'index', 'zip'}.
    table: the vehicle table, when there is one. index: an index.json lying with the files (an mm-hq folder that was
    copied or zipped), whose paint and colours are used when there is no table."""
    path = os.path.abspath(path)
    if is_zip(path):
        return _find_zip(path)
    folder = path
    best = {'layout': '', 'files': {}, 'cars': [], 'table': '', 'index': '', 'folder': folder, 'zip': ''}
    for sub in SUBDIRS:
        d = os.path.join(folder, sub) if sub else folder
        files = _named(d, data) if os.path.isdir(d) else {}
        if len(files) > len(best['files']):
            best.update(layout='named', files=files, cars=_cars_of(set(files)), folder=d)
    if not best['cars']:
        files = _cached(folder)
        if len(files) > len(best['files']):
            best.update(layout='cache', files=files, cars=_cars_of(set(files)), folder=folder)
    for d in (best['folder'], os.path.dirname(best['folder']), folder, os.path.dirname(folder)):
        t = os.path.join(d, TABLE)
        if os.path.isfile(t):
            best['table'] = t
            break
    i = os.path.join(best['folder'], 'index.json')
    best['index'] = i if os.path.isfile(i) else ''
    return best


def ls(path):
    """One step of the picker: the folders and zip files in path (the Downloads, Desktop and home folders and the
    drives when path is empty), and what find() sees in it. A zip's own path gives what the zip holds."""
    if not path:
        home = os.path.expanduser('~')
        roots = [{'name': n, 'path': os.path.join(home, n)} for n in ('Downloads', 'Desktop') if os.path.isdir(os.path.join(home, n))]
        roots.append({'name': home, 'path': home})
        if os.name == 'nt':
            roots += [{'name': d + ':\\', 'path': d + ':\\'} for d in string.ascii_uppercase if os.path.isdir(d + ':\\')]
        else:
            roots.append({'name': '/', 'path': '/'})
        return {'path': '', 'parent': None, 'folders': roots, 'zips': [], 'found': None, 'zip': False}
    path = os.path.abspath(os.path.expanduser(path.strip().strip('"')))
    folders, zips = [], []
    if is_zip(path):
        parent = os.path.dirname(path)
    elif not os.path.isdir(path):
        raise ImportError_('no_folder')
    else:
        try:
            with os.scandir(path) as it:
                for e in it:
                    try:
                        if e.is_dir():
                            folders.append({'name': e.name, 'path': e.path})
                        elif e.name.lower().endswith('.zip'):
                            zips.append({'name': e.name, 'path': e.path, 'size': e.stat().st_size})
                    except OSError:
                        continue
        except OSError:
            raise ImportError_('cant_read')
        folders.sort(key=lambda x: x['name'].lower())
        zips.sort(key=lambda x: x['name'].lower())
        parent = os.path.dirname(path)
    got = find(path)
    return {'path': path, 'parent': parent if parent != path else '', 'folders': folders[:2000], 'zips': zips[:500], 'zip': bool(got['zip']),
            'found': dict(_kinds(got['files']), layout=got['layout'], files=len(got['files']), cars=len(got['cars']), table=bool(got['table'] or got['index']))}


def _inside(path, data):
    """Whether path is the folder data or lies in it, with links followed on both sides."""
    try:
        path, data = (os.path.normcase(os.path.realpath(p)) for p in (path, data))
        return os.path.commonpath([path, data]) == data
    except (OSError, ValueError):               # on another drive, or a name that can't be a path
        return False


def _put(src, out):
    """src at out: nothing when it is that file already, a hard link when the drive allows, else a copy."""
    if os.path.exists(out):
        try:
            if os.path.samefile(src, out):
                return 'same'
        except OSError:
            pass
        os.remove(out)
    try:
        os.link(src, out)
        return 'link'
    except OSError:
        with open(src, 'rb') as source:
            _copy_stream(source, out)
        return 'copy'


def _older(ui):
    """The mm-hq folders an earlier version may have left: in the app's folder, and in the version the update kept
    (engine/bootstrap.py: <install>/.update/previous or backup; Linux: .<name>.previous or backup next to the folder)."""
    ui = Path(os.path.abspath(str(ui)))
    out = [ui / 'mm-hq']
    for up in list(ui.parents)[:5]:
        rel = ui.relative_to(up)
        for kept in ('previous', 'backup'):
            out += [up / '.update' / kept / rel / 'mm-hq', up.parent / ('.%s.%s' % (up.name, kept)) / rel / 'mm-hq']
    return [p for p in out if not p.is_symlink() and (p / 'index.json').is_file() and not (p / 'index.json').is_symlink()]


def _unmanaged(data):
    # A missing preference on first launch is different from a temporarily
    # unreadable one. Never populate the system drive in the latter case.
    try:
        (Path(data) / 'model-location.json').lstat()
    except FileNotFoundError:
        return True
    except OSError:
        pass
    return False


def where(ui, data=None):
    """Only fall back to the old app location before a managed library is selected."""
    if not data:
        return Path(ui) / 'mm-hq'
    import car_models
    root = car_models.store(data, active=True)
    own, old = root / 'mm-hq', Path(ui) / 'mm-hq'
    if (root == Path(data) / 'car-editor' and _unmanaged(data) and not own.exists() and not old.is_symlink()
            and not (old / 'index.json').is_symlink() and (old / 'index.json').is_file()
            and not _inside(old, data)):
        return old
    return own


def adopt(ui, data):
    """Migrate old app-folder models once, without changing a selected or offline drive.

    The same lock as the download and import jobs protects the target. Build
    beside it, so interrupted copies are never visible to the viewer.
    """
    if not data:
        return False
    import car_models
    root = Path(data) / 'car-editor'
    own = root / 'mm-hq'
    if not _unmanaged(data) or root.is_symlink() or own.exists() or own.is_symlink():
        return False
    previous = _older(ui)
    if not previous:
        return False
    try:
        lock = car_models._acquire(data)
    except ImportError_:
        return False
    with lock:
        if (lock.target != root or not _unmanaged(data) or own.exists() or own.is_symlink()
                or (root / '.model-install.json').exists()):
            return False
        for old in previous:
            # Legacy indices do not all have the modern manifest. Check the
            # named payload before copying and again on the staged library.
            if _inside(old, data) or not library_counts(old.parent)['cars']:
                continue
            try:
                with tempfile.TemporaryDirectory(dir=root, prefix='.models-adopt-') as tmp:
                    staged = Path(tmp) / 'mm-hq'
                    staged.mkdir()
                    for entry in os.scandir(old):
                        if (entry.name != 'index.json' and NAME.fullmatch(entry.name)
                                and entry.is_file(follow_symlinks=False)):
                            _put(entry.path, str(staged / entry.name))
                    _put(str(old / 'index.json'), str(staged / 'index.json'))
                    if not library_counts(staged.parent)['cars']:
                        continue
                    staged.rename(own)
                return True
            except OSError:
                continue
    return False


def _load(path):
    if os.path.getsize(path) > MAX_JSON:
        raise ValueError('JSON model metadata is too large')
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


def _hex(x):
    """x when it is a colour, six hex digits, else ''."""
    return x if isinstance(x, str) and HEX6.fullmatch(x) else ''


def _clean(paint, colours):
    """A pack's paint and named colours with only real colours left. The files are someone else's, and the studio writes
    these values into the page, so one that isn't six hex digits never reaches index.json: a named colour with such a
    value is dropped and a paint layer with one is left empty. The rest of the pack is kept."""
    paint = {a: {k: _hex(v) for k, v in d.items()} for a, d in paint.items() if isinstance(d, dict)} if isinstance(paint, dict) else {}
    colours = [c for c in colours if isinstance(c, dict) and _hex(c.get('srgb'))] if isinstance(colours, list) else []
    return {a: d for a, d in paint.items() if any(d.values())}, colours


# Optional data stays outside the vehicle index. Only advertise reviewed local catalogs.
INSPECTION = 'sgpreview_inspect.json'
INSPECTION_SHA = '8114d13c81ed68c9d40f65708698edcbeed8a032b8578f48dec70fd1af3cbf50'


def _inspection(folder):
    path = Path(folder) / INSPECTION
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 16 << 20:
            return False
        digest = hashlib.sha256()
        with path.open('rb') as source:
            for chunk in iter(lambda: source.read(1 << 20), b''):
                digest.update(chunk)
        return digest.hexdigest() == INSPECTION_SHA
    except OSError:
        return False


# A preview-only rim supplied for specific bodies must not silently enable a shared
# option on unrelated vehicles. These restrictions affect the preview only. They never
# authorize a pack or change option IDs, factory choices or saved records.
RIM_PREVIEW_HOSTS = {
    '3934431976': ((897828, '84f22d88ba7410f2b8dbcc16e5e7a5399522361fe57b9f25ca847560ed562b20'), {
        'trailerboats4': {
            'trailerboats4.glb': (6954328, '58e184f3eaf739f2bd00caf31e9f5fa1bc2a1564b386425cdbd24e79beff42ef'),
            'trailerboats4.opts.json': (7115, 'fa4e04ed00e6cf44db878fe0512d4c5a66d989cf708bc9047f4f18650023324a'),
            'trailerboats4_parts.opts.json': (37361, '99f7489dba258fbdb611c54ea46bb3aa54333563245d13c8d2a4dda471d595b7'),
        },
        'trailerboats5': {
            'trailerboats5.glb': (7297808, 'be7f2a4b2d93b05ec19ad44fc4b873959f70fe622dc3e5ce646d883ebff48006'),
            'trailerboats5.opts.json': (7115, '794cf3b1df192b85bca33ea0a5632e32231099a167640583fd5efff30d10f9f6'),
            'trailerboats5_parts.opts.json': (37361, '30f5ce7ff58f41d42b840758e7fbfa901fc0aed558394e09b261b074d4fa0d52'),
        },
    }),
}


def _preview_file(folder, name, proof):
    size, expected = proof
    path = Path(folder) / name
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size != size:
            return False
        with path.open('rb') as src:
            return hashlib.sha256(src.read(size + 1)).hexdigest() == expected
    except OSError:
        return False


def _rim_hosts(folder, names):
    # A missing entry means ordinary shared availability. An empty list means no
    # matching body. Derive this locally on every import, never trust a seed index.
    scoped = {}
    if 'sgpreview_map.json' in names:
        for word, (rim, hosts) in RIM_PREVIEW_HOSTS.items():
            f = 'rim_' + word + '.glb'
            if f not in names:
                continue
            scoped[word] = []
            if _preview_file(folder, f, rim):
                scoped[word] = [a for a, files in hosts.items()
                                if all(n in names and _preview_file(folder, n, proof) for n, proof in files.items())]
    return scoped


def build_index(dst, table=None, seed=None, tick=None, output=None):
    """Write <dst>/index.json from the files in dst. table: the vehicle table (parsed), when the source had one. seed:
    an index.json that came with the files (parsed), for its paint and colours when there is no table. Returns a summary."""
    output = output or dst
    files = sorted(_named(dst))
    names = set(files)
    cars = {'%08x' % joaat(a): a for a in _cars_of(names)}
    old = {}
    try:
        old = _load(os.path.join(dst, 'index.json'))
    except (OSError, ValueError):
        pass
    # the factory paint of every vehicle (P/S/T as sRGB hex) and the named colours, from the vehicle table
    paint, colours = {}, []
    if table:
        try:
            T = table['screens'][0]
            pal = {x['i']: x['srgb'] for x in T.get('palette', [])}
            for m in T.get('models', []):
                fp = (m.get('factory') or {}).get('paint') or {}
                d = {k: pal.get(v.get('palette'), '') for k, v in fp.items() if isinstance(v, dict)}
                if any(d.values()):
                    paint[m['asset']] = d
            colours = [{'id': c['id'], 'name': c['name'], 'srgb': c['srgb']} for c in T.get('colours', [])]
        except (KeyError, IndexError, TypeError, AttributeError):
            paint, colours = {}, []
    paint, colours = _clean(paint, colours)
    if not paint and not colours and isinstance(seed, dict):         # no table: the index that came with the files
        paint, colours = _clean(seed.get('paint'), seed.get('colours'))
    if not paint and not colours and isinstance(old, dict):          # neither this time: an earlier import's stay
        paint, colours = _clean(old.get('paint'), old.get('colours'))
    # the rims' paint zones: each wheel_<id>_parts file names its rim meshes (zone per vertex), by mesh name
    rimZones = {}
    rim_files = [f for f in files if f.startswith('wheel_') and f.endswith('_parts.opts.json')]
    steps = len(rim_files) + len(cars)
    for i, f in enumerate(rim_files):
        if tick:
            tick(i, steps)
        try:
            m = _load(os.path.join(dst, f)).get('meshes') or {}
        except Exception:
            continue
        for k in m:
            rimZones[k] = f
    # labelRegions: which paint zone a respray category colours, by its name (on some cars a category's options don't
    # say, on others the same category does). fitment / handling: for each kind, the car with the most options of it,
    # so a car without that list can borrow it through Merge. fitWords: every such option word -> [a car that has it
    # (the kind's donor when it does), its category, its kind, its name]
    labelRegions, fitment, handling, fitOwners, kitRide = {}, {}, {}, {}, {}
    sx = _search_new()
    sx['rimHosts'] = _rim_hosts(dst, names)
    hashOf = {a: h for h, a in cars.items()}
    order = sorted(cars.values())
    for i, a in enumerate(order):
        if tick:
            tick(len(rim_files) + i, steps)
        try:
            P = _load(os.path.join(dst, a + '_parts.opts.json'))
        except Exception:
            continue
        G = P.get('partGeometry') or {}
        cat_names = P.get('categoryNames') or {}
        for cid, opts in G.items():
            lab = cat_names.get(cid)
            if not lab:
                continue
            for e in opts.values():
                fx = (e or {}).get('effects') or {}
                for k in ('cabinPaint', 'wheelPaint'):
                    for r in ((fx.get(k) or {}).get('regions') or {}):
                        labelRegions.setdefault(lab, {}).setdefault(r, set()).add(a)
        try:
            O = _load(os.path.join(dst, a + '.opts.json'))
        except Exception:
            continue
        labels = P.get('labels') or {}
        _search_car(sx, hashOf[a], O, P, names)
        # kitRide: the ride height a suspension setup stands for. A kit's entry names the ride height option it sets on
        # the cars that list ride heights; a car without those lists ('85 Sentinel) has the same kit with none named.
        # Gathered over every car, so a kit merged from any car brings its ride height (and air suspension) along
        kind_of = {str(c['id']): HANDLING.get(str(c.get('label') or '')) for c in O.get('categories') or []}
        for cid, hk in kind_of.items():
            if hk != 'h_suspkit':
                continue
            for w, e in (G.get(cid) or {}).items():
                for lc, lw in ((e or {}).get('parts') or {}).items():
                    if kind_of.get(str(lc)) in ('h_susp', 'h_susp_f', 'h_susp_r'):
                        kitRide.setdefault(str(w), {})[kind_of[str(lc)]] = int(lw)
        for c in O.get('categories') or []:
            g = str(c.get('group') or '')
            hk = HANDLING.get(str(c.get('label') or ''))
            if hk:   # a handling list (steering lock, torque, grip profile, ride height...): the car with the longest one
                n = len(c.get('options') or [])
                if n > handling.get(hk, {}).get('n', 0):
                    handling[hk] = {'m': hashOf[a], 'cat': c['id'], 'n': n}
                for w in c.get('options') or []:
                    fitOwners.setdefault(str(w), []).append((hashOf[a], c['id'], hk, labels.get(str(w), '')))
                continue
            if not g.startswith('wheels.fitment.'):
                continue
            n = sum(1 for w in c.get('options') or [] if ((G.get(str(c['id'])) or {}).get(str(w)) or {}).get('effects', {}).get('wheels'))
            k = g.split('.', 2)[2]
            if n and n > fitment.get(k, {}).get('n', 0):
                fitment[k] = {'m': hashOf[a], 'cat': c['id'], 'n': n}
            for w in c.get('options') or []:
                fitOwners.setdefault(str(w), []).append((hashOf[a], c['id'], k, labels.get(str(w), '')))
    labelRegions = {lab: [r for r, cs in sorted(rs.items(), key=lambda x: -len(x[1])) if len(cs) >= 3] for lab, rs in labelRegions.items()}
    labelRegions = {k: v for k, v in labelRegions.items() if v}
    fitWords = {w: list(next((o for o in os_ if o[0] == (fitment.get(o[2]) or handling.get(o[2]) or {}).get('m')), os_[0]))
                for w, os_ in fitOwners.items()}
    index = {'studioIndex': 2, 'cars': cars, 'files': files, 'paint': paint, 'colours': colours, 'rimZones': rimZones, 'labelRegions': labelRegions,
             'fitment': fitment, 'handling': handling, 'fitWords': fitWords,
             'kitRide': {w: [by[k] for k in ('h_susp', 'h_susp_f', 'h_susp_r') if k in by] for w, by in kitRide.items()}}
    if sx['rimHosts']:
        index['rimHosts'] = sx['rimHosts']
    if INSPECTION in names and _inspection(dst):
        index['inspection'] = INSPECTION_SHA
    tmp = os.path.join(output, 'index.json.part')
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(index, fh, separators=(',', ':'))
    model_download.replace_file(tmp, os.path.join(output, 'index.json'), 'publish_index')
    _search_write(output, sx)
    return {'cars': len(cars), 'files': len(files), 'colours': len(colours)}


# EXPCODES' FORK: SEARCH EVERY VEHICLE. mm-hq/search.json: every option of every list of every car, for the studio's search
# box that looks through all vehicles at once ("skull" -> the one car that has it). Kept small by sharing: a word (an
# option) is stored once however many cars list it, and a list (a category's options on one car) once however many
# cars have the very same one.
#   {"v": 1, "cars": [model hash], "cats": [[category id, its name, its group]],
#    "words": [[option word, index into cats, its name, look]], "lists": [[index into words]],
#    "has": [for each car, its lists as indexes into lists]}
# look: 1 when the option has a 3D model, hides a part or changes the wheels on any car that lists it, else 0.
# Hidden and internal lists are left out, as in the studio.
# LIVERY PICTURES ("liv", "livz"): a livery is a picture laid over the paint zones it lists, and many cars share one
# picture. Each picture that is on this PC is listed once, so the studio can measure how much of it shows on the car
# on screen (the lists themselves are 200 MB of car files, too much for a page to read):
#   "liv": [[picture file, [sx, sy, ox, oy], index into livz, [index into cars, category id, option word, its name] of
#           the first car that has it, [index into cars] of every car that has it]], "livz": [[zone]]
def _fix(text):
    """A name as the studio shows it: the lists' stray 'Â' (a '·' read in the wrong encoding) put right."""
    return str(text or '').replace('Â·', '·').replace('Â', '')


def _search_new():
    return {'cars': [], 'cats': {}, 'words': {}, 'lists': {}, 'has': [], 'liv': {}, 'livz': {}}


def _num(x, d):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return d
    return x if x == x and abs(x) < 1e6 else d


def _search_livery(sx, group, cid, w, t, e, names):
    """A livery option's picture into the search data: the first of its pictures that is on this PC, as the 3D view
    draws it. Repeating patterns are not liveries of their own."""
    if group == 'livery.liveries.patterns':
        return
    for d in (e.get('effects') or {}).get('decals') or []:
        L = d.get('layout') if isinstance(d, dict) else None
        if not isinstance(L, list) or len(L) < 7 or not isinstance(d.get('asset'), str) or d['asset'] not in names:
            continue
        zs = tuple(sorted({int(z) for z in L[6] or [] if isinstance(z, int) and 0 <= z < 256}))
        key = (d['asset'], _num(L[1], 1) or 1, _num(L[2], 1) or 1, _num(L[3], 0), _num(L[4], 0), sx['livz'].setdefault(zs, len(sx['livz'])))
        ci = len(sx['cars'])
        at = sx['liv'].setdefault(key, {'first': [ci, cid, int(w), t], 'cars': []})
        if not at['cars'] or at['cars'][-1] != ci:
            at['cars'].append(ci)
        return


def _search_car(sx, model, O, P, names):
    """One car's lists into the search data. O: its <car>.opts.json, P: its <car>_parts.opts.json, names: every file."""
    labels = P.get('labels') or {}
    G = P.get('partGeometry') or {}
    mine = []
    for c in O.get('categories') or []:
        opts = c.get('options') or []
        group = str(c.get('group') or '')
        if group == 'hidden' or c.get('facet') == 'internal' or not opts:
            continue
        try:
            cid = int(c['id'])
        except (KeyError, TypeError, ValueError):
            continue
        clab = _fix(c.get('label'))
        ci = sx['cats'].setdefault((cid, clab, group), len(sx['cats']))
        geo = G.get(str(cid)) or {}
        fit = group.startswith('wheels.fitment.')
        ws = []
        for w in opts:
            t = _fix(labels.get(str(w)))
            if t.startswith(clab + ' · '):
                t = t[len(clab) + 3:]
            e = geo.get(str(w)) or {}
            hosts = sx.get('rimHosts', {}).get(str(w)) if cid == RIM_CAT else None
            rim = cid == RIM_CAT and 'rim_%s.glb' % w in names
            if hosts is not None:
                asset = O.get('model')
                rim = rim and asset in hosts and P.get('asset') == asset and model == '%08x' % joaat(asset)
            # a kit (Suspension Kits: Dropped Stance) draws nothing itself but sets other lists: tyres, rim size, camber
            look = bool(e.get('pieces') or e.get('hide') or e.get('parts') or any((e.get('effects') or {}).values())
                        or rim
                        or (fit and any(float(n) for n in re.findall(r'[-+]?\d+(?:\.\d+)?', t)[:1])))
            # Keep identical labels searchable together without OR-ing a scoped
            # 3D hint into a different vehicle. The on-disk word format is unchanged.
            key = (int(w), ci, t, look if hosts is not None else None)
            at = sx['words'].get(key)
            if at is None:
                at = sx['words'][key] = [len(sx['words']), 0]
            if look:
                at[1] = 1
            ws.append(at[0])
            _search_livery(sx, group, cid, w, t, e, names)
        mine.append(sx['lists'].setdefault(tuple(ws), len(sx['lists'])))
    sx['cars'].append(model)
    sx['has'].append(mine)


def _search_write(dst, sx):
    cats, words, lists = [None] * len(sx['cats']), [None] * len(sx['words']), [None] * len(sx['lists'])
    for (cid, lab, group), i in sx['cats'].items():
        cats[i] = [cid, lab, group]
    for (w, ci, t, _), (i, look) in sx['words'].items():
        words[i] = [w, ci, t, look]
    for ws, i in sx['lists'].items():
        lists[i] = list(ws)
    tmp = os.path.join(dst, 'search.json.part')
    with open(tmp, 'w', encoding='utf-8') as fh:
        livz = [None] * len(sx.get('livz') or {})
        for zs, i in (sx.get('livz') or {}).items():
            livz[i] = list(zs)
        liv = [[k[0], [k[1], k[2], k[3], k[4]], k[5], v['first'], v['cars']] for k, v in (sx.get('liv') or {}).items()]
        json.dump({'v': 1, 'cars': sx['cars'], 'cats': cats, 'words': words, 'lists': lists, 'has': sx['has'],
                   'liv': liv, 'livz': livz}, fh, separators=(',', ':'), ensure_ascii=False)
    model_download.replace_file(tmp, os.path.join(dst, 'search.json'), 'publish_model_search')
    return {'cars': len(sx['cars']), 'words': len(words), 'lists': len(lists)}


def build_search(dst):
    """Write <dst>/search.json alone, from the files in dst (build_index writes it too). Returns a summary."""
    names = set(_named(dst))
    sx = _search_new()
    sx['rimHosts'] = _rim_hosts(dst, names)
    for a in _cars_of(names):
        try:
            O, P = _load(os.path.join(dst, a + '.opts.json')), _load(os.path.join(dst, a + '_parts.opts.json'))
        except Exception:
            continue
        _search_car(sx, '%08x' % joaat(a), O, P, names)
    return _search_write(dst, sx)


# A v1 installation keeps its original index and signed-off inventory intact. The two
# derived indexes are generated together in app data, once per replaced library index.
_INDEX_LOCK = threading.Lock()


def studio_index(data, folder, name):
    """Serve current metadata, or derive it locally from the selected legacy library."""
    if name not in MADE:
        raise ValueError('unknown studio index')
    source = folder / 'index.json'
    if source.is_symlink() or not source.is_file():
        return None
    try:
        original = _load(str(source))
    except (OSError, ValueError):
        return None
    if not isinstance(original, dict):
        return None
    if original.get('studioIndex') == 2 and (folder / 'search.json').is_file():
        path = folder / name
        return path if not path.is_symlink() else None
    if not original.get('cars'):
        return source if name == 'index.json' else None
    stat = source.stat()
    key = hashlib.sha256(str((str(folder), stat.st_dev, stat.st_ino, stat.st_mtime_ns, stat.st_size)).encode()).hexdigest()
    parent = Path(data) / 'studio-index-v2'
    cached = parent / key
    try:
        with _INDEX_LOCK:
            if not cached.is_dir():
                parent.mkdir(parents=True, exist_ok=True)
                with tempfile.TemporaryDirectory(dir=parent) as temp:
                    target = Path(temp) / 'index'
                    target.mkdir()
                    build_index(str(folder), seed=original, output=str(target))
                    if _load(str(target / 'index.json'))['cars'] != original['cars']:
                        raise ImportError_('incomplete')
                    try:
                        target.rename(cached)
                    except OSError:
                        if not cached.is_dir():
                            raise
    except (ImportError_, OSError, ValueError, TypeError, KeyError):
        # The existing viewer can still use the original index if its library
        # is incomplete or there is no space to write derived metadata.
        return source if name == 'index.json' else None
    return cached / name


def _copy_stream(source, out):
    """Publish a complete file atomically; cancelled/corrupt imports leave the old file intact."""
    fd, tmp = tempfile.mkstemp(prefix='.model-', suffix='.part', dir=os.path.dirname(out))
    try:
        with os.fdopen(fd, 'wb') as target:
            while chunk := source.read(1024 * 1024):
                if CANCEL.is_set():
                    raise ImportError_('cancelled')
                target.write(chunk)
        model_download.replace_file(tmp, out, 'publish_member')
    finally:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass


def _unzip(z, member, out):
    """A flat, validated model member; never use its archive path as an output path."""
    with z.open(member) as source:
        _copy_stream(source, out)
    return 'copy'


def _json_of(z, where):
    """The JSON at where (a path, or a member of the zip z), or None."""
    if not where:
        return None
    try:
        if z:
            with z.open(where) as fh:
                raw = fh.read(MAX_JSON + 1)
                if len(raw) > MAX_JSON:
                    return None
                return json.loads(raw.decode('utf-8'))
        return _load(where)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, RuntimeError):
        return None


def _inventory(folder, deep=False, progress=None, *, recorded=None, incoming=()):
    folder = Path(folder)
    index = _load(str(folder / 'index.json'))
    if not isinstance(index, dict):
        raise ImportError_('incomplete')
    files = index.get('files')
    cars = index.get('cars')
    if not isinstance(files, list) or not isinstance(cars, dict) or not cars or len(files) > MAX_FILES:
        raise ImportError_('incomplete')
    names = set(files)
    if len(names) != len(files) or any(not isinstance(n, str) or not NAME.fullmatch(n) or n in MADE for n in files):
        raise ImportError_('incomplete')
    if recorded is not None and recorded.keys() != names:
        raise ImportError_('incomplete')
    for asset in cars.values():
        if not isinstance(asset, str) or not {asset + '.glb', asset + '.opts.json', asset + '_parts.opts.json'} <= names:
            raise ImportError_('incomplete')
    manifest = {}
    for i, name in enumerate(files):
        path = folder / name
        # One non-following lookup checks the file type and the committed size together.
        try:
            info = os.stat(path, follow_symlinks=False)
        except FileNotFoundError as exc:
            raise ImportError_('incomplete') from exc
        if not stat.S_ISREG(info.st_mode):
            raise ImportError_('incomplete')
        if recorded is not None:
            value = recorded[name]
            if not isinstance(value, list) or len(value) != 2 or info.st_size != value[0]:
                raise ImportError_('incomplete')
        if deep:
            if CANCEL.is_set():
                raise ImportError_('cancelled')
            digest = hashlib.sha256()
            with path.open('rb') as f:
                # A valid ZIP checksum can still cover a truncated model. Check the
                # GLB envelope while hashing new files, before replacing the library.
                # Retained models from older imports are not part of this update.
                if name.endswith('.glb') and name in incoming:
                    header = f.read(20)
                    if len(header) != 20:
                        raise ImportError_('incomplete')
                    magic, version, size, length, kind = struct.unpack('<4sIII4s', header)
                    if (magic != b'glTF' or version != 2 or size != info.st_size or
                            kind != b'JSON' or length % 4 or not 0 < length <= size - 20):
                        raise ImportError_('incomplete')
                    digest.update(header)
                while chunk := f.read(1 << 20):
                    if CANCEL.is_set():
                        raise ImportError_('cancelled')
                    digest.update(chunk)
            manifest[name] = [path.stat().st_size, digest.hexdigest()]
            if progress:
                progress(i + 1, len(files))
    return index, manifest


def installed(ui, deep=False, progress=None):
    """An index alone is not proof of installation: its files and committed inventory must agree."""
    dst = Path(ui) / 'mm-hq'
    try:
        manifest = _load(str(dst / '.installation.json'))
        recorded = manifest['files']
        if not isinstance(recorded, dict):
            return None
        index, checked = _inventory(dst, deep, progress, recorded=recorded)
        if deep and checked != recorded:
            return None
        digest = hashlib.sha256((dst / 'index.json').read_bytes()).hexdigest()
        if digest != manifest['indexSha256']:
            return None
        if manifest.get('version') == 2:
            search = dst / 'search.json'
            if not search.is_file() or search.is_symlink() or (deep and hashlib.sha256(search.read_bytes()).hexdigest() != manifest['searchSha256']):
                return None
        return {'cars': len(index['cars']), 'files': len(index['files']), 'packSha256': manifest.get('packSha256')}
    except (OSError, ValueError, KeyError, TypeError, ImportError_):
        return None


def recover(ui):
    """Settle only our fixed-name model transaction. No save/settings path appears in the journal."""
    ui = Path(ui)
    journal, active, previous, staging = ui / '.model-install.json', ui / 'mm-hq', ui / '.models-previous', ui / '.models-next'
    if not journal.exists():
        return False
    if previous.exists():
        if not installed(ui):
            if active.exists():
                shutil.rmtree(active)
            model_download.replace_file(previous, active, 'restore_models')
        else:
            shutil.rmtree(previous)
    if staging.exists():
        shutil.rmtree(staging)
    journal.unlink(missing_ok=True)
    return True


def _run(folder, ui, expected=None, known_pack=None, *, data=None, require_pin=False):
    z = None
    verified_source = None
    ui = Path(ui)
    dst = ui / '.models-next'
    journal = ui / '.model-install.json'
    try:
        ui.mkdir(parents=True, exist_ok=True)
        recover(ui)
        with LOCK:
            JOB.update(state='running', stage='scan', done=0, total=0, error='', result=None, source='')
        folder = os.path.abspath(folder)
        if data and _inside(folder, data) and not require_pin:
            raise ImportError_('cant_read')
        z = zipfile.ZipFile(folder) if is_zip(folder) else None
        if require_pin and not (z and known_pack):
            raise ImportError_('cant_read')
        got = _find_zip(folder, z) if z else find(folder, data)
        # Reject a parent folder or a symlink that would expose private application files.
        if data and not z:
            sources = got['files'].values()
            paths = {os.path.dirname(p) for p in sources} | {p for p in sources if os.path.islink(p)}
            paths.update(p for p in (got['table'], got['index']) if p)
            if any(_inside(p, data) for p in paths):
                raise ImportError_('cant_read')
        if z and known_pack:
            def verify_progress(stage, done, total):
                with LOCK:
                    JOB.update(stage=stage, done=done, total=total)
            before = os.fstat(z.fp.fileno())
            if model_download.matches_archive(z.fp, known_pack, CANCEL, verify_progress):
                expected = known_pack
                verified_source = (before.st_size, before.st_mtime_ns, before.st_ctime_ns)
            elif require_pin:
                raise ImportError_('cant_read')
        if not got['files'] or (not got['cars'] and not installed(ui)):
            raise ImportError_('no_cars')
        if expected and (len(got['cars']) != expected['cars'] or len(got['files']) != expected['files']):
            raise ImportError_('incomplete')
        todo = sorted(got['files'].items())
        sizes = [z.getinfo(src).file_size if z else os.path.getsize(src) for _, src in todo]
        if len(todo) > MAX_FILES or sum(sizes) > MAX_TOTAL:
            raise ImportError_('too_large')
        active = ui / 'mm-hq'
        # A pinned download replaces the complete pack. A local import may contain only extra parts.
        retained = {} if expected else {name: path for name, path in _named(str(active)).items() if name not in got['files']}
        if shutil.disk_usage(ui).free < sum(sizes) + sum(os.path.getsize(p) for p in retained.values()) + (256 << 20):
            raise ImportError_('disk_space')
        model_download.atomic_json(journal, {'version': 1, 'phase': 'staging'})
        dst.mkdir()
        if not expected and active.is_dir():
            for name, path in retained.items():
                _put(path, str(dst / name))
            if (active / 'index.json').is_file():
                shutil.copyfile(active / 'index.json', dst / 'index.json')
        with LOCK:
            JOB.update(stage='extract' if z else 'files', done=0, total=len(todo))
        how = {'same': 0, 'link': 0, 'copy': 0}
        for i, (name, src) in enumerate(todo):
            if CANCEL.is_set():
                raise ImportError_('cancelled')
            out = str(dst / name)
            how[_unzip(z, src, out) if z else _put(src, out)] += 1
            if i % 16 == 0:
                with LOCK:
                    JOB['done'] = i
        table, seed = _json_of(z, got['table']), _json_of(z, got['index'])
        with LOCK:
            JOB.update(stage='index', done=0, total=len(got['cars']))

        def tick(i, n):
            if CANCEL.is_set():
                raise ImportError_('cancelled')
            with LOCK:
                JOB.update(done=i, total=n)
        out = build_index(str(dst), table, seed, tick)
        with LOCK:
            JOB.update(stage='check', done=0, total=out['files'])
        index, inventory = _inventory(dst, deep=True, progress=tick, incoming=got['files'])
        for asset in index['cars'].values():
            if not isinstance(_load(str(dst / (asset + '.opts.json'))), dict) or not isinstance(_load(str(dst / (asset + '_parts.opts.json'))), dict):
                raise ImportError_('incomplete')
        if expected:
            if verified_source:
                now = os.fstat(z.fp.fileno())
                if (now.st_size, now.st_mtime_ns, now.st_ctime_ns) != verified_source:
                    raise ImportError_('download_changed')
            if any(len(index.get(key, ())) < count for key, count in expected.get('indexCounts', {}).items()):
                raise ImportError_('incomplete')
            for key, count in expected.get('fitment', {}).items():
                if index.get('fitment', {}).get(key, {}).get('n', 0) < count:
                    raise ImportError_('incomplete')
        model_download.atomic_json(dst / '.installation.json', {'version': 2,
            'searchSha256': hashlib.sha256((dst / 'search.json').read_bytes()).hexdigest(), 'packSha256': (expected or {}).get('sha256'),
            'indexSha256': hashlib.sha256((dst / 'index.json').read_bytes()).hexdigest(), 'files': inventory})
        if CANCEL.is_set():
            raise ImportError_('cancelled')
        with LOCK:
            JOB.update(stage='publish', done=0, total=1)
        model_download.atomic_json(journal, {'version': 1, 'phase': 'prepared'})
        if active.exists():
            model_download.replace_file(active, ui / '.models-previous', 'retain_models')
        model_download.replace_file(dst, active, 'publish_models')
        recover(ui)
        # imported: what this folder or zip brought (cars, files, and each kind of part); cars and files: all of mm-hq now
        out.update(layout=got['layout'], linked=how['link'], copied=how['copy'], kept=how['same'], table=bool(out['colours']),
                   packSha256=(expected or {}).get('sha256'),
                   imported=dict(_kinds(got['files']), cars=len(got['cars']), files=len(got['files'])))
        with LOCK:
            JOB.update(state='done', stage='', result=out, error='')
    except (zipfile.BadZipFile, RuntimeError):      # a damaged or password-protected zip
        with LOCK:
            JOB.update(state='error', error='bad_zip' if JOB.get('stage') in ('scan', 'extract') else 'index_failed')
    except (ImportError_, model_download.DownloadError) as e:
        with LOCK:
            JOB.update(state='error', error=str(e))
    except OSError as e:
        import errno
        code = 'disk_space' if e.errno == errno.ENOSPC or getattr(e, 'winerror', None) == 112 else 'storage_permission' if isinstance(e, PermissionError) else 'storage_failed'
        with LOCK:
            JOB.update(state='error', error=code)
    except Exception:                      # Never expose a private source path or raw exception in diagnostics.
        with LOCK:
            JOB.update(state='error', error='failed')
    finally:
        if z:
            z.close()
        if journal.exists():
            try:
                recover(ui)
            except OSError:
                pass  # The journal remains for the next process/retry; the previous installation is retained.


def start(folder, ui, data=None):
    """Start importing a folder or a zip into the chosen model library on a thread; status() follows it. data: Save Garage's data
    folder (config.json with the sign-in, the saves, the pairings). Nothing in it is ever imported: every file here ends
    up in the web folder, where the page can read it, so a folder or zip that is the data folder or lies in it is
    refused as one that can't be read, and so is one whose files turn out to lie in it (_run)."""
    folder = os.path.abspath(os.path.expanduser(str(folder or '').strip().strip('"')))
    if not os.path.isdir(folder) and not is_zip(folder):
        raise ImportError_('no_folder')
    if data and _inside(folder, data):
        raise ImportError_('cant_read')
    with LOCK:
        if JOB['state'] == 'running':
            raise ImportError_('busy')
        CANCEL.clear()
        JOB.update(state='running', stage='scan', done=0, total=0, error='', source=folder, result=None, started=time.time())
        JOB.pop('detail', None)
    def run():
        if data:
            import car_models
            adopt(ui, data)
            target = car_models.store(data)
        else:
            target = ui
        _run(folder, target, data=data)

    threading.Thread(target=run, name='mmhq-import', daemon=True).start()
    return status(ui, data)


def job_status():
    """Snapshot import progress without touching the model drive."""
    with LOCK:
        return {k: JOB.get(k) for k in ('state', 'stage', 'done', 'total', 'error', 'detail', 'source', 'result')}


def library_counts(ui):
    """Count a legacy library from one directory listing. This never certifies an installation."""
    folder = Path(ui) / 'mm-hq'
    try:
        idx = _load(str(folder / 'index.json'))
        files = idx.get('files')
        if isinstance(files, list) and 0 < len(files) <= MAX_FILES and all(isinstance(n, str) and NAME.fullmatch(n) for n in files):
            missing = set(files)
            with os.scandir(folder) as entries:
                for entry in entries:
                    if entry.name in missing and entry.is_file(follow_symlinks=False):
                        missing.remove(entry.name)
                        if not missing:
                            return {'cars': len(idx.get('cars') or {}), 'files': len(files)}
    except (OSError, ValueError, AttributeError, TypeError):
        pass
    return {'cars': 0, 'files': 0}


def status(ui, data=None):
    """The import now (state idle / running / done / error) and what the active library holds."""
    out = job_status()
    out['have'] = library_counts(where(ui, data).parent) if out['state'] != 'running' else {'cars': 0, 'files': 0}
    return out


def cancel():
    """Stop the next import step; never remove existing models or any save data."""
    CANCEL.set()
