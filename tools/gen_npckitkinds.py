# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Write engine/npckitkinds.py: what kind of thing a kit of the game's own people is, for the kits no other table of Save
Garage knows. Add a character (charlooksadd.py) listed them all as "not a kit Save Garage knows" (toshibro and
psykokwak1313, Discord, 27 Dec 2026: 15 of 21 kits of one character).

    python3 -I tools/gen_npckitkinds.py <folder of the NPC outfit batches b*.json>

KINDS, by the layer the game's ped data puts a kit on (checked against the kits whose role is known):
  tattoo  only decorations, on one of the four layers where every known kit is a tattoo (one: a body decal)
  skin    only decorations on the head's layer, or a skin overlay tag there: known ones are make-up and overlays
  mark    only decorations on the layer where known kits are overlays and tattoos both
  cloth   a kit with a model or textures of its own, that isn't hair, a beard, a face part, hands or feet
Only item ids come out. Nothing here changes what a look writes: it names what was left out.
"""
import base64
import glob
import json
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'engine' / 'npckitkinds.py'
sys.path.insert(0, str(ROOT / 'engine'))
HEAD_LAYER, MARK_LAYER = 'c31870ed', 'a56cb281'
TATTOO_LAYERS = {'cf49863a', 'dca820f7', '390a59ba', 'bc15dfd3'}
SKIN_LAYERS = {'b4d9d470', 'e0622b84', '9583343f'}           # arms, legs and feet: clothes there only with a model
OVERLAY_TAG = '37192355'
NOT_CLOTH = ('head_', 'hair', 'beard', 'brows', 'lashes', 'leghair', 'teeth', 'eye', 'feet', 'hand_', 'hands', 'player',
             'scextra', 'crm', 'crf', 'crb', 'crr', 'cra', 'cs_', 'hc_', 'u_', 'body')
TEXT = '''# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""What kind of thing a kit of the game's own people is, where no other table knows it: 'tattoo', 'skin' (make-up or a
skin overlay), 'mark' (one of the two, or a tattoo) or 'cloth' (clothing, jewellery, nails). Written by
tools/gen_npckitkinds.py: see there. COUNTS: %s."""
import base64
import zlib

_DATA = {
%s}
_KIND = {}


def kind(kit):
    """The kind of a kit (8 hex digits), or None."""
    if not _KIND:
        for k, s in _DATA.items():
            raw, at = zlib.decompress(base64.b85decode(s)), 0
            n = len(raw) // 4
            for i in range(n):                               # four planes of the bytes of the differences, high first
                at += int.from_bytes(bytes(raw[i + n * j] for j in range(4)), 'big')
                _KIND['%%08x' %% at] = k
    return _KIND.get(str(kit).lower())
'''


def pack(kits):
    v, last, d = sorted(int(k, 16) for k in kits), 0, []
    for x in v:
        d.append((x - last).to_bytes(4, 'big'))
        last = x
    return base64.b85encode(zlib.compress(b''.join(bytes(b[j] for b in d) for j in range(4)), 9)).decode()


def kind_of(it):
    layer, dr = it.get('layer'), it.get('drawable') or ''
    if not dr and not it.get('guid'):
        if it.get('decorations'):
            return 'tattoo' if layer in TATTOO_LAYERS else 'mark' if layer == MARK_LAYER else 'skin' if layer == HEAD_LAYER else None
        return 'skin' if layer == HEAD_LAYER and OVERLAY_TAG in (it.get('tags') or {}) else None
    if layer == HEAD_LAYER or dr.startswith(NOT_CLOTH) or it.get('hair_preset') or (not dr and layer in SKIN_LAYERS):
        return None
    return 'cloth'


def main(folder):
    import charlooksadd as A
    info = {}
    for f in sorted(glob.glob(folder + '/b*.json')):
        for v in json.load(open(f, encoding='utf-8')).values():
            for p in v if isinstance(v, list) else ():
                for it in (p.get('items') or []) if isinstance(p, dict) else ():
                    info.setdefault(it['item'], it)
    out = {}
    for k, it in info.items():
        kd = kind_of(it)
        if kd and not any(A._role(w, k) for w in ('lucia', 'jason')):
            out.setdefault(kd, set()).add(k)
    rows = ''
    for kd in sorted(out):
        s = pack(out[kd])
        rows += '    %r: (\n%s    ),\n' % (kd, ''.join('        %r\n' % s[i:i + 108] for i in range(0, len(s), 108)))
    OUT.write_text(TEXT % (', '.join('%s %d' % (k, len(out[k])) for k in sorted(out)), rows), 'utf-8')
    print({k: len(v) for k, v in out.items()}, OUT.stat().st_size)


if __name__ == '__main__':
    main(sys.argv[1])
