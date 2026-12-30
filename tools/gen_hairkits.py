# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Write engine/hairkits.py: the hairstyles and beards the game's own characters wear that engine/hairdata.py and the
barber's lists don't have (0x213E5121, long wavy pigtails, shared on Discord on 25 Dec 2026: "Unknown hash").

    python3 tools/gen_hairkits.py <records.pkl> <folder of the NPC outfit batches b*.json>

A kit counts as hair or a beard by the category its own wardrobe record names (charlookshash.where_of). Its model, and so
its body and its name, is the model an outfit of the game draws for it, or for another kit made from the same first
template when every one of those is the same model. Beards share one template, so one no outfit wears stays without a
style in its name. Hair whose model isn't known is left out.
"""
import collections
import glob
import json
import pickle
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'engine')]
import hairkits                             # noqa: E402
hairkits._NAME.clear()
hairkits.STYLES = hairkits.BEARDS = frozenset()       # what the app knew without this list
import charlookscachex as X                 # noqa: E402
import charlookshash as H                   # noqa: E402
import gen_charlookscache as G              # noqa: E402
import gen_hairnames as N                   # noqa: E402

TYPES = {**N.TYPES, 'receding': 'Receding hair', 'crew': 'Crew cut', 'combover': 'Comb over', 'hightop': 'High top'}
BEARDS = {'box': 'Box beard', 'full': 'Full beard', 'goatee': 'Goatee', 'stubble': 'Stubble', 'stache': 'Moustache',
          'strip': 'Chin strip', 'bandholz': 'Long full beard', 'imperial': 'Imperial moustache', 'chops': 'Mutton chops',
          'soulpatch': 'Soul patch'}
MODEL = re.compile(r'(hair|beard)([a-z]+)_(fr1|mr1)_(\d{3})(?:_([a-z]+))?(?:_l(\d\d))?(?:_f(\d\d))?')
HEAD = '''# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Hairstyles and beards the game's own characters wear that no barber sells and hairdata.py doesn't list: whose body
they are for and a name. Written by tools/gen_hairkits.py: see there."""

HAIR = {%s}
BEARD = {%s}
_NAME = {k: (who, n) for who, d in HAIR.items() for n, ks in d.items() for k in ks.split()}
_NAME.update((k, ('jason', n)) for n, ks in BEARD.items() for k in ks.split())
STYLES = frozenset(int(k, 16) for d in HAIR.values() for ks in d.values() for k in ks.split())
BEARDS = frozenset(int(k, 16) for ks in BEARD.values() for k in ks.split())


def body(kit):
    """'lucia' or 'jason' for a kit (8 hex digits) of this list, else None."""
    return _NAME.get(kit, (None, None))[0]


def name(kit):
    return _NAME.get(kit, (None, None))[1]
'''


def label(m):
    kind, typ, _, n, tex, ln, fr = m.groups()
    if kind == 'beard':
        return '%s, style %d (NPC)' % (BEARDS[typ], int(n))
    return '%s, %s (%s), style %d%s (NPC)' % (TYPES[typ], tex, N.LENGTHS[int(ln)], int(n),
                                              ', fringe %d' % int(fr) if fr else '')


def main():
    recs = pickle.load(open(sys.argv[1], 'rb'))
    root = {k: G.chain(recs, k)[-1]['KitName'] for k in recs}
    drawn, fam = {}, collections.defaultdict(set)
    for f in sorted(glob.glob(sys.argv[2] + '/b*.json')):
        for outfits in json.load(open(f)).values():
            for it in (i for o in outfits for i in o.get('items', [])):
                k, m = int(it['item'], 16), MODEL.match(it.get('drawable') or '')
                if k in root:
                    if m:
                        drawn[k] = m
                    fam[root[k]].add(m.group(0) if m else None)
    out, left = {'lucia': {}, 'jason': {}, 'beard': {}}, collections.Counter()
    for kit in sorted(X.entries()):
        k, part = int(kit, 16), (H.where_of(kit) or {}).get('part')
        if part not in ('hair', 'beard') or H.known('jason', kit) is not None:
            continue
        m, same = drawn.get(k), fam.get(root.get(k), set())
        if not m and len(same) == 1 and None not in same:
            m = MODEL.match(next(iter(same)))
        if part == 'beard':
            if m and m.group(1) != 'beard':
                left['odd'] += 1
                continue
            out['beard'].setdefault(label(m) if m else 'Facial hair (NPC)', []).append(kit)
        elif m and m.group(1) == 'hair':
            out['lucia' if m.group(3) == 'fr1' else 'jason'].setdefault(label(m), []).append(kit)
        else:
            left['no model'] += 1

    def rows(d, pad):
        return ''.join("\n%s%r: '%s'," % (pad, n, ("'\n%s    '" % pad).join(
            ' '.join(ks[i:i + 11]) + (' ' if i + 11 < len(ks) else '') for i in range(0, len(ks), 11))) for n, ks in sorted(d.items()))
    hair = ''.join("\n    '%s': {%s\n    }," % (w, rows(out[w], '        ')) for w in ('lucia', 'jason'))
    (ROOT / 'engine/hairkits.py').write_text(HEAD % (hair + '\n', rows(out['beard'], '    ') + '\n'))
    print({w: (len(d), sum(map(len, d.values()))) for w, d in out.items()}, dict(left))


if __name__ == '__main__':
    main()
