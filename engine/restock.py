# Save Garage - Copyright (C) 2026 Save Garage contributors - GNU GPL v3; see LICENSE.
"""Robbed places full again (Save Garage feature module, the Completion tab's Experiments, 1.70.0; GitHub #662,
gabriele-gaudissard). EXPERIMENTAL: only with choice {'experimental': True}. Not tested on a console.

WHERE IT LIVES
  Section 3a4cbf5d (Robbery), LocationRecords b4475960 / 205b6247: one record for each place robbed so far, sorted by its
  key, with 52f97399 = the game's clock (ScriptInitialSpawn LastTimeOfDay, seconds) at the last robbery there, and lists of
  the tills, cases and safes taken then.

EVIDENCE (six game-written PS5 saves from the request: a liquor store and a jewellery store, each before the robbery, right
after it, and the next day in the game with the shelves full again)
  The robbery adds the store's record with the clock of that moment. When the store has its goods back a day later, its
  record is still exactly the same, taken cases included, and no other section names the store. So the game fills a place
  by comparing that time with its clock, and doesn't write anything when it does. In 144 saves no record is ever cleared.

WHAT IT WRITES ({'experimental': True, 'all': True})
  Every record whose time is less than RECENT before the clock (or after it, as a clock set back leaves it) gets the time
  the clock had OLD ago. Nothing else: the lists of the record, the 100% checklist, the counters and the cash stay, so a
  place already counted as fully hit stays counted. The read-back checks exactly that.
  Refused (FeatureError, nothing written): bad_request, experimental_off, layout_changed, verify_failed.
"""
import json

import featurelib as fl
import heistprep
import jsonedit as je
import world

FEATURE = 'restock'
SEC = 0x3a4cbf5d
K_LOCS, K_LIST, K_TIME = '$0xb4475960', '$0x205b6247', '$0x52f97399'
DAY = 86400
RECENT, OLD = 14 * DAY, 30 * DAY


def _clock(s):
    return int(world._num(je.get(s.text(world.SPAWN), world._spawn() + [world.LAST_TIME])))


def _times(t):
    """[(start, end, time)] of each location record's last robbery, in the save's order."""
    i, _ = fl.walk(t, fl.CODE, fl.key(SEC), K_LOCS, K_LIST)
    out = []
    for vs, _ in fl.elements(t, i):
        a, z = fl.member(t, vs, K_TIME)
        out.append((a, z, int(t[a:z])))
    return out


def _recent(times, now):
    return [x for x in times if x[2] > now - RECENT]


def read(b):
    """GET /api/completion's 'restock': places robbed so far, and those robbed in the last RECENT of the game's clock."""
    try:
        s = fl.Save(b)
        times = _times(s.text(SEC))
        n = len(_recent(times, _clock(s)))
    except (fl.FeatureError, fl.money.SaveError, ValueError, KeyError, IndexError, TypeError):
        return {'feature': FEATURE, 'problem': 'layout_changed', 'risk': 'experimental'}
    return {'feature': FEATURE, 'places': len(times), 'recent': n, 'days': RECENT // DAY, 'risk': 'experimental'}


def apply(b, choice):
    """choice: {'experimental': True, 'all': True} -> (new bytes, log)."""
    if not choice:
        return b, []
    if not isinstance(choice, dict) or set(choice) - {'experimental', 'all'} or choice.get('all') is not True:
        raise fl.FeatureError('bad_request')
    if choice.get('experimental') is not True:
        raise fl.FeatureError('experimental_off', 'filling robbed places again is experimental')
    s = fl.Save(b)
    before = s.text(SEC)
    now = _clock(s)
    change = _recent(_times(before), now)
    if not change:
        return b, []
    new, t = now - OLD, before
    if new <= 0:
        raise fl.FeatureError('layout_changed')
    for a, z, _ in reversed(change):                              # from the end, so earlier spans stay valid
        t = t[:a] + b'%d' % new + t[z:]
    want = json.loads(before)
    for rec in want[fl.CODE][fl.key(SEC)][K_LOCS][K_LIST]:
        if rec[K_TIME] > now - RECENT:
            rec[K_TIME] = new
    if json.loads(t) != want:
        raise fl.FeatureError('verify_failed')
    s.set_text(SEC, t)
    out = s.build()
    heistprep._others_unchanged(b, out, SEC, t)
    return out, [{'what': FEATURE, 'label': 'Robbed places full again (experimental)', 'from': len(change), 'to': 0, 'experimental': True}]
