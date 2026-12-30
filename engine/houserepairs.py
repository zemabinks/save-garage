# Save Garage - Copyright (C) 2026 Save Garage contributors - GNU GPL v3; see LICENSE.
"""The repairs at Jason's Key Lento house (Save Garage feature module, the Completion tab, 1.70.0; GitHub #637,
jimbofreedman). READ ONLY: this module writes nothing.

WHERE IT LIVES
  Section bb410330, 45a134ec / 17c865dc: always five rows in the same order, one per repair. 4fadc447 = the objective's
  text label (textlabels.py), 6b5e08c1 = done.
  The punching bag: ScriptEntityInteraction d7bab5ff, list 047f70c2 has 5d7be327 once it hangs.
  Dolores the snake: d7bab5ff / a432f0fd, the row baebdc60 while she can't be fed again; bed4d535 = the play time left
  until she can, in milliseconds.

EVIDENCE
  jimbofreedman's 115 PS5 saves from three playthroughs: one save after each repair with a written log of what was done in
  between; each pair flips exactly one row. The last one, the painted wall, also records the optional task 449725be. The
  bag and the snake: two saves made from the same one, each with only that done. Our own sample saves have the same rows.
"""
import json

import featurelib as fl
import textlabels

SEC, SEC_BLOCK = 0xbb410330, 0xd7bab5ff
K_BOX, K_ROWS, K_LABEL, K_DONE = '$0x45a134ec', '$0x17c865dc', '$0x4fadc447', '$0x6b5e08c1'
REPAIRS = (0x61b2e512, 0xe763b972, 0x1b57da67, 0x916b2443, 0xf2d17858)
K_USED, BAG = 0x047f70c2, 0x5d7be327
K_WAIT, SNAKE, K_LEFT = 0xa432f0fd, 0xbaebdc60, 0xbed4d535


def _id(v):
    v = v.get('$data') if isinstance(v, dict) else v
    try:
        return int(v, 16) if isinstance(v, str) else int(v)
    except (TypeError, ValueError):
        return None


def _section(s, h):
    """A section's content; the wrapper around it is '$0x24d043f2' here and another one in other sections."""
    wrapper, = json.loads(s.text(h)).values()
    return wrapper[fl.key(h)]


def _values(o, key):
    """Every value stored under key, anywhere in o."""
    if isinstance(o, dict):
        for k, v in o.items():
            if k == key:
                yield v
            yield from _values(v, key)
    elif isinstance(o, list):
        for v in o:
            yield from _values(v, key)


def _ids(o):
    if isinstance(o, dict) and '$data' not in o:
        for v in o.values():
            yield from _ids(v)
    elif isinstance(o, list):
        for v in o:
            yield from _ids(v)
    else:
        yield _id(o)


def _rows(o):
    if isinstance(o, dict):
        if fl.key(K_LEFT) in o:
            yield o
        for v in o.values():
            yield from _rows(v)
    elif isinstance(o, list):
        for v in o:
            yield from _rows(v)


def _extras(s):
    """(the bag hangs, minutes of play until Dolores can be fed again); None for what this save doesn't show."""
    try:
        d = _section(s, SEC_BLOCK)
        used = list(_values(d, fl.key(K_USED)))
        bag = any(BAG in _ids(v) for v in used) if used else None
        waits = list(_values(d, fl.key(K_WAIT)))
        left = [int(r[fl.key(K_LEFT)]) for w in waits for r in _rows(w) if SNAKE in [_id(v) for v in r.values() if not isinstance(v, (bool, list))]]
        return bag, (-(-max(left) // 60000) if left else 0) if waits else None
    except (fl.FeatureError, fl.money.SaveError, ValueError, KeyError, IndexError, TypeError, AttributeError):
        return None, None


def read(b):
    """GET /api/completion's 'houseRepairs': the five repairs, the punching bag and Dolores."""
    try:
        s = fl.Save(b)
        rows = _section(s, SEC)[K_BOX][K_ROWS]
        done = {_id(r[K_LABEL]): r[K_DONE] is True for r in rows}
        if set(done) != set(REPAIRS):
            return {'problem': 'layout_changed'}
    except (fl.FeatureError, fl.money.SaveError, ValueError, KeyError, IndexError, TypeError, AttributeError):
        return {'problem': 'layout_changed'}
    bag, minutes = _extras(s)
    return {'repairs': [{'id': '%08x' % h, 'name': textlabels.TEXT[h], 'done': done[h]} for h in REPAIRS],
            'done': sum(done.values()), 'total': len(REPAIRS), 'punchingBag': bag, 'snakeMinutes': minutes}
