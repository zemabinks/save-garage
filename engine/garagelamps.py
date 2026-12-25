"""Experimental tint groups specific to parked base records.

The three lists share colour references. Each uses its own target and no
inventory item. Removal means no word. Preserve explicit none words and
disputed colours already present in a save by leaving that slot alone.
"""

LABELS = {
    'indicator_tint_front': 'Front indicator tint',
    'indicator_tint_rear': 'Rear indicator tint',
    'light_tint_rear': 'Tail light tint',
}

PARTS = {
    'indicator_tint_front': {
        0x8e58abd0: 'Black 10%',
        0x7231f5b3: 'Black 30%',
        0x4da807bc: 'Black 50%',
        0x7023e483: 'Black 70%',
        0x8e3122cd: 'Black 90%',
        0x6b67bfce: 'Blue',
        0x9be0fd10: 'Cyan',
        0x587d2bd8: 'Green',
        0xfd418471: 'Orange',
        0x619d791b: 'Pink',
        0xa541695b: 'Red',
        0x8e3a7586: 'Yellow',
        0x6ca41845: 'Purple',
    },
    'indicator_tint_rear': {
        0x6f0c1df1: 'Black 10%',
        0x5bac716a: 'Black 30%',
        0x68260ba5: 'Black 50%',
        0xabef5466: 'Black 70%',
        0xd191a1ee: 'Black 90%',
        0x59803541: 'Cyan',
        0x4d64a41c: 'Green',
        0xad04da35: 'Orange',
        0x990dafd3: 'Pink',
        0xc3b5e57d: 'Red',
        0x9ece0de0: 'Yellow',
        0x0efa82fc: 'Purple',
    },
    'light_tint_rear': {
        0x46439b70: 'Black 10%',
        0x24de9186: 'Black 30%',
        0x174ff8a9: 'Black 50%',
        0x758f0146: 'Black 70%',
        0xee04746f: 'Black 90%',
        0xaced1616: 'Cyan',
        0x9ee476b4: 'Green',
        0x3da95474: 'Orange',
        0x85d43c26: 'Pink',
        0x6d956233: 'Red',
        0xc92ebbd3: 'Yellow',
        0x50bee929: 'Purple',
    },
}

PRESERVE = {
    'indicator_tint_front': (0x606434c7,),
    'indicator_tint_rear': (0x6ddd22dd, 0x9eb4c60d,),
    'light_tint_rear': (0xef849027, 0x33003d0a,),
}

# Model and exact base specification. Bits select the slots in LABELS order.
MODELS = {
    0x02e19879: (0x1f1fc479, 7),  # tiptruck
    0x0535315e: (0xc37c2860, 1),  # pulsebike
    0x07f1287f: (0xe0a663d5, 3),  # muckspreader
    0x0a90ed5c: (0xac7440a2, 7),  # phantom3
    0x1644d1b5: (0x2ee05e8a, 3),  # trailerboats1
    0x194ee929: (0x4e546d09, 3),  # traincar2
    0x21eee87d: (0x975cd01f, 7),  # packer
    0x2954a08a: (0xb9befc06, 7),  # iota
    0x2a72beab: (0xf2ca45bb, 3),  # trailersmall
    0x32b91ae8: (0x133b5da6, 7),  # biff
    0x35ed670b: (0xead13a83, 7),  # mule
    0x36e13b7a: (0xa64ecffe, 1),  # trailerwyman
    0x375e35b9: (0xebfd24d5, 3),  # furrowtc2350
    0x3c8e7b9d: (0x9c6d8c2d, 3),  # train
    0x3cc7f596: (0xb70847d1, 3),  # graintrailer
    0x3d8bfbdc: (0x7112730e, 3),  # trailerbox
    0x42cb66d8: (0x7c8a272c, 3),  # metrotrain2
    0x443aefb6: (0xa3b70ce1, 7),  # voyager
    0x44623884: (0x01e9ad4f, 1),  # caddy
    0x45d56ada: (0xdcf24943, 7),  # ambulance
    0x4c80eb0e: (0x5a9a0d44, 7),  # airbus
    0x59b35f0c: (0x3bc85b48, 7),  # transgressor
    0x5a82f9ae: (0xd05ceb56, 7),  # hauler
    0x5a9ec131: (0x96948428, 7),  # brigade
    0x5dbbf4ba: (0xce786f19, 6),  # telehandler
    0x65770e12: (0x73539166, 3),  # trailerjetfuel
    0x65bca221: (0xe61037dc, 7),  # firetruk2
    0x6827cf72: (0xde7b4163, 7),  # stockade
    0x7074f39d: (0x94ba1172, 5),  # bulldozer
    0x70cb15b3: (0x019b0403, 3),  # guardiantx2
    0x744ca80d: (0x9f7edb61, 7),  # taco
    0x77f52591: (0xcd08ccee, 7),  # golfcarthotrod
    0x7a61b330: (0x52bd63a8, 7),  # benson
    0x7e84a23f: (0x04656996, 3),  # trailerboats5
    0x809683a6: (0x440812c4, 3),  # trailerfood
    0x812a4f6f: (0x199d21e6, 3),  # traileradvert
    0x9a5b1dcc: (0x2f0cab8f, 7),  # rubble
    0x9c46d824: (0xe63a8533, 7),  # mb210
    0xa5be6c3c: (0xe8690b0a, 7),  # bison4
    0xa85f3a53: (0xfb299d0f, 3),  # trailergenerator
    0xb12314e0: (0xfc6a76cb, 7),  # towtruck
    0xb44e0dd1: (0x07c071f3, 3),  # trailerboats2
    0xb822a1aa: (0xdf4cd0f8, 7),  # riot
    0xbe819c63: (0x7ad0649c, 7),  # rentalbus
    0xc05db7e1: (0x8bda8d6e, 3),  # trailertip
    0xc2974024: (0xb80caac0, 4),  # seashark
    0xc4a0e84a: (0xbd8d7d0c, 3),  # trailersmoker
    0xc69dd688: (0x18c04aef, 3),  # trailercar
    0xcaeaccef: (0x1b9137c9, 3),  # trailerfuel
    0xcd935ef9: (0x22a64c84, 7),  # ripley
    0xd09e6bcd: (0xb24c4aa7, 7),  # ambulance2
    0xd0cac6ca: (0x5ba8ed10, 3),  # trailerboats4
    0xd1abb666: (0x96ebb49b, 3),  # freighttrailer
    0xd80f4a44: (0xd62c3613, 7),  # patriot3
    0xd9484c05: (0x063c948d, 3),  # trailermotorbike
    0xdff0594c: (0x2df9b0aa, 3),  # caddy2
    0xe1ffe934: (0xc9e8bfc7, 3),  # trailerboats3
    0xe36b87a2: (0xbca08d5a, 4),  # sedna
    0xe5ba6858: (0x03127ce8, 5),  # blazer4
    0xe82ae656: (0xf820bb4e, 3),  # baletrailer
    0xea794ba2: (0x92037f3c, 3),  # trailerlivestock
}


def available(model, spec, words):
    entry = MODELS.get(model)
    if not entry or entry[0] != spec:
        return {}
    result = {}
    for index, slot in enumerate(LABELS):
        if not entry[1] & (1 << index) or any(w in PRESERVE[slot] for w in words):
            continue
        present = [w for w in words if w in PARTS[slot]]
        if len(present) <= 1:
            result[slot] = present
    return result
