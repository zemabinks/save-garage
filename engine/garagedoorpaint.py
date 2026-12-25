"""Experimental front and rear door paint on parked vehicles without HQ models.

Each pair of doors selects one side and one replacement paint channel.
Keep explicit stock, removal and inventory-backed layouts separate from
empty slots. The passenger-side rear colour 2 points at another target
in the data, so those IDs are recognised but never offered here.
"""

CHANNELS = {'A': ('d9e0e552', '4240f27e'), 'B': ('a23f3b0d', '6333473d')}


class DoorPaint:
    def __init__(self, slot, label, key, names, source, words, items, models):
        self.slot = slot
        self.label = label
        self.key = key
        self.names = names
        self.source = source
        self.words = frozenset(words)
        self.items = frozenset(items)
        self.models = models

    def choices(self, words):
        import garagefactory as gf
        saved = [w for w in words if w in self.words]
        if len(saved) > 1:
            return ()
        active = set()
        for channel, (finish, colour) in CHANNELS.items():
            counts = tuple(sum(w in gf.GROUPS[key] for w in words) for key in (finish, colour))
            if counts in ((1, 0), (0, 1), (1, 1)):
                active.add(channel)
        if saved and self.source.get(saved[0]) not in active:
            return ()
        return tuple(w for w in self.names if self.source[w] in active)

    def available(self, model, spec, words, children, slot_id):
        if model not in self.models or self.models[model] != spec:
            return ()
        if any(row['slot'] == slot_id or row['item'] in self.items or row['item'] in self.words
               for row in children):
            return ()
        return self.choices(words)

    def optional(self, state):
        # Re-adding an embedded factory part would move it in the record.
        return self.words.isdisjoint(state['words']) or self in _tail(state)

    def needs_check(self, model, swap):
        return model in self.models and not self.words.isdisjoint((*swap['put'], *swap['drop']))

    def valid(self, state, swap, changed):
        allowed = state.get(self.key)
        if not allowed:
            return False
        old = [w for w in swap['drop'] if w in self.words]
        new = [w for w in swap['put'] if w in self.words]
        if len(old) > 1 or len(new) > 1 or any(w not in allowed for w in old + new):
            return False
        if not new:
            return self.optional(state) and self.words.isdisjoint(changed)
        return new[0] in changed and new[0] in self.choices(changed)


FRONT = DoorPaint(
    'doors_front', 'Front doors', 'frontDoors',
    names={
        0xf458d117: 'Driver door in replacement colour 1',
        0x08b5e4d1: 'Driver door in replacement colour 1, second kind',
        0x9b4b91fe: 'Driver door in replacement colour 2',
        0x4fe9b07d: 'Driver door in replacement colour 2, second kind',
        0xed0d017c: 'Passenger door in replacement colour 1',
        0x30719d6f: 'Passenger door in replacement colour 1, second kind',
        0x5567b33b: 'Passenger door in replacement colour 2',
        0xe378ad94: 'Passenger door in replacement colour 2, second kind',
    },
    source={
        0xf458d117: 'A',
        0x08b5e4d1: 'A',
        0x9b4b91fe: 'B',
        0x4fe9b07d: 'B',
        0xed0d017c: 'A',
        0x30719d6f: 'A',
        0x5567b33b: 'B',
        0xe378ad94: 'B',
    },
    words=(
        0x08b5e4d1, 0x1cf5f798, 0x30719d6f, 0x32ecdfd5, 0x4fe9b07d, 0x5567b33b,
        0x5f2f7cb0, 0x7731ed16, 0x935e1f04, 0x9b4b91fe, 0xbe3932fb, 0xd2910215,
        0xe378ad94, 0xe540882e, 0xed0d017c, 0xf458d117,
    ),
    items=(
        0x08ad99c5, 0x141cff1f, 0x4b738d02, 0x4f15495a, 0x6be0d8b3, 0x72f8862d,
        0x909a43d4, 0x9693f206, 0xae588f14, 0xc8f8007b, 0xf497b07b,
    ),
    models={
        0x02e19879: 0x1f1fc479,  # tiptruck
        0x0a90ed5c: 0xac7440a2,  # phantom3
        0x21eee87d: 0x975cd01f,  # packer
        0x2954a08a: 0xb9befc06,  # iota
        0x32b91ae8: 0x133b5da6,  # biff
        0x35ed670b: 0xead13a83,  # mule
        0x45d56ada: 0xdcf24943,  # ambulance
        0x59b35f0c: 0x3bc85b48,  # transgressor
        0x5a82f9ae: 0xd05ceb56,  # hauler
        0x7074f39d: 0x94ba1172,  # bulldozer
        0x70cb15b3: 0x019b0403,  # guardiantx2
        0x744ca80d: 0x9f7edb61,  # taco
        0x7a61b330: 0x52bd63a8,  # benson
        0x9a5b1dcc: 0x2f0cab8f,  # rubble
        0x9c46d824: 0xe63a8533,  # mb210
        0xa5be6c3c: 0xe8690b0a,  # bison4
        0xb12314e0: 0xfc6a76cb,  # towtruck
        0xbe819c63: 0x7ad0649c,  # rentalbus
        0xd80f4a44: 0xd62c3613,  # patriot3
    },
)

REAR = DoorPaint(
    'doors_rear', 'Rear doors', 'rearDoors',
    names={
        0xd3c30ff0: 'Driver side rear door in replacement colour 1',
        0xf3d3efe6: 'Driver side rear door in replacement colour 1, second kind',
        0xc1015ded: 'Driver side rear door in replacement colour 2',
        0xf891bace: 'Driver side rear door in replacement colour 2, second kind',
        0x22afecc5: 'Passenger side rear door in replacement colour 1',
        0x2c54189e: 'Passenger side rear door in replacement colour 1, second kind',
    },
    source={
        0xd3c30ff0: 'A',
        0xf3d3efe6: 'A',
        0xc1015ded: 'B',
        0xf891bace: 'B',
        0x22afecc5: 'A',
        0x2c54189e: 'A',
    },
    words=(
        0x19cd6014, 0x1be914fe, 0x22afecc5, 0x2c54189e, 0x2d9b3862, 0x2e2d3b60,
        0x31c88af4, 0x739732b8, 0x73ac276c, 0x85579284, 0x8c2920bd, 0x99f311ed,
        0xa8d78a3c, 0xaa752073, 0xbadb2e43, 0xbcc61d0c, 0xc1015ded, 0xc3017728,
        0xc9b836f0, 0xce8bc996, 0xd36285c3, 0xd3c30ff0, 0xd8257bd3, 0xdb6d5a5a,
        0xdd08d593, 0xdfc2a671, 0xe477488a, 0xe798eea6, 0xebd73835, 0xf1930fa0,
        0xf3d3efe6, 0xf891bace,
    ),
    items=(
        0x196933c5, 0x2ef3032e, 0x455cdd11, 0x527872ad, 0x58c078cf, 0x6aca87f9,
        0x77e9c492, 0xaa2483e4, 0xbb40191b, 0xcd8b5ff7, 0xd69b4721,
    ),
    models={
        0x2954a08a: 0xb9befc06,  # iota
        0x35ed670b: 0xead13a83,  # mule
        0x7074f39d: 0x94ba1172,  # bulldozer
        0x70cb15b3: 0x019b0403,  # guardiantx2
        0x744ca80d: 0x9f7edb61,  # taco
        0xd80f4a44: 0xd62c3613,  # patriot3
    },
)

LISTS = (FRONT, REAR)


def _tail(state):
    """Recognise only a reversible suffix in front-then-rear order."""
    words = state['words']
    tail = {}
    for group in reversed(LISTS):
        end = len(words) - len(tail)
        if end and words[end - 1] in state.get(group.key, ()):
            tail[group] = words[end - 1]
    if FRONT in tail and REAR not in tail and len(words) >= 2 and words[-2] in state.get(REAR.key, ()):
        return {}
    return tail


def split_tail(state, words, drop, put):
    """Separate optional door parts before merging the other slots in place.

    Only modify the local working list and removal set. This keeps insertion
    order stable when both pairs change or the first pair is cleared alone.
    """
    if not any(state.get(group.key) and (not group.words.isdisjoint(drop) or not group.words.isdisjoint(put))
               for group in LISTS):
        return []
    tail = _tail(state)
    if tail:
        del words[-len(tail):]
    append = []
    for group in LISTS:
        if not state.get(group.key) or not group.words.isdisjoint(words):
            continue
        saved = tail.get(group)
        if saved is not None and saved not in drop:
            append.append(saved)
        append.extend(w for w in put if w in group.words and w not in append)
        drop.difference_update(group.words)
    return append
