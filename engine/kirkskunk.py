# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Kirk's Skunk Apeology 101 closed after three attempts ('kirkSkunk'), shown by storyfixes.py in the Completion tab.
Experimental.

WHAT IT IS FOR (GitHub #864, PedroFMBranco)
  Skunk Apeology 101 can end without finishing. It can be played three times. After the third the marker is gone, Kirk
  only answers with voicemail, Advanced Skunk Apeonomics never opens and the effigies do nothing.

WHERE IT LIVES
  ScriptFlow's two lists (see storyfixes.py): active steps (FlowCommand) and finished steps (FlowNode). Each attempt has
  its own completion record: 1b32e06f, ba5f3b0f, 700e5cf5.

WHAT OUR SAVES SHOW (27 Dec 2026, 144 saves read)
  * Before the mission is passed: OPEN are active steps (or only the first of them), the rest of DONE and NEXT are in
    neither list. No save has ENDED, the step the third attempt closes with.
  * Two game-written saves are from right after the mission: all of DONE finished, all of NEXT active with 1 / 0, and
    5071d155 in neither list. That is what this writes, step for step.
  * Later on NEXT are finished steps too.

WHAT WAS TESTED (PedroFMBranco, PS5)
  The same edit on his own save: "Help Kirk find Mr. Mangrove" came up on the map, the effigies counted, the next mission
  started and he passed it. One save on one console.

WHAT IT WRITES
  OPEN leave the active steps, DONE join the finished steps, NEXT join the active steps, each at its sorted place. The
  three completion records, ENDED and the rest of the save stay as they are.

WHEN IT IS OFFERED
  ENDED finished, all three attempts recorded, OPEN active, and nothing else of DONE and NEXT in either list.
"""
import featurelib as fl
import socialposts

KEY = 'kirkSkunk'
NAME = 'Kirk’s Skunk Apeology 101 closed after three attempts'
ENDED = 0xa2c4e272                                 # the third attempt closed the mission
PASSED = 0xe58cdcef                                # finished in every save that has the mission done
ATTEMPTS = (0x1b32e06f, 0xba5f3b0f, 0x700e5cf5)    # completion records
OPEN = (0x5071d155, 0x5578a96a, 0x7f4f63bb)
DONE = (0x514f6ae9, 0xc4e34013, 0x5578a96a, 0x7f4f63bb, 0xf326515e, PASSED)
NEXT = (0x9f49abfb, 0x572d8934, 0x72d5ef60, 0xbd0a420b, 0x5c799f59, 0xb8997e7b, 0x0bd0775a, 0x85b7ded5, 0x81774a5a, 0x89c5f99c)


def _lists(s):
    """(active steps, finished steps) of the save as storyfixes reads them."""
    import storyfixes as sf                        # it imports this module
    return sf._lists(s.text(sf.SEC))


def _look(s):
    """The state, or None when the save can't be read for it."""
    try:
        _, _, cmds, nodes = _lists(s)
    except (fl.money.SaveError, fl.FeatureError, ValueError, KeyError, IndexError, TypeError):
        return None
    active, done = {c[0] & fl.M32 for c in cmds}, {n[0] & fl.M32 for n in nodes}
    records = socialposts._records(s)
    if active & done or records is None:
        return 'unknown'
    if PASSED in done:
        return 'armed' if active & set(NEXT) else 'done'
    if ENDED not in done:
        return 'clear'
    rest = (set(DONE) | set(NEXT)) - set(OPEN)
    if all(r in records for r in ATTEMPTS) and set(OPEN) <= active and not rest & (active | done):
        return 'stuck'
    return 'unknown'


def read_fix(s):
    """This entry of storyfixes.read(), or None when the save can't be read for it."""
    state = _look(s)
    if state is None:
        return None
    return {'key': KEY, 'name': NAME, 'state': state, 'canFix': state == 'stuck', 'status': 'reported'}


def apply(b):
    """-> (new bytes, log). Writes the steps the game has after the mission is passed; no change when they are in already
    ('armed'). 'fix_not_applicable' (detail: the state) otherwise, 'verify_failed' if the read-back finds anything else
    changed."""
    import storyfixes as sf
    s = fl.Save(b)
    state = _look(s)
    if state is None:
        raise fl.FeatureError('layout_changed')
    if state == 'armed':
        return b, []
    if state != 'stuck':
        raise fl.FeatureError('fix_not_applicable', detail=state)
    out = sf.move_steps(b, OPEN, NEXT, DONE, lambda x: _look(x) == 'armed')
    return out, [{'what': 'story_fix', 'fix': KEY, 'label': 'Story fix: ' + NAME, 'name': NAME, 'from': 'stuck', 'to': 'armed'}]
