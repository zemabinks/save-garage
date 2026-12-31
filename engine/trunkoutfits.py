# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The five outfits a character keeps in the car trunk: how many of the five places are taken and by what, and a
cleanup that empties them (Save Garage feature module, the Wardrobe's Saved outfits, 1.70.0; GitHub #645, jaymoneyz23).
EXPERIMENTAL: one player did it by hand (VODKA save, loaded in the game); not tested on a PS5.

THE REPORT (GitHub #645)
  Lucia's wardrobe said 5/5 outfits in the trunk, but only three could be seen. With those three taken out it still said
  2/5, with nothing to take out. He compared saves from before and after single changes in the game, found the five
  places, set the last two to 0 by hand, and the wardrobe said ADD TO TRUNK (0/5) with his six saved outfits all there.

WHERE THEY ARE (section e20d2759, ScriptSaveBlock)
  A list 49c1a68a of {character 3e226822, category 91e5dfe8, reference 063fa3f2}. The category TRUNK (0x857a36bb) has five
  records for a character, in every one of the 98 distinct decrypted saves here that has it for that character; the other
  categories (3, 3, 3, 10 and 10 records) aren't outfits in a trunk and are not touched. The characters are c0000002
  (Lucia) and c0000003 (Jason): only that way round do the references fit the outfits each has saved (22 of 22 for the
  first one).
  A reference is 0 for a free place, or the item hash of an outfit row in the wardrobe:
    * character_player_outfit_saved_001 to _010, an outfit the player saved;
    * one of the game's own outfits (Workout Wear, a mission's clothes, ...). New saves start with one of those.
  WHICH SAVED OUTFIT IS WHICH (SAVED): the ten listed slots of PlayerSavedOutfits in the order the game fills them. It
  shows in the number the game gives each "Outfit" a player saves (d690d968): 0 in e251a9c6, 1 in fd375f91, ... 9 in
  6d89bedc; in the saves here that is the most frequent number of each slot (100 of 119 records, the others renumbered
  after an outfit was removed). And 001, 002 and 003 are only ever in a trunk while exactly those slots are in use (52
  of 52).

WHAT IT WRITES (choice {'experimental': True, 'clear': ['lucia', 'jason']})
  The five references of each character named go to 0. No record is added or removed, and the saved outfits, the clothes
  and every other section stay byte for byte as they were.
REFUSED (FeatureError, nothing written): bad_request, experimental_off, layout_changed, verify_failed.
"""
import json

import featurelib as fl
import itemnames
import outfits

FEATURE = 'trunkOutfits'
SEC = 0xe20d2759
SCRIPT, INNER, K_LIST = '$0x24d043f2', '$0x45a134ec', '$0x49c1a68a'
K_WHO, K_CAT, K_REF = '$0x3e226822', '$0x91e5dfe8', '$0x063fa3f2'
TRUNK = 0x857a36bb
PLACES = 5
WHO = {'lucia': 0xc0000002, 'jason': 0xc0000003}
# character_player_outfit_saved_NNN -> the slot of PlayerSavedOutfits it stands for (WHICH SAVED OUTFIT IS WHICH)
SAVED = {fl.joaat('character_player_outfit_saved_%03d' % n): slot for n, slot in enumerate(
    (0xe251a9c6, 0xfd375f91, 0xfefd631d, 0x9c0b9d3b, 0x9dc7a0b3, 0xb8a05664, 0xca6379ea, 0x880274e1, 0x563e915a, 0x6d89bedc), 1)}


def _spans(t):
    """{who: [(reference start, end, value)]} of the trunk's records in the section text t, five or none a character.
    Raises layout_changed for anything else."""
    out = {who: [] for who in WHO}
    lst, _ = fl.walk(t, SCRIPT, fl.key(SEC), INNER, K_LIST)
    for es, _ in fl.elements(t, lst):
        m = {k: (vs, ve) for k, vs, ve in fl.members(t, es)}
        if set(m) != {K_WHO, K_CAT, K_REF}:
            raise fl.FeatureError('layout_changed')
        try:
            owner, cat, ref = (int(t[slice(*m[k])]) & fl.M32 for k in (K_WHO, K_CAT, K_REF))
        except ValueError:
            raise fl.FeatureError('layout_changed')
        if cat != TRUNK:
            continue
        who = next((w for w, h in WHO.items() if h == owner), None)
        if who is None:
            raise fl.FeatureError('layout_changed')
        out[who].append((*m[K_REF], ref))
    if any(len(v) not in (0, PLACES) for v in out.values()):
        raise fl.FeatureError('layout_changed')
    return out


def _records(s):
    """{who: {slot: record text}} of the saved outfits, or {} when they can't be read (then no slot is named)."""
    try:
        t = s.text(outfits.SEC)
        return {who: outfits._slots(t, spans) for who, spans in outfits._layout(t).items()}
    except (fl.money.SaveError, ValueError, KeyError, IndexError, TypeError):
        return {}


def _place(ref, recs):
    """One trunk place for the page: 'free'; 'saved' with the outfit slot's number and label; 'empty', a saved outfit
    whose slot holds no clothes (nothing to see in the game, but it takes a place); or 'game', one of the game's own outfits, with its name when it has one."""
    if not ref:
        return {'kind': 'free'}
    p = {'ref': fl.hexid(ref)}
    if ref not in SAVED:
        return {**p, 'kind': 'game', 'name': itemnames.ITEM_LABELS.get(ref)}
    slot = SAVED[ref]
    p.update(kind='saved', slot=fl.hexid(slot), number=outfits.OUTFIT_ORDER.index(slot) + 1, name=None)
    rec = recs.get(slot)
    if rec is not None:
        label, _, kits = outfits._what(rec)
        if not kits:
            p['kind'] = 'empty'
        else:
            p['name'] = outfits.label_name(label) if label else None
    return p


def read(b):
    """The trunk's five places a character (GET /api/items' 'trunkOutfits'): {'characters': {who: {'places': [...],
    'used': how many are taken, 'empty': how many of those point at an empty outfit slot, 'canClear'}}}. 'places' is [] and
    'canClear' False while the save has no trunk records for the character yet."""
    s = fl.Save(b)
    try:
        spans = _spans(s.text(SEC))
    except (fl.money.SaveError, ValueError, KeyError, IndexError):
        return {'feature': FEATURE, 'characters': {}, 'problem': 'layout_changed', 'risk': 'experimental'}
    recs, chars = _records(s), {}
    for who, rows in spans.items():
        places = [_place(ref, recs.get(who, {})) for _, _, ref in rows]
        used = sum(1 for p in places if p['kind'] != 'free')
        chars[who] = {'places': places, 'used': used, 'empty': sum(1 for p in places if p['kind'] == 'empty'),
                      'canClear': used > 0}
    return {'feature': FEATURE, 'characters': chars, 'risk': 'experimental'}


def _choice(choice):
    if not isinstance(choice, dict) or set(choice) - {'experimental', 'clear'}:
        raise fl.FeatureError('bad_request')
    clear = choice.get('clear') or []
    if not isinstance(clear, list) or not all(isinstance(w, str) and w in WHO for w in clear):
        raise fl.FeatureError('bad_request')
    if clear and choice.get('experimental') is not True:
        raise fl.FeatureError('experimental_off', 'emptying the trunk is experimental')
    return [w for w in WHO if w in clear]


def apply(b, choice):
    """-> (new bytes, log): a log line per character whose trunk held something. An empty trunk changes nothing."""
    who = _choice(choice)
    if not who:
        return b, []
    s = fl.Save(b)
    before = s.text(SEC)
    spans = _spans(before)
    todo = [(w, *r) for w in who for r in spans[w] if r[2]]
    if not todo:
        return b, []
    t = before
    for _, vs, ve, _ in sorted(todo, key=lambda r: -r[1]):
        t = fl.splice(t, vs, ve, b'0')
    want = json.loads(before)
    owners = {WHO[w] for w in who}
    for e in want[SCRIPT][fl.key(SEC)][INNER][K_LIST]:
        if e[K_WHO] & fl.M32 in owners and e[K_CAT] & fl.M32 == TRUNK:
            e[K_REF] = 0
    if json.loads(t) != want:
        raise fl.FeatureError('verify_failed')
    s.set_text(SEC, t)
    out = s.build()
    s0, s2 = fl.Save(b), fl.Save(out)
    n = s0.index(SEC)
    if [e[0] for e in s0.ents] != [e[0] for e in s2.ents] or len(s0.secs) != len(s2.secs) \
            or any(y != (t if i == n else x) for i, (x, y) in enumerate(zip(s0.secs, s2.secs))):
        raise fl.FeatureError('verify_failed')
    return out, [{'what': 'trunk_outfits', 'who': w, 'label': 'Outfits in %s’s car trunk taken out (experimental)' % w.capitalize(),
                  'from': sum(1 for r in todo if r[0] == w), 'to': 0, 'experimental': True} for w in who
                 if any(r[0] == w for r in todo)]
