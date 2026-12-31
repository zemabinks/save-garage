# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Kyle's "Buddy...?" closed without being played ('kyleBuddy'), shown by storyfixes.py in the Completion tab.
Experimental: not tested on a console.

WHAT IT IS FOR (GitHub #289, el-smeagel)
  Kyle's third mission, "Buddy...?" (Chapter 3), starts when Jason comes near it. Leave again and the game counts it as
  finished: the marker is gone, the phone says it has expired, and it can't be played any more.

WHERE IT LIVES
  * ScriptFlow's active steps (see storyfixes.py): 3b1e5b12 waits for the mission, 85e346af is the step after it.
  * ScriptGameCompletion 5299e475: the mission's record d1d619dd, type 2.
  * Section 940e954d (the activities the game has announced): list 84a65919 holds the ones on offer, e7c7e525 a row of
    flags for each one, 56df0684: 64 while it is on offer, 128 or 192 when it is over.
  * The mission's play time in milliseconds: the stat 6c7628d0 with d1d619dd as its owner.

WHAT OUR SAVES SHOW (27 Dec 2026, 147 saves read)
  * el-smeagel's three game-written saves, before the mission showed up, while it was on offer and right after he left it.
    From the second to the third 3b1e5b12 leaves the active steps, 85e346af joins them, 272b9a07 is counted once more
    (3 to 4), the record is added, the flags go from 64 to 128 and the mission leaves the list of those on offer.
  * All 13 saves with the mission on offer have 3b1e5b12 active, 272b9a07 at 3 and no record. None of the 31 with the
    record has 3b1e5b12 active.
  * Play time: 34 seconds in his save, 166 seconds or more in every other save whose game was really played on.

WHAT IT WRITES
  Those four places back to what the save had while the mission was on offer. Nothing else: the play time, the phone's
  messages and every other step stay as they are.

WHEN IT IS OFFERED
  The record is there, the play time is more than nothing and under SHORT, 85e346af is active, 3b1e5b12 is in neither
  list, and the mission has its row of flags and isn't on offer.
"""
import json

import featurelib as fl
import socialposts

KEY = 'kyleBuddy'
NAME = 'Kyle’s Buddy...? closed without playing it'
MISSION = 0xd1d619dd
WAITING, AFTER, COUNTED = 0x3b1e5b12, 0x85e346af, 0x272b9a07      # flow steps
PLAYTIME, SHORT = 0x6c7628d0, 100000                              # ms; the shortest real play in our saves is 166 s
SEC_OFFERS = 0x940e954d
K_OFFERED, K_ROWS, K_NAME, K_FLAGS = '$0x84a65919', '$0xe7c7e525', '$0xacec22be', '$0x56df0684'
ON_OFFER, OVER = b'64', (b'128', b'192')
HASH = b'{"$data":"0x%08x"}' % MISSION


def _flow(s):
    import storyfixes as sf                        # it imports this module
    t = s.text(sf.SEC)
    return (t, *sf._lists(t))


def _records(t):
    """[(start, end)] of every completion record, and the ones of the mission."""
    i, _ = fl.walk(t, socialposts.SCRIPT, fl.key(socialposts.SEC_COMPLETION), socialposts.INNER, socialposts.K_RECORDS)
    els = fl.elements(t, i)
    return i, els, [k for k, (a, z) in enumerate(els) if json.loads(t[a:z])[socialposts.K_RECORD_ID].get('$data') == '0x%08x' % MISSION]


def _offers(t):
    """(the list on offer, its elements, where the mission's flags are written or None, whether it is on offer)."""
    i, _ = fl.walk(t, fl.CODE, fl.key(SEC_OFFERS), K_OFFERED)
    rows, _ = fl.walk(t, fl.CODE, fl.key(SEC_OFFERS), K_ROWS)
    mine = []
    for a, _ in fl.elements(t, rows):
        n, m = fl.member(t, a, K_NAME)
        if t[n:m] == HASH:
            mine.append(fl.member(t, a, K_FLAGS))
    els = fl.elements(t, i)
    return i, els, mine[0] if len(mine) == 1 else None, any(t[a:z] == HASH for a, z in els)


def _look(s):
    """The state, or None when the save can't be read for it."""
    try:
        _, _, _, cmds, nodes = _flow(s)
        records = _records(s.text(socialposts.SEC_COMPLETION))[2]
        t = s.text(SEC_OFFERS)
        _, _, flags, offered = _offers(t)
        played = fl.Stats(s.text(fl.STATS)).value(PLAYTIME, 0, MISSION, 0)
    except (fl.money.SaveError, fl.FeatureError, ValueError, KeyError, IndexError, TypeError, AttributeError):
        return None
    active, done = {c[0] & fl.M32 for c in cmds}, {n[0] & fl.M32 for n in nodes}
    if not records:
        return 'armed' if WAITING in active else 'not_reached'
    if WAITING in active or len(records) != 1:
        return 'unknown'
    if not 0 < played < SHORT:
        return 'done'
    if AFTER in active and not {WAITING, AFTER} & done and flags and t[flags[0]:flags[1]] in OVER and not offered:
        return 'stuck'
    return 'unknown'


def read_fix(s):
    """This entry of storyfixes.read(), or None when the save can't be read for it."""
    state = _look(s)
    if state is None:
        return None
    return {'key': KEY, 'name': NAME, 'state': state, 'canFix': state == 'stuck', 'status': 'untested'}


def _join(t, start, parts):
    return fl.splice(t, start, fl.value_end(t, start), b'[' + b','.join(parts) + b']')


def apply(b):
    """-> (new bytes, log). Puts the mission back on offer; no change when it is on offer already ('armed').
    'fix_not_applicable' (detail: the state) otherwise, 'verify_failed' if the read-back finds anything else changed."""
    import storyfixes as sf
    s = fl.Save(b)
    state = _look(s)
    if state is None:
        raise fl.FeatureError('layout_changed')
    if state == 'armed':
        return b, []
    if state != 'stuck':
        raise fl.FeatureError('fix_not_applicable', detail=state)
    new = {}
    # the story steps
    t, cmds_s, _, cmds, nodes = _flow(s)
    orders = {tuple(c[4]) for c in cmds}
    if len(orders) != 1 or not sf._sorted_unique([c[0] for c in cmds]):
        raise fl.FeatureError('layout_changed')
    keys = orders.pop()
    rec = lambda x, n: sf._record(keys, {'flow': x, 'activationCount': n, 'triggeredResults': 0})
    steps = {c[0]: bytes(t[c[3][0]:c[3][1]]) for c in cmds if c[0] != sf._s32(AFTER)}
    steps[sf._s32(WAITING)] = rec(WAITING, 1)
    want = {c[0]: (c[1], c[2]) for c in cmds if c[0] != sf._s32(AFTER)}
    want[sf._s32(WAITING)] = (1, 0)
    if want.get(sf._s32(COUNTED)) == (4, 0):
        steps[sf._s32(COUNTED)], want[sf._s32(COUNTED)] = rec(COUNTED, 3), (3, 0)
    new[sf.SEC] = _join(t, cmds_s, [steps[k] for k in sorted(steps)])
    # the completion record
    t = s.text(socialposts.SEC_COMPLETION)
    i, els, mine = _records(t)
    new[socialposts.SEC_COMPLETION] = _join(t, i, [bytes(t[a:z]) for k, (a, z) in enumerate(els) if k not in mine])
    # the list of activities on offer and the mission's flags; the later place in the text first
    t = s.text(SEC_OFFERS)
    i, els, flags, _ = _offers(t)
    for at, text in sorted([(i, None), (flags[0], ON_OFFER)], reverse=True):
        t = _join(t, i, [bytes(t[a:z]) for a, z in els] + [HASH]) if text is None else fl.splice(t, flags[0], flags[1], text)
    new[SEC_OFFERS] = t
    old = {h: json.loads(s.text(h)) for h in new}
    for h, t in new.items():
        s.set_text(h, t)
    out = s.build()
    # read back: only these sections changed, and in them only what is written above
    s0, s2 = fl.Save(b), fl.Save(out)
    at = {s0.index(h): h for h in new}
    if [e[0] for e in s0.ents] != [e[0] for e in s2.ents] or len(s0.secs) != len(s2.secs) \
            or any(y != (new[at[n]] if n in at else x) for n, (x, y) in enumerate(zip(s0.secs, s2.secs))) or _look(s2) != 'armed':
        raise fl.FeatureError('verify_failed')
    got = {h: json.loads(s2.text(h)) for h in new}
    lst = lambda d, h: d[h][sf.SCRIPT][fl.key(h)][sf.INNER]
    f0, f1 = lst(old, sf.SEC)[sf.K_FLOW], lst(got, sf.SEC)[sf.K_FLOW]
    if {c[sf.K_ID]: (c[sf.K_ACT], c[sf.K_TRIG]) for c in f1.pop(sf.K_CMDS)} != want:
        raise fl.FeatureError('verify_failed')
    f0.pop(sf.K_CMDS)
    c0, c1 = (lst(x, socialposts.SEC_COMPLETION)[socialposts.K_RECORDS] for x in (old, got))
    c0[:] = [r for r in c0 if r[socialposts.K_RECORD_ID] != {'$data': '0x%08x' % MISSION}]
    o0 = old[SEC_OFFERS][fl.CODE][fl.key(SEC_OFFERS)]
    o0[K_OFFERED].append(json.loads(HASH))
    for r in o0[K_ROWS]:
        if r[K_NAME] == json.loads(HASH):
            r[K_FLAGS] = int(ON_OFFER)
    if old != got or len(c0) != len(c1):
        raise fl.FeatureError('verify_failed')
    return out, [{'what': 'story_fix', 'fix': KEY, 'label': 'Story fix: ' + NAME, 'name': NAME, 'from': 'stuck', 'to': 'armed'}]
