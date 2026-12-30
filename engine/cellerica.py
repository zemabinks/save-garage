# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Andy never calls about the Cellerica fee ('cellericaFee'), shown by storyfixes.py in the Completion tab.
Experimental: not tested on a console.

WHAT IT IS FOR (GitHub #650, TeaGuyX; worked out by StackTheFennec)
  After the three Cellerica deliveries Andy calls and asks for $5,000. In a stuck save he never does: the list says "Pay
  the Cellerica Fee" with -1 of 5000, there is no request on BuckMe, and PEACH! never opens.

WHERE IT LIVES
  ScriptFlow's two lists (see storyfixes.py): active steps (FlowCommand) and finished steps (FlowNode). The deliveries have
  the completion records 8b8f432d and 900bf652, the last one for the garage pickup; PEACH! has d06a1205.

WHAT THE SAVES SHOW (27 Dec 2026, 147 saves read)
  * StackTheFennec made a save at every step of the strand. Between the third delivery and Andy's call the steps DONE are
    finished, and CALL and WAITING are active. After the call both are finished.
  * TeaGuyX's stuck save (game-written) has the third delivery's record and WAITING active, but not one of DONE, and CALL in neither list.
  * All 63 other saves with DONE finished have it complete. No other save has the third delivery's record without PEACH!'s
    and none of DONE.

WHAT IT WRITES
  DONE join the finished steps and CALL joins the active steps, each at its sorted place. No money moves, and the rest of
  the save stays as it is.

WHEN IT IS OFFERED
  The third delivery's record is there and PEACH!'s isn't, WAITING is active, and nothing of DONE and CALL is in either list.
"""
import featurelib as fl
import socialposts

KEY = 'cellericaFee'
NAME = 'Andy never calls about the Cellerica fee'
DONE = (0xec2fc1b5, 0x02a67ef8, 0x79e7fdc9, 0x953bb3da, 0xd3178d37, 0xd5682f0d, 0xf7eedf13)
CALL, WAITING = 0xb08cf2a6, 0xcae24208
PICKUP, PEACH = 0x900bf652, 0xd06a1205             # completion records


def _look(s):
    """The state, or None when the save can't be read for it."""
    import storyfixes as sf                        # it imports this module
    try:
        _, _, cmds, nodes = sf._lists(s.text(sf.SEC))
    except (fl.money.SaveError, fl.FeatureError, ValueError, KeyError, IndexError, TypeError):
        return None
    active, done = {c[0] & fl.M32 for c in cmds}, {n[0] & fl.M32 for n in nodes}
    records = socialposts._records(s)
    if records is None:
        return 'unknown'
    if PEACH in records:
        return 'done'
    if set(DONE) <= done:
        return 'armed'
    if PICKUP not in records:
        return 'clear'
    return 'stuck' if WAITING in active and not (set(DONE) | {CALL}) & (active | done) else 'unknown'


def read_fix(s):
    """This entry of storyfixes.read(), or None when the save can't be read for it."""
    state = _look(s)
    if state is None:
        return None
    return {'key': KEY, 'name': NAME, 'state': state, 'canFix': state == 'stuck', 'status': 'untested'}


def apply(b):
    """-> (new bytes, log). No change when the steps are in already ('armed'). 'fix_not_applicable' (detail: the state)
    otherwise, 'verify_failed' if the read-back finds anything else changed."""
    import storyfixes as sf
    state = _look(fl.Save(b))
    if state is None:
        raise fl.FeatureError('layout_changed')
    if state == 'armed':
        return b, []
    if state != 'stuck':
        raise fl.FeatureError('fix_not_applicable', detail=state)
    out = sf.move_steps(b, (), (CALL,), DONE, lambda x: _look(x) == 'armed')
    return out, [{'what': 'story_fix', 'fix': KEY, 'label': 'Story fix: ' + NAME, 'name': NAME, 'from': 'stuck', 'to': 'armed'}]
