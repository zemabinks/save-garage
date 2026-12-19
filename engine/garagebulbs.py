"""Experimental headlight layouts on base records without an HQ model.

The three lists match existing Studio bulb groups. Names and swatches
are menu references. Only change the part word, never an inventory item.
"""

SLOT = 'dba01671'

# Models with the exact base specification and one unambiguous layout.
MODELS = {
    0x0a90ed5c: (0xac7440a2, 0x481882cc),  # phantom3
    0x2954a08a: (0xb9befc06, 0xa5ee7919),  # iota
    0x2ea68690: (0x44a336bf, 0x366949d9),  # rhino
    0x375e35b9: (0xebfd24d5, 0xa5ee7919),  # furrowtc2350
    0x44623884: (0x01e9ad4f, 0x366949d9),  # caddy
    0x45990315: (0xe1e5b6cf, 0x366949d9),  # ridgway
    0x45d56ada: (0xdcf24943, 0xa5ee7919),  # ambulance
    0x4c80eb0e: (0x5a9a0d44, 0x481882cc),  # airbus
    0x59b35f0c: (0x3bc85b48, 0xa5ee7919),  # transgressor
    0x5a82f9ae: (0xd05ceb56, 0x481882cc),  # hauler
    0x5dbbf4ba: (0xce786f19, 0x481882cc),  # telehandler
    0x65bca221: (0xe61037dc, 0xa5ee7919),  # firetruk2
    0x70cb15b3: (0x019b0403, 0x481882cc),  # guardiantx2
    0x744ca80d: (0x9f7edb61, 0x481882cc),  # taco
    0x84718d34: (0x7018b2c7, 0x481882cc),  # coach
    0x9c46d824: (0xe63a8533, 0x481882cc),  # mb210
    0xa5be6c3c: (0xe8690b0a, 0x366949d9),  # bison4
    0xbe819c63: (0x7ad0649c, 0x481882cc),  # rentalbus
    0xcd935ef9: (0x22a64c84, 0x366949d9),  # ripley
    0xf57463bb: (0xa5f3f945, 0x481882cc),  # bus2
}

LAYOUTS = {
    0x366949d9: {
        0x056465f6: ('Warm Halogen bulbs', 'ffc57a'),
        0x199b2c24: ('Cyan LEDs', '00e5ff'),
        0x1c3a23d8: ('White Halogen bulbs', 'fff0dc'),
        0x330f127e: ('Cool White LEDs', 'd6e6ff'),
        0x49275060: ('Hot Pink LEDs', 'ff2d95'),
        0x4d3b95be: ('Halogen bulbs', 'ffd9a3'),
        0x5272e097: ('Green LEDs', '22ff44'),
        0x54132d00: ('Yellow LEDs', 'ffee00'),
        0x7e8bbc28: ('Gold LEDs', 'ffc21a'),
        0x9cce7afb: ('Red LEDs', 'ff1a1a'),
        0x9eeca83e: ('Mint LEDs', '7dffc0'),
        0xacfaa807: ('White LEDs', 'ffffff'),
        0xb7edbe6b: ('Blue LEDs', '1846ff'),
        0xe507fe49: ('Orange LEDs', 'ff7a00'),
        0xe9217720: ('Purple LEDs', 'a020ff'),
    },
    0x481882cc: {
        0x1492985c: ('Cool White LEDs', 'd6e6ff'),
        0x2902bec4: ('Gold LEDs', 'ffc21a'),
        0x3762cb7c: ('Halogen bulbs', 'ffd9a3'),
        0x3da870d0: ('Yellow LEDs', 'ffee00'),
        0x3de436c2: ('Orange LEDs', 'ff7a00'),
        0x4d158a02: ('White Halogen bulbs', 'fff0dc'),
        0x59c886bd: ('White LEDs', 'ffffff'),
        0x74ca107e: ('Mint LEDs', '7dffc0'),
        0x887c1697: ('Cyan LEDs', '00e5ff'),
        0xa08e90a2: ('Warm Halogen bulbs', 'ffc57a'),
        0xaa305136: ('Red LEDs', 'ff1a1a'),
        0xe7e43552: ('Blue LEDs', '1846ff'),
        0xf02428a8: ('Green LEDs', '22ff44'),
        0xf1645433: ('Hot Pink LEDs', 'ff2d95'),
        0xf6f5e255: ('Purple LEDs', 'a020ff'),
    },
    0xa5ee7919: {
        0x19faac8c: ('Cyan LEDs', '00e5ff'),
        0x386bc994: ('White Halogen bulbs', 'fff0dc'),
        0x42a51ce2: ('Gold LEDs', 'ffc21a'),
        0x4d881682: ('Green LEDs', '22ff44'),
        0x5e35a255: ('Cool White LEDs', 'd6e6ff'),
        0x61c69e85: ('Halogen bulbs', 'ffd9a3'),
        0x62813987: ('Yellow LEDs', 'ffee00'),
        0x78cee3f7: ('Orange LEDs', 'ff7a00'),
        0x83317f40: ('Mint LEDs', '7dffc0'),
        0xbc222935: ('Red LEDs', 'ff1a1a'),
        0xe5cdbee9: ('Warm Halogen bulbs', 'ffc57a'),
        0xf07367d0: ('White LEDs', 'ffffff'),
        0xf8ad47d5: ('Blue LEDs', '1846ff'),
        0xf8c0dd73: ('Hot Pink LEDs', 'ff2d95'),
        0xfc54ef62: ('Purple LEDs', 'a020ff'),
    },
}


def available(model, spec, words, children):
    layout = MODELS.get(model)
    if not layout or layout[0] != spec:
        return None
    import garagefactory as gf
    if any(row['item'] in gf.ITEMS[SLOT] for row in children):
        return None
    options = LAYOUTS[layout[1]]
    saved = [w for w in words if w in gf.GROUPS[SLOT]]
    if len(saved) > 1 or (saved and saved[0] not in options):
        return None
    return {'names': {'%08x' % w: label for w, (label, _) in options.items()},
            'colors': {'%08x' % w: rgb for w, (_, rgb) in options.items()}}
