# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Write engine/kitbodies.py: whose body a wardrobe kit is made for, for the kits Custom hash has drawing data for
(engine/charlookscachex.py) and that no list of the app names, so Custom hash can say "the game knows this piece, it is
Jason's" instead of "unknown hash" (players asked about ED014EA6, a zip hoodie of Jason's, for days).

    python3 tools/gen_kitbodies.py <records.pkl>

The game's own wardrobe records (f795e8ba) build on each other: every colour of a garment ends at the same first
template. The body is read off the model names of the pieces of that family that are known (engine/npcpiecedata.py:
mr1 is Jason's body, fr1 Lucia's). A family with pieces for more than one body is left out. Measured against the kits
whose body the app knows by itself: 3,073 of 3,074 agree, and all 311 catalogue garments.
"""
import base64
import collections
import pickle
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'engine')]
import charlookscachex as X                 # noqa: E402
import charlookshash as H                   # noqa: E402
import gen_charlookscache as G              # noqa: E402
import npcpiecedata as N                    # noqa: E402

HEAD = '''# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Whose body a wardrobe kit without a name is made for (Custom hash). Written by tools/gen_kitbodies.py: see there."""
import base64
import struct
import zlib

_Z = {
%s}
_B = {}


def body(kit):
    """'jason' or 'lucia' for a kit (8 hex digits) of the game's wardrobe the app has no name for, else None."""
    if not _B:
        for who, z in _Z.items():
            raw = zlib.decompress(base64.b64decode(z))
            for h in struct.unpack('>%%dI' %% (len(raw) // 4), raw):
                _B['%%08x' %% h] = who
    return _B.get(kit)
'''


def main():
    recs = pickle.load(open(sys.argv[1], 'rb'))
    root = {k: G.chain(recs, k)[-1]['KitName'] for k in recs}
    fam = collections.defaultdict(set)
    for h, e in N.PIECES.items():
        k = int(h, 16)
        if k in root:
            fam[root[k]].add('jason' if '_mr1' in e[0] else 'lucia' if '_fr1' in e[0] else 'other')
    out = {'jason': [], 'lucia': []}
    for kit in X.entries():
        k = int(kit, 16)
        b = fam.get(root.get(k)) or ()
        if len(b) == 1 and next(iter(b)) in out and H.known('jason', kit) is None:
            out[next(iter(b))].append(k)
    rows = ''
    for who, ks in out.items():
        z = base64.b64encode(zlib.compress(struct.pack('>%dI' % len(ks), *sorted(ks)), 9)).decode()
        rows += "    '%s': (\n%s    ),\n" % (who, ''.join("        '%s'\n" % z[i:i + 110] for i in range(0, len(z), 110)))
    (ROOT / 'engine/kitbodies.py').write_text(HEAD % rows)
    print({w: len(k) for w, k in out.items()})


if __name__ == '__main__':
    main()
