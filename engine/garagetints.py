"""Factory glass transmission IDs missing from the HQ swatches.

These are alternate values for an existing channel, independent of which
windows take that channel. A tint set or a purchased part can control it.
Offer restoration only for a single saved value and no such dependencies.
"""

CHANNELS = {
    'A': ('a008b82c', 0xd5cb132d),
    'B': ('8eca95b0', 0x63372268),
    'C': ('a6c3459d', 0xae53da7b),
}
DEFAULTS = frozenset(word for slot, word in CHANNELS.values())

MODELS = {
    0x00abb0c0: (0xc71540cc, 'A'),  # carbonrs
    0x04ce68ac: (0xdb3d4815, 'A'),  # dominator
    0x0aaa8b43: (0x6c8cf20d, 'ABC'),  # sovereign107
    0x0bba2261: (0x6e011784, 'A'),  # elegy
    0x0d4e5f4d: (0xb3e40f8e, 'A'),  # cheetah2
    0x1004eda4: (0xaaccf875, 'ABC'),  # tulip2
    0x1044926f: (0xc26db349, 'A'),  # tempesta
    0x14d69010: (0xd38d6a75, 'ABC'),  # chino
    0x1635c007: (0x65c7ab7d, 'A'),  # vigero3
    0x16c43d15: (0x85bc19e2, 'A'),  # montagnexl
    0x17420102: (0xa4329ef5, 'ABC'),  # cliffhanger
    0x17b17bf8: (0xb15d46ff, 'A'),  # bison1800
    0x196f9418: (0xdf7c237d, 'A'),  # dominator7
    0x25676eaf: (0x577ffc27, 'ABC'),  # fcr
    0x258c9364: (0x6c614006, 'A'),  # astron
    0x26321e67: (0x8d4b30d5, 'ABC'),  # lectro
    0x28b67aca: (0xf7a3be22, 'A'),  # contender
    0x2a083060: (0xad5a6d73, 'A'),  # lasso
    0x2ef89e46: (0x6b06d49f, 'ABC'),  # sanchez
    0x33f2dea5: (0x4f76927a, 'A'),  # stanierg2
    0x34dd8aa1: (0x72e4da3a, 'A'),  # intruder
    0x36848602: (0x8b26be7a, 'A'),  # mesa
    0x39da2754: (0xe9ac8678, 'A'),  # sultan
    0x39dd8bb8: (0x64c6564f, 'A'),  # reclaimer
    0x3a196cea: (0xf8dcc31a, 'A'),  # feroci
    0x3adb9758: (0x40ede87f, 'A'),  # sugoi
    0x3c4e2113: (0xeec3d166, 'A'),  # coquette2
    0x3d29cd2b: (0xc02e50ca, 'A'),  # youga2
    0x3dee5eda: (0xba7283e2, 'A'),  # blista2
    0x3e3d1f59: (0xab03ad79, 'A'),  # thrax
    0x3fc5d440: (0x639f1836, 'A'),  # bobcatxl
    0x4543b74d: (0x36e32c08, 'A'),  # rumpo
    0x49863e9c: (0x808dfe01, 'A'),  # marshall
    0x4b70d427: (0x687fb2cc, 'ABC'),  # nightblade2
    0x4c3fff49: (0xfc2b16e3, 'A'),  # deviant
    0x4dc079d7: (0x4348f11d, 'ABC'),  # growler
    0x4e4efe36: (0x6dafa7f1, 'ABC'),  # sfb1000
    0x4ee74355: (0xfc517acc, 'A'),  # emerus
    0x50a8bee2: (0x3d2e9d56, 'A'),  # bison3800
    0x5255a737: (0xc337205a, 'A'),  # sandkingxt
    0x52db01e0: (0x2fc06315, 'BC'),  # rancher
    0x56cdee7d: (0xab64413b, 'A'),  # vstr
    0x56d42971: (0xdc89211e, 'BC'),  # tulip
    0x57a536c6: (0xa547b790, 'A'),  # lowline
    0x615872f5: (0x73b160ea, 'ABC'),  # parkland
    0x62d848c4: (0x6ed471ce, 'A'),  # walton
    0x6882fa73: (0xa5e5bbfd, 'ABC'),  # enduro
    0x68a5d1ef: (0x8e053943, 'A'),  # cypher
    0x737daec2: (0xba066f3c, 'ABC'),  # willard
    0x7836ce2f: (0x479f71ba, 'ABC'),  # futo
    0x78529595: (0x8d3f20dc, 'A'),  # vitello
    0x794cb30c: (0x6273c722, 'ABC'),  # esskey
    0x7eaac5f4: (0xecf8e48b, 'A'),  # grouse
    0x81634188: (0x15727d8e, 'A'),  # manana
    0x81e38f7f: (0xa551afd8, 'ABC'),  # avarus
    0x875550ce: (0x68136a63, 'A'),  # shuttle
    0x8777ee43: (0xbcb17d6c, 'A'),  # akane
    0x898eccea: (0x6f5c8f46, 'ABC'),  # boxville
    0x8a7c7ac3: (0xa67cfebe, 'ABC'),  # ragno
    0x8cf5cae1: (0x69a659de, 'A'),  # windsor2
    0x91ca96ee: (0x7a81b84b, 'A'),  # neon
    0x9c669788: (0xf8b0521b, 'ABC'),  # double
    0xa42fc3a5: (0xc8b1a64a, 'A'),  # vectre
    0xa5325278: (0x5e049b33, 'ABC'),  # manchez
    0xa6a7128a: (0x4a910919, 'ABC'),  # stallion
    0xa7ede74d: (0x699ead2e, 'ABC'),  # stanier
    0xa91f52d1: (0x0256572f, 'ABC'),  # nimbe
    0xab092c04: (0x55a7a961, 'A'),  # bison900
    0xac33179c: (0x36827158, 'A'),  # infernus2
    0xafbb2ca4: (0xb662c1f3, 'ABC'),  # burrito
    0xafca1a4f: (0xdb36f0f9, 'ABC'),  # aphid
    0xb5d306a4: (0x32ad4ee5, 'A'),  # tailgater2
    0xb8e2ae18: (0x1984931a, 'A'),  # zion2
    0xbb6b404f: (0x719830c2, 'ABC'),  # primo
    0xbb78956a: (0x861c5263, 'A'),  # italirsx
    0xc1e908d2: (0x03033181, 'A'),  # banshee
    0xcb84df29: (0x1ae1f4f1, 'A'),  # ganado
    0xcc8a305c: (0x31064503, 'A'),  # baller8
    0xce0b9f22: (0x31976eff, 'A'),  # landstalker2
    0xcf37bcc3: (0x08d5668b, 'A'),  # crawler
    0xcfb3870c: (0x7c8b5f44, 'ABC'),  # speedo
    0xcff986eb: (0x088f693d, 'A'),  # schafters
    0xd2389392: (0x19bb715e, 'ABC'),  # dorado
    0xd3d366b1: (0xd558906a, 'A'),  # asterope2
    0xd7278283: (0xeed7f4e3, 'A'),  # emperor
    0xd756460c: (0xafd0eb95, 'A'),  # buccaneer
    0xd77e5276: (0x4ec94771, 'A'),  # reblagts
    0xdcbe2e3f: (0xd56e84b5, 'A'),  # woodland
    0xddc0337e: (0xf4e594de, 'A'),  # sandking_4dr
    0xde05fb87: (0xbee6131d, 'ABC'),  # zombieb
    0xe2234987: (0xe02f6fe6, 'A'),  # dominatorclassic
    0xe3788bb1: (0x40826429, 'A'),  # impaler5
    0xe43c11e5: (0x51051bf6, 'A'),  # fr36
    0xe5b3aca1: (0xa46c1f91, 'A'),  # dominator9
    0xea6a047f: (0xe5ed040f, 'A'),  # hellion
    0xedd516c6: (0x8fc5d841, 'A'),  # buffalo
    0xf26ceff9: (0x78e9ef4b, 'A'),  # ruiner
    0xf38c4245: (0xf5cc1166, 'A'),  # jugular
    0xf3a5f200: (0xfd99cc83, 'A'),  # caracara4x4
    0xf55d2f7a: (0x43196508, 'A'),  # impaler6
    0xf8d48e7a: (0xf6cb23b8, 'ABC'),  # journey
    0xfc878c91: (0xdce3d960, 'A'),  # sentinelclassic2
    0xfd128dfd: (0xa7f3ae94, 'ABC'),  # vamos
    0xfdaebf27: (0xda5c6966, 'A'),  # aleutian
    0xfe6d9e0b: (0x24c93ece, 'A'),  # dominatorbuggy
    0xfefd644f: (0xcec05464, 'ABC'),  # bison
}

PARENTS = frozenset((
    0x00292585, 0x010cd858, 0x0406eb63, 0x05778032, 0x0783f048, 0x080775d7, 0x092b7fe9, 0x093806a7,
    0x0968c4b4, 0x0b3d1d5a, 0x0c0a2987, 0x0ca88dd8, 0x0e7d0aa2, 0x109b5a78, 0x10cbf7d6, 0x141b6178,
    0x14d749f3, 0x169141ac, 0x172c603b, 0x19897a64, 0x19e08aa2, 0x1b1b682d, 0x1b2bdc81, 0x1edca913,
    0x1f14cbc2, 0x1f7126b2, 0x20a6ae98, 0x20b53b47, 0x22e9695c, 0x26480016, 0x26ae30b1, 0x26bf1a3a,
    0x27d21fe5, 0x284ce523, 0x285fb922, 0x29d6067f, 0x2ad57c49, 0x2b2c8894, 0x2b4797c0, 0x2ca0ff6b,
    0x2cf4cafc, 0x2d351ec9, 0x31c174f5, 0x32fdcbcb, 0x34b4b9aa, 0x359312a1, 0x3619100b, 0x37286b2f,
    0x38cabe51, 0x3967a50a, 0x3a5a693b, 0x3ae2afec, 0x3bad2a2d, 0x3beabc34, 0x3ce32d4c, 0x3eb404f0,
    0x3fe9c5ab, 0x4047e7c3, 0x404b3225, 0x40f0d5da, 0x449776d6, 0x469a0d18, 0x47183f59, 0x48fdb257,
    0x4c2f00dc, 0x4d86fad6, 0x4e266aaa, 0x50774620, 0x509c99d0, 0x510375ec, 0x52aef956, 0x53f52f72,
    0x559c5139, 0x5674c13a, 0x58738045, 0x595c869e, 0x5aed5f06, 0x5baf59f0, 0x5bea1c17, 0x5e637a70,
    0x5fc54f06, 0x5ff00e3d, 0x600a9fe5, 0x60bbfd69, 0x60c9a191, 0x60fe3a93, 0x611c1194, 0x616a4f6a,
    0x6180a605, 0x621a680d, 0x62b7b9a9, 0x65f5e3d7, 0x66ca11c5, 0x68a3b916, 0x69468afc, 0x6a07638a,
    0x6aaf24b8, 0x6bc89232, 0x6be96f67, 0x6cb2edb6, 0x71fd0ad8, 0x72c68c78, 0x72fac5f3, 0x72fb3f1d,
    0x7437b7cb, 0x77551085, 0x789cb56a, 0x7a274144, 0x7bee569a, 0x7d6cfabd, 0x7db06b78, 0x7ee29229,
    0x7f458af3, 0x7f69b742, 0x816872a2, 0x86ba6458, 0x8717c8d0, 0x8999f1f1, 0x8b88493d, 0x8d633d57,
    0x9127c873, 0x91975d72, 0x923ecb16, 0x94a19421, 0x94a7bdb3, 0x94adb5c3, 0x94d1166b, 0x950299d6,
    0x960b9773, 0x98366e15, 0x98737ddc, 0x9bc0225e, 0x9bd02262, 0x9c56c109, 0x9df037c6, 0xa095a16c,
    0xa4baa01b, 0xa87cf873, 0xae7bcfa7, 0xb0711b25, 0xb17667d3, 0xb2327bfc, 0xb5b93383, 0xb7eaeff1,
    0xbb464bfb, 0xbc456b3a, 0xbc60ace8, 0xbe6056ec, 0xc0adb2dc, 0xc13d96a3, 0xc1d11140, 0xc32dad24,
    0xc6b9c19a, 0xc78ad726, 0xc7d97cfb, 0xc989e307, 0xc9f61407, 0xca30c7b9, 0xcba2f171, 0xcbb8dc88,
    0xcdaf1689, 0xce0fe136, 0xce7a3568, 0xd16a3b20, 0xd541ca16, 0xd8194106, 0xd8ae2162, 0xdb158a33,
    0xdb5d1de7, 0xdbd787a2, 0xe0cab9f3, 0xe5eef2a6, 0xe62f7e9c, 0xe70f004d, 0xeaefc5e5, 0xeb0511fd,
    0xeba65e63, 0xebeaf768, 0xec8c2d20, 0xeda18d94, 0xeecb8eec, 0xeed771d6, 0xf07ecdc9, 0xf1705fc0,
    0xf18228cd, 0xf1a68a21, 0xf5f1e441, 0xf6e0db54, 0xf70dfac8, 0xf768a10e, 0xf8fd5637, 0xf9a15487,
    0xf9f3fafe, 0xfa4ca6ea, 0xfd54d013, 0xfed978dd, 0xfedc450a, 0xffa05f88,
))

ITEMS = frozenset((
    0x0b4f9054, 0x1b1b682d, 0x20b53b47, 0x499284a2, 0x57fdbaee, 0x60c9a191, 0x65f5e3d7, 0x72fac5f3,
    0x74baaf84, 0x95d46bff, 0xa31d955e, 0xb06aadb3, 0xb17667d3, 0xca30c7b9, 0xd61afb58, 0xdcf8fc6d,
    0xfed5ab47,
))


def available(model, spec, words, children):
    row = MODELS.get(model)
    if not row or row[0] != spec or not PARENTS.isdisjoint(words):
        return {}
    import garagefactory as gf
    installed = {kid['item'] for kid in children}
    if not ITEMS.isdisjoint(installed):
        return {}
    out = {}
    for channel in row[1]:
        slot, original = CHANNELS[channel]
        if gf.ITEMS[slot].isdisjoint(installed) and sum(w in gf.GROUPS[slot] for w in words) == 1:
            out['g' + channel] = original
    return out


def valid(choices, new, result):
    if not PARENTS.isdisjoint(result):
        return False
    import garagefactory as gf
    for channel, (slot, word) in CHANNELS.items():
        if word in new and (choices.get('g' + channel) != word or sum(w in gf.GROUPS[slot] for w in result) != 1):
            return False
    return True
