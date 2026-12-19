"""Experimental body shell finishes for parked base records.

The common material references match named shop finishes on other
panels. No shop row or 3D effect is inferred for the shell. Preserve
the exact factory ID even though its paint source varies by build.
"""

SLOT = '07fd5385'
NAMES = {
    0x218276aa: 'Twill Weave Gloss Carbon',
    0x653efe01: 'Twill Weave Matte Carbon',
    0x68ced083: 'Large Plain Gloss Carbon',
    0x86dc1a2a: 'Factory body finish · Paint source varies',
    0x97726f71: 'Forged Dry Carbon',
    0xc26a6f42: 'Plain Dry Carbon',
    0xe3a17071: 'Large Forged Gloss Carbon',
}

WORDS = frozenset((
    0x0dd72e7e, 0x218276aa, 0x653efe01, 0x65b50032, 0x68ced083, 0x86dc1a2a,
    0x8b6df1c8, 0x917f56ee, 0x93e5be6f, 0x97726f71, 0xc26a6f42, 0xe3a17071,
    0xf1366edd, 0xfcb33bd8,
))

ITEMS = frozenset((
    0x20e3cf4a, 0x2f7d0614, 0x381d966a, 0x524e7660, 0x5fe6b6c3, 0x6203dfbf,
    0x69051115, 0xa5c5b401, 0xb90fef2e, 0xd5bad46c, 0xd64a0b99, 0xe0f78cdb,
    0xf86168f7,
))

_CHOICES_0 = (0x86dc1a2a, 0x218276aa, 0x653efe01, 0x68ced083, 0x97726f71, 0xc26a6f42, 0xe3a17071)
_CHOICES_1 = (0x86dc1a2a, 0x218276aa, 0x68ced083, 0x97726f71, 0xc26a6f42, 0xe3a17071)

_PARENTS_0 = ()
_PARENTS_1 = (0x0d53d7d9, 0x1e79fa25, 0x3d2497a9)
_PARENTS_2 = (0x128805f4, 0x2b4797c0, 0x33dcd1d4, 0x735f7708, 0x8e156d2e, 0x90ef82bd, 0xccfdf0b1, 0xd0b18de2)
_PARENTS_3 = (0x128805f4, 0x33dcd1d4, 0x735f7708, 0x7ae646d0, 0x8e156d2e, 0x90ef82bd)
_PARENTS_4 = (0x128805f4, 0x33dcd1d4, 0x735f7708, 0x8e156d2e, 0x90ef82bd, 0xccfdf0b1, 0xd0b18de2)
_PARENTS_5 = (0x33dcd1d4, 0x735f7708, 0x7ae646d0, 0x8e156d2e)
_PARENTS_6 = (0x33dcd1d4, 0x735f7708, 0x8e156d2e, 0xccfdf0b1, 0xd0b18de2)

# Model, exact specification, permitted finishes and conflicting kit words.
MODELS = {
    0x00e83c17: (0x3bfb9b65, _CHOICES_1, _PARENTS_6),  # hermes
    0x02e19879: (0x1f1fc479, _CHOICES_0, _PARENTS_1),  # tiptruck
    0x0443b4f4: (0x6b1ab283, _CHOICES_1, _PARENTS_6),  # declasse500
    0x04ce68ac: (0xdb3d4815, _CHOICES_1, _PARENTS_5),  # dominator
    0x067bc037: (0xd2e1ac06, _CHOICES_1, _PARENTS_5),  # coquette
    0x070da056: (0x3a143495, _CHOICES_1, _PARENTS_6),  # wymankitcar
    0x08852855: (0x4251cf75, _CHOICES_1, _PARENTS_5),  # baller2
    0x0a90ed5c: (0xac7440a2, _CHOICES_0, _PARENTS_1),  # phantom3
    0x0b6cd7a4: (0x461cbf3a, _CHOICES_1, _PARENTS_5),  # bandito
    0x0bba2261: (0x6e011784, _CHOICES_1, _PARENTS_5),  # elegy
    0x0d4e5f4d: (0xb3e40f8e, _CHOICES_1, _PARENTS_5),  # cheetah2
    0x1004eda4: (0xaaccf875, _CHOICES_1, _PARENTS_6),  # tulip2
    0x1044926f: (0xc26db349, _CHOICES_1, _PARENTS_5),  # tempesta
    0x11598105: (0xe76ba609, _CHOICES_0, _PARENTS_0),  # trotter
    0x12516aec: (0x43ce200c, _CHOICES_0, _PARENTS_1),  # swamp
    0x14d69010: (0xd38d6a75, _CHOICES_1, _PARENTS_6),  # chino
    0x16186345: (0x77dfbfbb, _CHOICES_1, _PARENTS_5),  # chavosxs
    0x1635c007: (0x65c7ab7d, _CHOICES_1, _PARENTS_5),  # vigero3
    0x1677cbb9: (0xa0ee47f3, _CHOICES_1, _PARENTS_5),  # granger3600lx
    0x16c43d15: (0x85bc19e2, _CHOICES_1, _PARENTS_6),  # montagnexl
    0x1779bdf3: (0x3c77d337, _CHOICES_1, _PARENTS_6),  # yougaxl
    0x17b17bf8: (0xb15d46ff, _CHOICES_1, _PARENTS_5),  # bison1800
    0x185e2ff3: (0x6646a552, _CHOICES_1, _PARENTS_6),  # outlaw
    0x194c4397: (0x49a3d05b, _CHOICES_1, _PARENTS_6),  # blast
    0x196f9418: (0xdf7c237d, _CHOICES_1, _PARENTS_5),  # dominator7
    0x1b8165d3: (0x9d2de8c5, _CHOICES_1, _PARENTS_5),  # jubilee
    0x20fe4623: (0x848904dd, _CHOICES_1, _PARENTS_5),  # pmp700
    0x2189d250: (0xcf29880c, _CHOICES_0, _PARENTS_0),  # apc
    0x21eee87d: (0x975cd01f, _CHOICES_0, _PARENTS_1),  # packer
    0x23ca25f2: (0x530421ba, _CHOICES_1, _PARENTS_6),  # hustler
    0x258c9364: (0x6c614006, _CHOICES_1, _PARENTS_5),  # astron
    0x28b67aca: (0xf7a3be22, _CHOICES_1, _PARENTS_6),  # contender
    0x28eab80f: (0xe9d20904, _CHOICES_1, _PARENTS_5),  # drafter
    0x2954a08a: (0xb9befc06, _CHOICES_0, _PARENTS_0),  # iota
    0x2a083060: (0xad5a6d73, _CHOICES_1, _PARENTS_5),  # lasso
    0x2b7f9de3: (0xb814b51a, _CHOICES_1, _PARENTS_6),  # slamvan
    0x2bd3b846: (0xee81c4d4, _CHOICES_1, _PARENTS_6),  # stanier55
    0x32b91ae8: (0x133b5da6, _CHOICES_0, _PARENTS_1),  # biff
    0x32f45821: (0x4c335cee, _CHOICES_1, _PARENTS_5),  # arcturus
    0x33f2dea5: (0x4f76927a, _CHOICES_1, _PARENTS_5),  # stanierg2
    0x34cfa6fa: (0x0bed5956, _CHOICES_1, _PARENTS_5),  # schutzen
    0x34dd8aa1: (0x72e4da3a, _CHOICES_1, _PARENTS_5),  # intruder
    0x35ed670b: (0xead13a83, _CHOICES_0, _PARENTS_1),  # mule
    0x36848602: (0x8b26be7a, _CHOICES_1, _PARENTS_5),  # mesa
    0x36f2d2cf: (0xe61a7eeb, _CHOICES_1, _PARENTS_5),  # buffalo6
    0x375e35b9: (0xebfd24d5, _CHOICES_0, _PARENTS_0),  # furrowtc2350
    0x3944d5a0: (0x96d69ed9, _CHOICES_1, _PARENTS_5),  # furia
    0x39da2754: (0xe9ac8678, _CHOICES_1, _PARENTS_5),  # sultan
    0x39dd8bb8: (0x64c6564f, _CHOICES_1, _PARENTS_5),  # reclaimer
    0x3a196cea: (0xf8dcc31a, _CHOICES_1, _PARENTS_5),  # feroci
    0x3adb9758: (0x40ede87f, _CHOICES_1, _PARENTS_5),  # sugoi
    0x3c4e2113: (0xeec3d166, _CHOICES_1, _PARENTS_6),  # coquette2
    0x3d29cd2b: (0xc02e50ca, _CHOICES_1, _PARENTS_6),  # youga2
    0x3dee5eda: (0xba7283e2, _CHOICES_1, _PARENTS_5),  # blista2
    0x3e3d1f59: (0xab03ad79, _CHOICES_1, _PARENTS_5),  # thrax
    0x3e5dc117: (0xd89f9432, _CHOICES_0, _PARENTS_0),  # moocher
    0x3fc5d440: (0x639f1836, _CHOICES_1, _PARENTS_6),  # bobcatxl
    0x440851d8: (0xcedc489e, _CHOICES_1, _PARENTS_5),  # comet7
    0x443aefb6: (0xa3b70ce1, _CHOICES_1, _PARENTS_6),  # voyager
    0x44546439: (0xf210dc75, _CHOICES_1, _PARENTS_6),  # bfinjection4
    0x44623884: (0x01e9ad4f, _CHOICES_1, _PARENTS_5),  # caddy
    0x4543b74d: (0x36e32c08, _CHOICES_1, _PARENTS_6),  # rumpo
    0x457926d1: (0x158e65dc, _CHOICES_1, _PARENTS_6),  # riataclassic
    0x45990315: (0xe1e5b6cf, _CHOICES_0, _PARENTS_0),  # ridgway
    0x45d56ada: (0xdcf24943, _CHOICES_0, _PARENTS_1),  # ambulance
    0x462fe277: (0xff991709, _CHOICES_1, _PARENTS_5),  # dubsta
    0x47bbcf2e: (0xf5c0be39, _CHOICES_1, _PARENTS_5),  # xls
    0x49863e9c: (0x808dfe01, _CHOICES_1, _PARENTS_5),  # marshall
    0x4c3fff49: (0xfc2b16e3, _CHOICES_1, _PARENTS_6),  # deviant
    0x4c80eb0e: (0x5a9a0d44, _CHOICES_1, _PARENTS_5),  # airbus
    0x4dc079d7: (0x4348f11d, _CHOICES_1, _PARENTS_5),  # growler
    0x4e393796: (0x6db2ec88, _CHOICES_1, _PARENTS_5),  # montagnepu
    0x4ee74355: (0xfc517acc, _CHOICES_1, _PARENTS_5),  # emerus
    0x50a8bee2: (0x3d2e9d56, _CHOICES_1, _PARENTS_6),  # bison3800
    0x5255a737: (0xc337205a, _CHOICES_1, _PARENTS_5),  # sandkingxt
    0x52db01e0: (0x2fc06315, _CHOICES_1, _PARENTS_6),  # rancher
    0x56cdee7d: (0xab64413b, _CHOICES_1, _PARENTS_5),  # vstr
    0x56d42971: (0xdc89211e, _CHOICES_1, _PARENTS_6),  # tulip
    0x57a536c6: (0xa547b790, _CHOICES_1, _PARENTS_5),  # lowline
    0x59b35f0c: (0x3bc85b48, _CHOICES_1, _PARENTS_6),  # transgressor
    0x59e0fbf3: (0x6999de87, _CHOICES_1, _PARENTS_6),  # picador
    0x5a82f9ae: (0xd05ceb56, _CHOICES_0, _PARENTS_1),  # hauler
    0x5a9ec131: (0x96948428, _CHOICES_0, _PARENTS_1),  # brigade
    0x5d0aac8f: (0x1c765f87, _CHOICES_0, _PARENTS_0),  # airtug
    0x5f1cde43: (0x13a6a6c9, _CHOICES_1, _PARENTS_5),  # spritz
    0x615872f5: (0x73b160ea, _CHOICES_1, _PARENTS_6),  # parkland
    0x62d848c4: (0x6ed471ce, _CHOICES_1, _PARENTS_6),  # walton
    0x63171d46: (0xfa774d41, _CHOICES_0, _PARENTS_0),  # mambagt
    0x65bca221: (0xe61037dc, _CHOICES_0, _PARENTS_1),  # firetruk2
    0x6827cf72: (0xde7b4163, _CHOICES_0, _PARENTS_1),  # stockade
    0x68a5d1ef: (0x8e053943, _CHOICES_1, _PARENTS_5),  # cypher
    0x6f946279: (0xf18832d3, _CHOICES_1, _PARENTS_6),  # yosemite
    0x7074f39d: (0x94ba1172, _CHOICES_1, _PARENTS_5),  # bulldozer
    0x70cb15b3: (0x019b0403, _CHOICES_0, _PARENTS_1),  # guardiantx2
    0x734c5e50: (0x90680c90, _CHOICES_1, _PARENTS_5),  # gauntlet4
    0x737daec2: (0xba066f3c, _CHOICES_1, _PARENTS_5),  # willard
    0x744ca80d: (0x9f7edb61, _CHOICES_0, _PARENTS_1),  # taco
    0x77f52591: (0xcd08ccee, _CHOICES_1, _PARENTS_3),  # golfcarthotrod
    0x7836ce2f: (0x479f71ba, _CHOICES_1, _PARENTS_5),  # futo
    0x78529595: (0x8d3f20dc, _CHOICES_1, _PARENTS_5),  # vitello
    0x7a61b330: (0x52bd63a8, _CHOICES_0, _PARENTS_1),  # benson
    0x7b8ab45f: (0xfe19f982, _CHOICES_1, _PARENTS_5),  # carbonizzare
    0x7eaac5f4: (0xecf8e48b, _CHOICES_1, _PARENTS_5),  # grouse
    0x81634188: (0x15727d8e, _CHOICES_1, _PARENTS_6),  # manana
    0x817afaad: (0x1ca09797, _CHOICES_1, _PARENTS_6),  # gauntlet5
    0x831a21d5: (0x1e2d526f, _CHOICES_1, _PARENTS_5),  # phoenix
    0x843b73de: (0x7a8d79eb, _CHOICES_0, _PARENTS_0),  # tractor2
    0x84718d34: (0x7018b2c7, _CHOICES_0, _PARENTS_0),  # coach
    0x875550ce: (0x68136a63, _CHOICES_1, _PARENTS_5),  # shuttle
    0x8777ee43: (0xbcb17d6c, _CHOICES_1, _PARENTS_5),  # akane
    0x898eccea: (0x6f5c8f46, _CHOICES_1, _PARENTS_6),  # boxville
    0x8a6354b8: (0x59ef7961, _CHOICES_1, _PARENTS_5),  # meritlx
    0x8cf5cae1: (0x69a659de, _CHOICES_1, _PARENTS_5),  # windsor2
    0x8e08ec82: (0x0ac8da02, _CHOICES_0, _PARENTS_0),  # wastelander
    0x8ef5e388: (0x1879e851, _CHOICES_1, _PARENTS_6),  # yosemite1500
    0x91ca96ee: (0x7a81b84b, _CHOICES_1, _PARENTS_5),  # neon
    0x9628879c: (0x1456e9c9, _CHOICES_1, _PARENTS_5),  # granger
    0x98f65a5e: (0xc5d61e8b, _CHOICES_1, _PARENTS_5),  # coquette4
    0x9a5b1dcc: (0x2f0cab8f, _CHOICES_0, _PARENTS_1),  # rubble
    0x9c46d824: (0xe63a8533, _CHOICES_0, _PARENTS_1),  # mb210
    0xa42fc3a5: (0xc8b1a64a, _CHOICES_1, _PARENTS_5),  # vectre
    0xa4a4e453: (0xba843a49, _CHOICES_1, _PARENTS_5),  # riata
    0xa4d99b7d: (0x06796a51, _CHOICES_1, _PARENTS_5),  # raiden
    0xa5be6c3c: (0xe8690b0a, _CHOICES_1, _PARENTS_6),  # bison4
    0xa6a7128a: (0x4a910919, _CHOICES_1, _PARENTS_6),  # stallion
    0xa774b5a6: (0x7ee0347b, _CHOICES_1, _PARENTS_5),  # schafter3
    0xa7ede74d: (0x699ead2e, _CHOICES_1, _PARENTS_5),  # stanier
    0xa9cd7aa5: (0x38bddb8a, _CHOICES_0, _PARENTS_0),  # mobilityscooter
    0xab092c04: (0x55a7a961, _CHOICES_1, _PARENTS_6),  # bison900
    0xac33179c: (0x36827158, _CHOICES_1, _PARENTS_5),  # infernus2
    0xae2cc02a: (0xfa671efe, _CHOICES_1, _PARENTS_5),  # vivanite
    0xae679517: (0xd937b60d, _CHOICES_1, _PARENTS_5),  # shifter
    0xafbb2ca4: (0xb662c1f3, _CHOICES_1, _PARENTS_6),  # burrito
    0xb12314e0: (0xfc6a76cb, _CHOICES_0, _PARENTS_1),  # towtruck
    0xb5d306a4: (0x32ad4ee5, _CHOICES_1, _PARENTS_5),  # tailgater2
    0xb802dd46: (0xccd99228, _CHOICES_1, _PARENTS_6),  # rebel
    0xb822a1aa: (0xdf4cd0f8, _CHOICES_0, _PARENTS_1),  # riot
    0xb8e2ae18: (0x1984931a, _CHOICES_1, _PARENTS_5),  # zion2
    0xb98738f8: (0x70cd36cc, _CHOICES_1, _PARENTS_5),  # animus
    0xb9ab1496: (0xb342d427, _CHOICES_1, _PARENTS_6),  # reclaimerclassic
    0xba5334ac: (0x1acae664, _CHOICES_1, _PARENTS_5),  # toros
    0xbb6b404f: (0x719830c2, _CHOICES_1, _PARENTS_5),  # primo
    0xbb78956a: (0x861c5263, _CHOICES_1, _PARENTS_5),  # italirsx
    0xbe819c63: (0x7ad0649c, _CHOICES_1, _PARENTS_6),  # rentalbus
    0xc189e231: (0x2f249bb7, _CHOICES_1, _PARENTS_5),  # cometretro
    0xc1e908d2: (0x03033181, _CHOICES_1, _PARENTS_5),  # banshee
    0xc29f8f4e: (0x35b55f0c, _CHOICES_1, _PARENTS_5),  # cavalcade3
    0xcb84df29: (0x1ae1f4f1, _CHOICES_1, _PARENTS_2),  # ganado
    0xcc891feb: (0x4aebc236, _CHOICES_1, _PARENTS_6),  # sungrazer
    0xcc8a305c: (0x31064503, _CHOICES_1, _PARENTS_5),  # baller8
    0xcd935ef9: (0x22a64c84, _CHOICES_0, _PARENTS_1),  # ripley
    0xce0b9f22: (0x31976eff, _CHOICES_1, _PARENTS_5),  # landstalker2
    0xcf37bcc3: (0x08d5668b, _CHOICES_1, _PARENTS_6),  # crawler
    0xcfb3870c: (0x7c8b5f44, _CHOICES_1, _PARENTS_6),  # speedo
    0xcff986eb: (0x088f693d, _CHOICES_1, _PARENTS_5),  # schafters
    0xd09e6bcd: (0xb24c4aa7, _CHOICES_0, _PARENTS_1),  # ambulance2
    0xd2389392: (0x19bb715e, _CHOICES_1, _PARENTS_6),  # dorado
    0xd3be5f0c: (0x05565162, _CHOICES_1, _PARENTS_5),  # penumbraff
    0xd3d366b1: (0xd558906a, _CHOICES_1, _PARENTS_5),  # asterope2
    0xd7278283: (0xeed7f4e3, _CHOICES_1, _PARENTS_6),  # emperor
    0xd756460c: (0xafd0eb95, _CHOICES_1, _PARENTS_4),  # buccaneer
    0xd757d97d: (0x2b150455, _CHOICES_1, _PARENTS_5),  # zorrusso
    0xd77e5276: (0x4ec94771, _CHOICES_1, _PARENTS_5),  # reblagts
    0xd7c7b446: (0xc2a6cd9a, _CHOICES_1, _PARENTS_5),  # gresleyxt
    0xd80f4a44: (0xd62c3613, _CHOICES_1, _PARENTS_6),  # patriot3
    0xdcbe2e3f: (0xd56e84b5, _CHOICES_1, _PARENTS_5),  # woodland
    0xddc0337e: (0xf4e594de, _CHOICES_1, _PARENTS_5),  # sandking_4dr
    0xdff0594c: (0x2df9b0aa, _CHOICES_1, _PARENTS_5),  # caddy2
    0xe1b7c320: (0x9b6022cf, _CHOICES_1, _PARENTS_5),  # montagne
    0xe2234987: (0xe02f6fe6, _CHOICES_1, _PARENTS_6),  # dominatorclassic
    0xe3788bb1: (0x40826429, _CHOICES_1, _PARENTS_5),  # impaler5
    0xe43c11e5: (0x51051bf6, _CHOICES_1, _PARENTS_5),  # fr36
    0xe550775b: (0xb54987a2, _CHOICES_1, _PARENTS_5),  # paragon
    0xe5b3aca1: (0xa46c1f91, _CHOICES_1, _PARENTS_5),  # dominator9
    0xe8ee6ce3: (0x15f4283d, _CHOICES_1, _PARENTS_5),  # allander
    0xe9805550: (0x300e089b, _CHOICES_1, _PARENTS_5),  # penumbra
    0xea6a047f: (0xe5ed040f, _CHOICES_1, _PARENTS_6),  # hellion
    0xed7eada4: (0xaf55a8fb, _CHOICES_1, _PARENTS_5),  # minivan
    0xedb3aebd: (0x7493ebe6, _CHOICES_1, _PARENTS_5),  # greta
    0xedd516c6: (0x8fc5d841, _CHOICES_1, _PARENTS_5),  # buffalo
    0xf26ceff9: (0x78e9ef4b, _CHOICES_1, _PARENTS_5),  # ruiner
    0xf38c4245: (0xf5cc1166, _CHOICES_1, _PARENTS_5),  # jugular
    0xf3a5f200: (0xfd99cc83, _CHOICES_1, _PARENTS_5),  # caracara4x4
    0xf55d2f7a: (0x43196508, _CHOICES_1, _PARENTS_6),  # impaler6
    0xf8c2e0e7: (0xfa27ef3a, _CHOICES_1, _PARENTS_6),  # kamacho
    0xf8d48e7a: (0xf6cb23b8, _CHOICES_0, _PARENTS_0),  # journey
    0xfa9d4065: (0x2bfe3e58, _CHOICES_1, _PARENTS_6),  # devanity
    0xfc878c91: (0xdce3d960, _CHOICES_1, _PARENTS_5),  # sentinelclassic2
    0xfd128dfd: (0xa7f3ae94, _CHOICES_1, _PARENTS_6),  # vamos
    0xfdaebf27: (0xda5c6966, _CHOICES_1, _PARENTS_5),  # aleutian
    0xfe6d9e0b: (0x24c93ece, _CHOICES_1, _PARENTS_4),  # dominatorbuggy
    0xfefd644f: (0xcec05464, _CHOICES_1, _PARENTS_6),  # bison
    0xff2cd77b: (0xafa90497, _CHOICES_1, _PARENTS_5),  # bogan
}


def available(model, spec, words, children, slot_id):
    entry = MODELS.get(model)
    if not entry or entry[0] != spec:
        return None
    if any(row['slot'] == slot_id or row['item'] in ITEMS for row in children):
        return None
    _, options, parents = entry
    saved = [w for w in words if w in WORDS]
    if len(saved) != 1 or saved[0] not in options or any(w in parents for w in words):
        return None
    return {'names': {'%08x' % w: NAMES[w] for w in options},
            'parents': ['%08x' % w for w in parents]}


def conflicts(model, before, after):
    entry = MODELS.get(model)
    if not entry:
        return False
    saved = [w for w in before if w in WORDS]
    changed = [w for w in after if w in WORDS]
    return (saved != changed and any(w in entry[1] for w in changed)
            and (len(changed) > 1 or any(w in entry[2] for w in after)))
