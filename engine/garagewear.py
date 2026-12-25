"""Experimental wear part lists for parked base vehicles.

State numbers come from the wear features. They do not measure damage.
Each bit in a model mask permits the corresponding numbered state.
Keep required parts, inventory-backed slots and kit-owned lists separate.
"""

TITLES = {
    'wear_engine': 'Engine wear',
    'wear_truckbed': 'Truck bed wear',
    'wear_tires': 'Tire wear',
    'wear_wheels': 'Wheel wear',
    'wear_interior': 'Interior wear',
}

STATES = {
    'wear_engine': (0xf9c270bb, 0x73070847, 0x4cc73b1c, 0x1a082a9e, 0x0e5202d6, 0x860437f9),
    'wear_truckbed': (0x110d1be0, 0x577e1180, 0xe92e5577, 0x6a194335, 0x6e964f51, 0x602707d7),
    'wear_tires': (0x94dd81f3, 0x16f1ee64, 0x312fcc96, 0x00fce4ab, 0xa61bd29c, 0x6147eac3),
    'wear_wheels': (0x94b4b4bc, 0xe04db9f2, 0x7984f91e, 0x1b4f4a9e, 0x8ee67f1f, 0xa32522b1),
    'wear_interior': (0x1296d630, 0x2b2c47f5, 0xfa5a1089, 0x4f3402e4, 0x49ca24e4, 0x853bb5c3),
}

# Each of these sets supplies an engine wear state. Both archive readings
# agree on all 15. The separate 00adcc14 parameter is not a state.
ENGINE = 'wear_engine'
ENGINE_PARENTS = frozenset((
    0x00718114, 0x12b5259b, 0x1f750bf8, 0x2ece664e, 0x8c558128,
    0x92562e3f, 0x92a619a9, 0xa2b945a5, 0xa3c6bbda, 0xb0cb4a13,
    0xb93ea520, 0xd1d0540c, 0xf21fd88f, 0xfc8278d1, 0xff17e6af,
))
_ENGINE_OWNERS = ENGINE_PARENTS.union(STATES[ENGINE])


def engine_conflict(before, after):
    # Reject a newly ambiguous binding, including a parent-only change.
    # Preserve preexisting unrelated words and allow a complete replacement.
    if ENGINE_PARENTS.isdisjoint(after):
        return False
    current = [w for w in after if w in _ENGINE_OWNERS]
    return len(current) > 1 and sorted(current) != sorted(w for w in before if w in _ENGINE_OWNERS)


MODELS = {
    0x00e83c17: (0x3bfb9b65, {'wear_engine': 0b111111}),  # hermes
    0x04ce68ac: (0xdb3d4815, {'wear_engine': 0b111111}),  # dominator
    0x08852855: (0x4251cf75, {'wear_engine': 0b111110}),  # baller2
    0x0a90ed5c: (0xac7440a2, {'wear_engine': 0b111110, 'wear_interior': 0b111110}),  # phantom3
    0x1044926f: (0xc26db349, {'wear_engine': 0b111111}),  # tempesta
    0x1677cbb9: (0xa0ee47f3, {'wear_engine': 0b111110}),  # granger3600lx
    0x16c43d15: (0x85bc19e2, {'wear_engine': 0b111110}),  # montagnexl
    0x17420102: (0xa4329ef5, {'wear_engine': 0b111110}),  # cliffhanger
    0x194c4397: (0x49a3d05b, {'wear_engine': 0b111110}),  # blast
    0x21eee87d: (0x975cd01f, {'wear_engine': 0b111110, 'wear_interior': 0b111110}),  # packer
    0x32b91ae8: (0x133b5da6, {'wear_engine': 0b111110, 'wear_interior': 0b111110}),  # biff
    0x35ed670b: (0xead13a83, {'wear_engine': 0b111110, 'wear_interior': 0b111110}),  # mule
    0x39d6779e: (0xef8a85cf, {'wear_tires': 0b111111, 'wear_wheels': 0b111110}),  # duster
    0x3adb9758: (0x40ede87f, {'wear_engine': 0b111111}),  # sugoi
    0x3dee5eda: (0xba7283e2, {'wear_engine': 0b111110}),  # blista2
    0x3f119114: (0x402c0938, {'wear_tires': 0b111110, 'wear_wheels': 0b111110}),  # jet
    0x443aefb6: (0xa3b70ce1, {'wear_engine': 0b111110, 'wear_interior': 0b111110}),  # voyager
    0x4b70d427: (0x687fb2cc, {'wear_engine': 0b111111}),  # nightblade2
    0x4c3fff49: (0xfc2b16e3, {'wear_engine': 0b111110}),  # deviant
    0x5a82f9ae: (0xd05ceb56, {'wear_engine': 0b111110, 'wear_interior': 0b111110}),  # hauler
    0x6882fa73: (0xa5e5bbfd, {'wear_engine': 0b111110}),  # enduro
    0x7836ce2f: (0x479f71ba, {'wear_engine': 0b111111}),  # futo
    0x8682a85c: (0xf21e9b9f, {'wear_tires': 0b111110, 'wear_wheels': 0b111110}),  # spreader
    0x8a6354b8: (0x59ef7961, {'wear_engine': 0b111110}),  # meritlx
    0x8a7c7ac3: (0xa67cfebe, {'wear_engine': 0b111110}),  # ragno
    0x8e08ec82: (0x0ac8da02, {'wear_truckbed': 0b010110}),  # wastelander
    0x91ca96ee: (0x7a81b84b, {'wear_engine': 0b111111}),  # neon
    0x9a5b1dcc: (0x2f0cab8f, {'wear_engine': 0b111110, 'wear_interior': 0b111110}),  # rubble
    0x9c669788: (0xf8b0521b, {'wear_engine': 0b111111}),  # double
    0xa4d99b7d: (0x06796a51, {'wear_engine': 0b111110}),  # raiden
    0xb2cf7250: (0x3c78c80f, {'wear_tires': 0b111110, 'wear_wheels': 0b111111}),  # nimbus
    0xb79c1bf5: (0x57c265a6, {'wear_tires': 0b111111, 'wear_wheels': 0b111110}),  # shamal
    0xd7278283: (0xeed7f4e3, {'wear_engine': 0b111111}),  # emperor
    0xe1b7c320: (0x9b6022cf, {'wear_engine': 0b111111}),  # montagne
    0xe2234987: (0xe02f6fe6, {'wear_engine': 0b111110}),  # dominatorclassic
    0xe43c11e5: (0x51051bf6, {'wear_engine': 0b111111}),  # fr36
    0xe8ee6ce3: (0x15f4283d, {'wear_engine': 0b111110}),  # allander
    0xfc878c91: (0xdce3d960, {'wear_engine': 0b111111}),  # sentinelclassic2
    0xfdaebf27: (0xda5c6966, {'wear_engine': 0b111110}),  # aleutian
}


def available(model, spec, words, children, slot_id):
    entry = MODELS.get(model)
    if not entry or entry[0] != spec:
        return {}
    import garagefactory as gf
    out = {}
    for slot, mask in entry[1].items():
        if slot == ENGINE and not ENGINE_PARENTS.isdisjoint(words):
            continue
        sh = slot_id(slot)
        if any(row['slot'] == sh or row['item'] in gf.ITEMS[slot] for row in children):
            continue
        saved = [w for w in words if w in gf.GROUPS[slot]]
        allowed = tuple(w for i, w in enumerate(STATES[slot]) if mask & (1 << i))
        if len(saved) != 1 or saved[0] not in allowed:
            continue
        previous = gf.OPTIONS.get(model, {}).get(slot, ())
        out[slot] = previous + tuple(w for w in allowed if w not in previous)
    return out


def describe(choices, labels, names):
    for slot, words in choices.items():
        labels[slot] = TITLES[slot]
        for word in words:
            names['%08x' % word] = 'State %d · %08x' % (STATES[slot].index(word), word)


# Bodywork and exhaust wear have kits that can own the same part.
# The code is stored in the part definition, not an editable numeric field.
BODY = 'fde34ad2'
EXHAUST = '082beb2b'
PART_LABELS = {BODY: 'Bodywork wear', EXHAUST: 'Exhaust wear'}
PART_NAMES = {
    0x1dfb7dd6: 'State 0 · 1dfb7dd6',
    0x9aa0f688: 'State 1 · 9aa0f688',
    0x477493a9: 'State 2 · 477493a9',
    0xc3598ea2: 'State 3 · c3598ea2',
    0x78ac1836: 'State 4 · 78ac1836',
    0x3e25131a: 'State 5 · 3e25131a',
    0x0baf33d1: 'State 0 · code 1 · 0baf33d1',
    0x6f2fdc35: 'State 1 · code 1 · 6f2fdc35',
    0xbcae4d03: 'State 2 · code 1 · bcae4d03',
    0x6ba50e80: 'State 3 · code 1 · 6ba50e80',
    0x95ff6334: 'State 3 · code 2 · 95ff6334',
    0x8832c79b: 'State 3 · code 4 · 8832c79b',
    0xdec53f71: 'State 3 · code 7 · dec53f71',
    0x1adba7cf: 'State 4 · code 1 · 1adba7cf',
    0xe82ac26a: 'State 4 · code 2 · e82ac26a',
    0xf416da62: 'State 4 · code 4 · f416da62',
    0xc69b18cd: 'State 4 · code 7 · c69b18cd',
    0x15a00281: 'State 5 · code 7 · 15a00281',
}
PARENTS = {
    BODY: frozenset((
        0x00718114, 0x12b5259b, 0x1f750bf8, 0x2ece664e, 0x92562e3f, 0xa2b945a5, 0xa3c6bbda,
        0xd1d0540c, 0xf21fd88f, 0xfc8278d1, 0xff17e6af,
    )),
    EXHAUST: frozenset((
        0x1f750bf8, 0x2ece664e, 0x92562e3f, 0xd1d0540c, 0xfc8278d1,
    )),
}
PARENT_IDS = {slot: tuple('%08x' % w for w in sorted(words)) for slot, words in PARENTS.items()}
PARENT_IDS[ENGINE] = tuple('%08x' % w for w in sorted(ENGINE_PARENTS))

# Per slot: expected child slot, allow a fixed stock item, previous list length, allowed words.
LINKED = {
    0x0bee388d: (0x2fd6b71d, {  # digger
        BODY: (0x4f726e51, False, 2, (
            0xbcae4d03, 0xc69b18cd, 0xf416da62,
        )),
    }),
    0x1779bdf3: (0x3c77d337, {  # yougaxl
        EXHAUST: (0x4626b04a, False, 0, (
            0x9aa0f688, 0x477493a9, 0xc3598ea2, 0x78ac1836,
        )),
        BODY: (0x1759fc08, True, 3, (
            0x8832c79b, 0xbcae4d03, 0xf416da62, 0x6f2fdc35,
        )),
    }),
    0x1b8165d3: (0x9d2de8c5, {  # jubilee
        EXHAUST: (0x02bc0a96, False, 2, (
            0x1dfb7dd6, 0x477493a9, 0x9aa0f688, 0xc3598ea2, 0x78ac1836,
        )),
        BODY: (0xd750c1e6, True, 2, (
            0x0baf33d1, 0xbcae4d03, 0x6f2fdc35,
        )),
    }),
    0x2954a08a: (0xb9befc06, {  # iota
        BODY: (0x28ea84e8, False, 2, (
            0xbcae4d03, 0xc69b18cd, 0x6f2fdc35, 0xdec53f71,
        )),
    }),
    0x32e37f93: (0xbea7203b, {  # airgator
        BODY: (0x9ac3d973, False, 4, (
            0x8832c79b, 0x95ff6334, 0xdec53f71, 0xf416da62, 0x6f2fdc35, 0xbcae4d03,
            0x6ba50e80,
        )),
    }),
    0x3d29cd2b: (0xc02e50ca, {  # youga2
        BODY: (0xd600e6c0, True, 1, (
            0x6f2fdc35, 0xbcae4d03, 0x6ba50e80, 0xdec53f71, 0xf416da62, 0xc69b18cd,
        )),
    }),
    0x44546439: (0xf210dc75, {  # bfinjection4
        EXHAUST: (0x39277134, False, 0, (
            0x9aa0f688, 0x477493a9, 0xc3598ea2, 0x78ac1836,
        )),
        BODY: (0x78d7318c, True, 2, (
            0xc69b18cd, 0xf416da62, 0x6f2fdc35, 0xdec53f71,
        )),
    }),
    0x47bbcf2e: (0xf5c0be39, {  # xls
        EXHAUST: (0x4fe09999, False, 0, (
            0x9aa0f688, 0x477493a9, 0xc3598ea2, 0x78ac1836,
        )),
    }),
    0x4c80eb0e: (0x5a9a0d44, {  # airbus
        EXHAUST: (0x2e665d79, False, 0, (
            0x9aa0f688, 0x477493a9, 0xc3598ea2, 0x78ac1836,
        )),
    }),
    0x4e4efe36: (0x6dafa7f1, {  # sfb1000
        EXHAUST: (0x59a6a544, False, 0, (
            0x1dfb7dd6, 0x9aa0f688, 0x477493a9, 0xc3598ea2, 0x78ac1836,
        )),
        BODY: (0x3a803d00, False, 0, (
            0x0baf33d1, 0x6f2fdc35,
        )),
    }),
    0x56cdee7d: (0xab64413b, {  # vstr
        EXHAUST: (0x3e42a77e, False, 0, (
            0x1dfb7dd6, 0x9aa0f688, 0x477493a9, 0xc3598ea2, 0x78ac1836,
        )),
        BODY: (0x46dee90d, True, 0, (
            0x0baf33d1, 0x6f2fdc35,
        )),
    }),
    0x59b35f0c: (0x3bc85b48, {  # transgressor
        EXHAUST: (0x7bc1b7d1, False, 4, (
            0x1dfb7dd6, 0x477493a9, 0x78ac1836, 0xc3598ea2, 0x9aa0f688,
        )),
        BODY: (0x1680615a, False, 5, (
            0x0baf33d1, 0x15a00281, 0xbcae4d03, 0xc69b18cd, 0xdec53f71, 0x6f2fdc35,
        )),
    }),
    0x6f946279: (0xf18832d3, {  # yosemite
        EXHAUST: (0xa86f1896, False, 0, (
            0x9aa0f688, 0x477493a9, 0xc3598ea2, 0x78ac1836,
        )),
        BODY: (0xa7b5fa62, True, 0, (
            0x6f2fdc35, 0xbcae4d03, 0x8832c79b, 0xdec53f71,
        )),
    }),
    0x7a61b330: (0x52bd63a8, {  # benson
        BODY: (0xa4c8bf1e, False, 7, (
            0x1adba7cf, 0x6ba50e80, 0x8832c79b, 0x95ff6334, 0xbcae4d03, 0xe82ac26a,
            0xf416da62, 0x6f2fdc35, 0xdec53f71,
        )),
    }),
    0x7c034b63: (0x61803094, {  # metromule
        BODY: (0x295d51dc, False, 1, (
            0xdec53f71, 0x6f2fdc35, 0xbcae4d03,
        )),
    }),
    0x81e38f7f: (0xa551afd8, {  # avarus
        EXHAUST: (0x98fad565, False, 0, (
            0x1dfb7dd6, 0x9aa0f688, 0x477493a9, 0xc3598ea2, 0x78ac1836,
        )),
        BODY: (0xc0bb250f, False, 0, (
            0x0baf33d1, 0x6f2fdc35,
        )),
    }),
    0x898eccea: (0x6f5c8f46, {  # boxville
        BODY: (0x25a7c142, True, 1, (
            0xc69b18cd, 0x0baf33d1, 0x6f2fdc35, 0xbcae4d03, 0x6ba50e80, 0x95ff6334,
            0x8832c79b, 0xdec53f71, 0x1adba7cf, 0xe82ac26a,
        )),
    }),
    0x8ef5e388: (0x1879e851, {  # yosemite1500
        EXHAUST: (0x2f6ec0ec, False, 0, (
            0x9aa0f688, 0x477493a9, 0xc3598ea2, 0x78ac1836,
        )),
    }),
    0x9c46d824: (0xe63a8533, {  # mb210
        BODY: (0xa92e643f, False, 1, (
            0xc69b18cd, 0x6f2fdc35, 0xbcae4d03,
        )),
    }),
    0xa09e15fd: (0x5d157ebd, {  # valkyrie
        BODY: (0x4694b758, False, 2, (
            0x8832c79b, 0x95ff6334, 0xdec53f71,
        )),
    }),
    0xb12314e0: (0xfc6a76cb, {  # towtruck
        EXHAUST: (0x02ae7fdd, False, 0, (
            0x9aa0f688, 0x477493a9, 0xc3598ea2, 0x78ac1836,
        )),
        BODY: (0x794e36ac, False, 3, (
            0x6ba50e80, 0xbcae4d03, 0xc69b18cd, 0x6f2fdc35, 0x95ff6334,
        )),
    }),
    0xb802dd46: (0xccd99228, {  # rebel
        EXHAUST: (0x5b3ccb76, False, 4, (
            0x1dfb7dd6, 0x78ac1836, 0x9aa0f688, 0xc3598ea2, 0x477493a9,
        )),
        BODY: (0xe2fcd983, True, 10, (
            0x0baf33d1, 0x15a00281, 0x1adba7cf, 0x6ba50e80, 0x6f2fdc35, 0x8832c79b,
            0x95ff6334, 0xc69b18cd, 0xdec53f71, 0xe82ac26a, 0xbcae4d03,
        )),
    }),
    0xd3be5f0c: (0x05565162, {  # penumbraff
        EXHAUST: (0x9b51f327, False, 3, (
            0x1dfb7dd6, 0x78ac1836, 0x9aa0f688, 0x477493a9, 0xc3598ea2,
        )),
        BODY: (0xab7556be, True, 3, (
            0x0baf33d1, 0x6f2fdc35, 0xc69b18cd, 0xbcae4d03,
        )),
    }),
    0xdcbe2e3f: (0xd56e84b5, {  # woodland
        EXHAUST: (0x64a4d315, False, 2, (
            0x9aa0f688, 0xc3598ea2, 0x477493a9, 0x78ac1836,
        )),
        BODY: (0x296b9a50, True, 4, (
            0x6ba50e80, 0x6f2fdc35, 0xdec53f71, 0xe82ac26a, 0xbcae4d03,
        )),
    }),
    0xddc0337e: (0xf4e594de, {  # sandking_4dr
        EXHAUST: (0xffeff8e9, False, 2, (
            0x477493a9, 0xc3598ea2, 0x9aa0f688, 0x78ac1836,
        )),
        BODY: (0x27c3df77, True, 3, (
            0x0baf33d1, 0xbcae4d03, 0xdec53f71, 0x6f2fdc35,
        )),
    }),
    0xde05fb87: (0xbee6131d, {  # zombieb
        EXHAUST: (0x55a797fa, False, 0, (
            0x1dfb7dd6, 0x9aa0f688, 0x477493a9, 0xc3598ea2, 0x78ac1836,
        )),
        BODY: (0xd2545b1b, False, 0, (
            0x0baf33d1, 0x6f2fdc35, 0xdec53f71,
        )),
    }),
    0xe550775b: (0xb54987a2, {  # paragon
        EXHAUST: (0x2dc0e034, False, 2, (
            0x1dfb7dd6, 0x477493a9, 0x9aa0f688, 0xc3598ea2, 0x78ac1836,
        )),
        BODY: (0x679ae9b9, True, 2, (
            0x0baf33d1, 0xbcae4d03, 0x6f2fdc35,
        )),
    }),
    0xe5ba6858: (0x03127ce8, {  # blazer4
        EXHAUST: (0xadb088be, False, 0, (
            0x9aa0f688, 0x477493a9, 0xc3598ea2, 0x78ac1836,
        )),
        BODY: (0x0ba0257d, False, 3, (
            0x95ff6334, 0xc69b18cd, 0xdec53f71, 0x6f2fdc35, 0xbcae4d03,
        )),
    }),
}


def _inventory_ok(slot, slot_id, fixed, children, nested):
    import garagefactory as gf
    rows = [r for r in children if r['slot'] == slot_id or r['item'] in gf.ITEMS[slot]
            or r['item'] in gf.GROUPS[slot]]
    if not rows:
        return True
    # Some stock records always have the same unequipped item across
    # different bodywork states. Never create it, remove it or edit it.
    if not fixed or slot != BODY or len(rows) != 1:
        return False
    row = rows[0]
    return (row['slot'] == slot_id and row['item'] == 0x7521f812 and row['list'] == 1
            and row['qty'] == 1 and not row['eq'] and not nested.get(row['guid']))


def part_lists(model, spec, words, children, nested):
    import garagefactory as gf
    entry = LINKED.get(model)
    if not entry or entry[0] != spec:
        return {}
    out = {}
    for slot, (slot_id, fixed, _, allowed) in entry[1].items():
        if not PARENTS[slot].isdisjoint(words) or not _inventory_ok(slot, slot_id, fixed, children, nested):
            continue
        saved = [w for w in words if w in gf.GROUPS[slot]]
        if len(saved) == 1 and saved[0] in allowed:
            out[slot] = allowed
    return out


def affected(model, put):
    entry = LINKED.get(model)
    if not entry:
        return []
    import garagefactory as gf
    # Check unlisted wear words too. Otherwise the new state can hide the
    # picker and prevent reversal. Keep the existing factory path for old choices.
    return [slot for slot, (_, _, old, options) in entry[1].items()
            if any(w in gf.GROUPS[slot] and w not in options[:old] for w in put)]


def valid(slots, original, put, changed, items):
    import garagefactory as gf
    for slot in slots:
        selected = [w for w in put if w in gf.GROUPS[slot]]
        if (len(selected) != 1 or selected[0] not in original.get(slot, ())
                or not PARENTS[slot].isdisjoint(changed)
                or not gf.ITEMS[slot].isdisjoint(items) or not gf.GROUPS[slot].isdisjoint(items)
                or [w for w in changed if w in gf.GROUPS[slot]] != selected):
            return False
    return True
