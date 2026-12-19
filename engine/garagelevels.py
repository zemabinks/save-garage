"""Dirt ranges for verified vehicle specifications, in percent of the saved scale.

The street record also has a separate clean state. A zero-width range
does not provide an editable dirt level. The two tables use model IDs
and specification IDs, never the display names shared by several cars.
"""

# Model: (minimum, maximum, base specification, additional specifications...)
MODELS = {
    0x00abb0c0: (0, 55, 0xc71540cc),  # carbonrs
    0x00e83c17: (0, 55, 0x3bfb9b65),  # hermes
    0x015e402d: (30, 100, 0x15e52a0c),  # eboost
    0x0273c534: (0, 0, 0xa42ed8f0),  # flatdeck
    0x02e19879: (30, 100, 0x1f1fc479),  # tiptruck
    0x0443b4f4: (0, 55, 0x6b1ab283),  # declasse500
    0x04ce68ac: (0, 70, 0xdb3d4815),  # dominator
    0x05071b2d: (0, 45, 0x945f421f),  # duster2
    0x0535315e: (0, 85, 0xc37c2860),  # pulsebike
    0x067bc037: (0, 30, 0xd2e1ac06),  # coquette
    0x070da056: (0, 55, 0x3a143495),  # wymankitcar
    0x07f1287f: (30, 85, 0xe0a663d5),  # muckspreader
    0x08852855: (0, 55, 0x4251cf75),  # baller2
    0x08a1e122: (0, 85, 0xd494a6d8),  # traileruld1
    0x0a90ed5c: (30, 100, 0xac7440a2),  # phantom3
    0x0aaa8b43: (0, 85, 0x6c8cf20d, 0x685cbd1e),  # sovereign107
    0x0afd22a6: (0, 70, 0xee72b0eb),  # freightcar
    0x0b6cd7a4: (30, 100, 0x461cbf3a),  # bandito
    0x0bba2261: (0, 55, 0x6e011784),  # elegy
    0x0bee388d: (0, 70, 0x2fd6b71d),  # digger
    0x0d4e5f4d: (0, 30, 0xb3e40f8e),  # cheetah2
    0x1004eda4: (0, 55, 0xaaccf875),  # tulip2
    0x1044926f: (0, 55, 0xc26db349, 0xbadbdc96),  # tempesta
    0x11598105: (0, 85, 0xe76ba609),  # trotter
    0x11cbc051: (30, 85, 0xab6613eb, 0x0cc920ff, 0x55f187e9),  # verus
    0x12516aec: (30, 85, 0x43ce200c),  # swamp
    0x14d69010: (0, 70, 0xd38d6a75),  # chino
    0x1517d4d9: (0, 45, 0x0f10e079),  # polmav
    0x16186345: (0, 55, 0x77dfbfbb),  # chavosxs
    0x1635c007: (0, 70, 0x65c7ab7d),  # vigero3
    0x1644d1b5: (0, 85, 0x2ee05e8a),  # trailerboats1
    0x1677cbb9: (70, 100, 0xa0ee47f3),  # granger3600lx
    0x16c43d15: (30, 85, 0x85bc19e2),  # montagnexl
    0x17420102: (0, 55, 0xa4329ef5),  # cliffhanger
    0x1779bdf3: (0, 85, 0x3c77d337),  # yougaxl
    0x17b17bf8: (30, 85, 0xb15d46ff, 0x70612be3),  # bison1800
    0x17df5ec2: (0, 0, 0xc60abead),  # squalo
    0x185e2ff3: (30, 85, 0x6646a552),  # outlaw
    0x194c4397: (30, 85, 0x49a3d05b, 0x4990d39e),  # blast
    0x194ee929: (0, 70, 0x4e546d09),  # traincar2
    0x196f9418: (0, 55, 0xdf7c237d),  # dominator7
    0x1aba13b5: (0, 85, 0x12b5db41),  # cruiser
    0x1b8165d3: (0, 45, 0x9d2de8c5),  # jubilee
    0x20898aff: (0, 30, 0x32e00945),  # crusher
    0x20fe4623: (0, 55, 0x848904dd),  # pmp700
    0x2189d250: (0, 70, 0xcf29880c, 0xf8dbaf0a),  # apc
    0x21eee87d: (30, 100, 0x975cd01f, 0x2ec269fb),  # packer
    0x220b7718: (0, 0, 0x33529661),  # pontoon
    0x22eddc30: (0, 70, 0x3d8f380b),  # tankercar
    0x23ca25f2: (0, 55, 0x530421ba),  # hustler
    0x255fc509: (0, 0, 0x97694636),  # fortune
    0x25676eaf: (0, 55, 0x577ffc27),  # fcr
    0x258c9364: (70, 100, 0x6c614006),  # astron
    0x26321e67: (30, 100, 0x8d4b30d5),  # lectro
    0x264d9262: (0, 70, 0x42447d2d),  # freightgrain
    0x270b486f: (0, 0, 0x1518755b),  # bombora
    0x28b67aca: (70, 100, 0xf7a3be22),  # contender
    0x28eab80f: (0, 30, 0xe9d20904),  # drafter
    0x2954a08a: (30, 100, 0xb9befc06),  # iota
    0x2a083060: (0, 55, 0xad5a6d73),  # lasso
    0x2a54c47d: (0, 45, 0x96dec03f),  # supervolito
    0x2a72beab: (0, 85, 0xf2ca45bb),  # trailersmall
    0x2b7f9de3: (0, 70, 0xb814b51a),  # slamvan
    0x2bd3b846: (0, 55, 0xee81c4d4),  # stanier55
    0x2d6d913b: (0, 55, 0x67f5899e),  # alvinov1
    0x2ea68690: (0, 70, 0x44a336bf, 0x205a1dac),  # rhino
    0x2ef89e46: (30, 100, 0x6b06d49f),  # sanchez
    0x2f03547b: (0, 45, 0x1e1731d8),  # buzzard
    0x32b91ae8: (30, 100, 0x133b5da6),  # biff
    0x32e37f93: (0, 0, 0xbea7203b, 0x015a4c8b),  # airgator
    0x32f45821: (0, 55, 0x4c335cee),  # arcturus
    0x33f2dea5: (0, 55, 0x4f76927a, 0xc9034744, 0xe94c8542),  # stanierg2
    0x34cfa6fa: (0, 85, 0x0bed5956),  # schutzen
    0x34dd8aa1: (0, 85, 0x72e4da3a),  # intruder
    0x35ed670b: (30, 100, 0xead13a83),  # mule
    0x36848602: (0, 55, 0x8b26be7a),  # mesa
    0x36e13b7a: (0, 85, 0xa64ecffe),  # trailerwyman
    0x36f2d2cf: (0, 55, 0xe61a7eeb, 0xd5b0c1fb),  # buffalo6
    0x375e35b9: (30, 100, 0xebfd24d5),  # furrowtc2350
    0x3944d5a0: (0, 30, 0x96d69ed9),  # furia
    0x39d6779e: (0, 45, 0xef8a85cf),  # duster
    0x39da2754: (0, 70, 0xe9ac8678),  # sultan
    0x39dd8bb8: (0, 55, 0x64c6564f),  # reclaimer
    0x3a196cea: (0, 55, 0xf8dcc31a),  # feroci
    0x3a23b2a1: (0, 85, 0x0e7524f1),  # sprayer
    0x3adb9758: (0, 70, 0x40ede87f),  # sugoi
    0x3c4e2113: (0, 30, 0xeec3d166),  # coquette2
    0x3c7261b2: (0, 0, 0xa7181c8f),  # blade500
    0x3c8e7b9d: (0, 70, 0x9c6d8c2d),  # train
    0x3cc7f596: (0, 85, 0xb70847d1),  # graintrailer
    0x3d29cd2b: (0, 85, 0xc02e50ca),  # youga2
    0x3d6aaa9b: (0, 70, 0x59b4e6e4),  # freight
    0x3d8bfbdc: (0, 85, 0x7112730e, 0x4db462d3),  # trailerbox
    0x3d961290: (0, 0, 0x9188c58f, 0x7e85fc82),  # dinghy
    0x3dee5eda: (0, 85, 0xba7283e2),  # blista2
    0x3e3d1f59: (0, 30, 0xab03ad79),  # thrax
    0x3e5dc117: (30, 100, 0xd89f9432),  # moocher
    0x3f119114: (0, 45, 0x402c0938),  # jet
    0x3fc5d440: (0, 85, 0x639f1836),  # bobcatxl
    0x42cb66d8: (0, 70, 0x7c8a272c),  # metrotrain2
    0x4339cd69: (0, 85, 0x41d51139),  # tribike
    0x43779c54: (0, 30, 0x4da28a7b),  # bmx
    0x440851d8: (0, 55, 0xcedc489e),  # comet7
    0x443aefb6: (0, 85, 0xa3b70ce1),  # voyager
    0x44546439: (30, 100, 0xf210dc75),  # bfinjection4
    0x44623884: (0, 0, 0x01e9ad4f),  # caddy
    0x4543b74d: (30, 85, 0x36e32c08),  # rumpo
    0x457926d1: (0, 55, 0x158e65dc),  # riataclassic
    0x45990315: (0, 70, 0xe1e5b6cf),  # ridgway
    0x45d56ada: (0, 30, 0xdcf24943),  # ambulance
    0x462fe277: (0, 45, 0xff991709),  # dubsta
    0x47bbcf2e: (0, 55, 0xf5c0be39),  # xls
    0x4912da6a: (0, 0, 0x4b80236a),  # hemming
    0x49863e9c: (0, 55, 0x808dfe01),  # marshall
    0x4b70d427: (0, 55, 0x687fb2cc),  # nightblade2
    0x4c3fff49: (0, 85, 0xfc2b16e3),  # deviant
    0x4c80eb0e: (0, 85, 0x5a9a0d44),  # airbus
    0x4dc079d7: (0, 30, 0x4348f11d),  # growler
    0x4e393796: (30, 85, 0x6db2ec88),  # montagnepu
    0x4e4efe36: (0, 55, 0x6dafa7f1),  # sfb1000
    0x4ec25b53: (0, 85, 0xd26438f0),  # lombike
    0x4ee74355: (0, 30, 0xfc517acc),  # emerus
    0x50a8bee2: (30, 85, 0x3d2e9d56),  # bison3800
    0x50f2d941: (0, 0, 0xb3b0865a),  # dibnah
    0x5255a737: (0, 85, 0xc337205a),  # sandkingxt
    0x52db01e0: (30, 85, 0x2fc06315),  # rancher
    0x56cdee7d: (0, 55, 0xab64413b),  # vstr
    0x56d42971: (0, 55, 0xdc89211e),  # tulip
    0x57a536c6: (0, 55, 0xa547b790, 0x5542604e),  # lowline
    0x58e49664: (30, 100, 0x3478b0c8),  # forklift
    0x59b35f0c: (0, 55, 0x3bc85b48),  # transgressor
    0x59e0fbf3: (0, 70, 0x6999de87),  # picador
    0x5a82f9ae: (30, 100, 0xd05ceb56),  # hauler
    0x5a9ec131: (30, 100, 0x96948428),  # brigade
    0x5d0aac8f: (30, 85, 0x1c765f87),  # airtug
    0x5dbbf4ba: (30, 100, 0xce786f19),  # telehandler
    0x5e2e6cb6: (0, 70, 0xa48aa301),  # crane
    0x5f1cde43: (0, 85, 0x13a6a6c9),  # spritz
    0x5f677ec0: (0, 0, 0xc7373323),  # shasa
    0x615872f5: (0, 55, 0x73b160ea),  # parkland
    0x62d848c4: (70, 100, 0x6ed471ce),  # walton
    0x63171d46: (0, 55, 0xfa774d41),  # mambagt
    0x635d0e90: (0, 45, 0x4db8871b),  # dzy80
    0x64c2dcaf: (0, 85, 0x59541a6b),  # trailerbaggage2
    0x65770e12: (0, 85, 0x73539166),  # trailerjetfuel
    0x65bca221: (0, 85, 0xe61037dc),  # firetruk2
    0x65ec9656: (0, 0, 0x6a4ce228),  # seaenchantress
    0x6827cf72: (30, 85, 0xde7b4163, 0x9e5792e8),  # stockade
    0x6882fa73: (0, 55, 0xa5e5bbfd),  # enduro
    0x68874308: (0, 0, 0x40419174),  # cretacean
    0x68a5d1ef: (0, 55, 0x8e053943),  # cypher
    0x69f61675: (0, 0, 0xb1b1f166),  # clarion
    0x6bddd83c: (0, 70, 0xaa72566c),  # airmule
    0x6c2bb75f: (0, 0, 0xbece1b79),  # calder
    0x6f946279: (0, 30, 0xf18832d3),  # yosemite
    0x7074f39d: (0, 70, 0x94ba1172),  # bulldozer
    0x70cb15b3: (30, 85, 0x019b0403),  # guardiantx2
    0x7324e3d9: (0, 85, 0x1cc624a1),  # erode
    0x734c5e50: (0, 55, 0x90680c90, 0x672d55bc),  # gauntlet4
    0x737daec2: (0, 55, 0xba066f3c),  # willard
    0x744ca80d: (30, 85, 0x9f7edb61, 0x3fa30a63),  # taco
    0x77f52591: (0, 55, 0xcd08ccee),  # golfcarthotrod
    0x7836ce2f: (0, 85, 0x479f71ba),  # futo
    0x78529595: (0, 55, 0x8d3f20dc),  # vitello
    0x794cb30c: (0, 55, 0x6273c722),  # esskey
    0x7a61b330: (30, 100, 0x52bd63a8),  # benson
    0x7b8ab45f: (0, 30, 0xfe19f982),  # carbonizzare
    0x7c034b63: (0, 70, 0x61803094),  # metromule
    0x7c0d5fbd: (0, 0, 0x9a7bbcdf),  # speeder700gt
    0x7e84a23f: (0, 85, 0x04656996),  # trailerboats5
    0x7eaac5f4: (0, 85, 0xecf8e48b),  # grouse
    0x809683a6: (0, 85, 0x440812c4),  # trailerfood
    0x810369e2: (30, 100, 0xe46ef6a3),  # dump
    0x812a4f6f: (0, 85, 0x199d21e6),  # traileradvert
    0x81634188: (30, 100, 0x15727d8e),  # manana
    0x817afaad: (0, 55, 0x1ca09797),  # gauntlet5
    0x81e38f7f: (0, 85, 0xa551afd8),  # avarus
    0x8316534f: (0, 45, 0x6aac2796),  # 216cstreamer
    0x831a21d5: (0, 100, 0x1e2d526f),  # phoenix
    0x8332a49a: (0, 0, 0x4f16d5ea, 0x24746b27),  # lurepredator
    0x843b73de: (30, 100, 0x7a8d79eb),  # tractor2
    0x84718d34: (30, 85, 0x7018b2c7),  # coach
    0x8682a85c: (0, 85, 0xf21e9b9f),  # spreader
    0x875550ce: (0, 55, 0x68136a63),  # shuttle
    0x8777ee43: (0, 55, 0xbcb17d6c),  # akane
    0x889aa45e: (0, 85, 0x4355dc33),  # trailerbaggage1
    0x898eccea: (30, 85, 0x6f5c8f46),  # boxville
    0x8a6354b8: (0, 55, 0x59ef7961),  # meritlx
    0x8a7c7ac3: (0, 55, 0xa67cfebe),  # ragno
    0x8ba251f2: (0, 85, 0xb5416015),  # quadtrailer
    0x8c0b8052: (0, 45, 0x1b9c3588),  # mallard
    0x8c308d16: (0, 0, 0x3aa11345),  # nepa
    0x8cf5cae1: (0, 30, 0x69a659de),  # windsor2
    0x8e08ec82: (30, 100, 0x0ac8da02),  # wastelander
    0x8e6971d3: (0, 45, 0x17273549),  # jet2
    0x8ef5e388: (70, 100, 0x1879e851),  # yosemite1500
    0x91ca96ee: (0, 30, 0x7a81b84b),  # neon
    0x920016f1: (0, 45, 0x016159c9),  # volatus
    0x928c8bbc: (0, 0, 0x0a923438, 0x0556e443),  # skivvy
    0x9628879c: (30, 85, 0x1456e9c9, 0x9ac32b0f, 0xefa1bc7e),  # granger
    0x97e55d11: (0, 45, 0x9fbf7ba4),  # mammatus
    0x98f65a5e: (0, 30, 0xc5d61e8b, 0x40aaa8f5),  # coquette4
    0x9a0dc77f: (0, 0, 0x1091a202),  # seacab
    0x9a5b1dcc: (30, 100, 0x2f0cab8f),  # rubble
    0x9c46d824: (30, 100, 0xe63a8533),  # mb210
    0x9c669788: (0, 70, 0xf8b0521b),  # double
    0x9d0450ca: (0, 45, 0xa02cf032),  # maverick
    0xa09e15fd: (0, 45, 0x5d157ebd),  # valkyrie
    0xa42fc3a5: (0, 30, 0xc8b1a64a),  # vectre
    0xa4a4e453: (0, 85, 0xba843a49),  # riata
    0xa4d99b7d: (0, 85, 0x06796a51),  # raiden
    0xa5325278: (0, 55, 0x5e049b33),  # manchez
    0xa5be6c3c: (30, 85, 0xe8690b0a),  # bison4
    0xa6a7128a: (0, 55, 0x4a910919),  # stallion
    0xa774b5a6: (0, 55, 0x7ee0347b),  # schafter3
    0xa7ede74d: (30, 85, 0x699ead2e),  # stanier
    0xa85f3a53: (0, 85, 0xfb299d0f),  # trailergenerator
    0xa91f52d1: (0, 55, 0x0256572f),  # nimbe
    0xa9cd7aa5: (30, 100, 0x38bddb8a),  # mobilityscooter
    0xaa8e730d: (0, 0, 0x52233aa7),  # torlan
    0xaae49679: (0, 45, 0xaa075cf9),  # crake
    0xab092c04: (0, 55, 0x55a7a961, 0xd64503b7),  # bison900
    0xac0ebe9c: (0, 85, 0x0515cd38),  # bus2_frag
    0xac33179c: (0, 30, 0x36827158),  # infernus2
    0xae2cc02a: (0, 85, 0xfa671efe, 0xd147010d),  # vivanite
    0xae679517: (0, 85, 0xd937b60d),  # shifter
    0xafbb2ca4: (30, 100, 0xb662c1f3, 0x07ef3140),  # burrito
    0xafca1a4f: (0, 55, 0xdb36f0f9),  # aphid
    0xb12314e0: (30, 100, 0xfc6a76cb),  # towtruck
    0xb2cf7250: (0, 45, 0x3c78c80f),  # nimbus
    0xb39b0ae6: (0, 0, 0xdd5cc823),  # lazer
    0xb44e0dd1: (0, 85, 0x07c071f3),  # trailerboats2
    0xb5d306a4: (0, 55, 0x32ad4ee5),  # tailgater2
    0xb66ead61: (0, 0, 0x7f3a646f),  # azure
    0xb79c1bf5: (0, 45, 0x57c265a6),  # shamal
    0xb802dd46: (0, 85, 0xccd99228),  # rebel
    0xb822a1aa: (0, 85, 0xdf4cd0f8, 0x9a153eb0),  # riot
    0xb8e2ae18: (0, 70, 0x1984931a),  # zion2
    0xb91f76b2: (0, 0, 0x2593b834),  # inflatableflamingo
    0xb98738f8: (70, 100, 0x70cd36cc),  # animus
    0xb9ab1496: (0, 55, 0xb342d427),  # reclaimerclassic
    0xb9c8d333: (0, 55, 0x9a7317ce),  # wheelchair
    0xba5334ac: (0, 45, 0x1acae664),  # toros
    0xbb6b404f: (0, 85, 0x719830c2),  # primo
    0xbb78956a: (70, 100, 0x861c5263),  # italirsx
    0xbdfea41a: (0, 0, 0xb118205b),  # tao
    0xbe819c63: (0, 85, 0x7ad0649c),  # rentalbus
    0xc05db7e1: (0, 85, 0x8bda8d6e),  # trailertip
    0xc189e231: (0, 55, 0x2f249bb7),  # cometretro
    0xc1ce1183: (0, 0, 0x5f84af02),  # marquis
    0xc1e908d2: (0, 55, 0x03033181),  # banshee
    0xc2974024: (0, 0, 0xb80caac0),  # seashark
    0xc29f8f4e: (0, 55, 0x35b55f0c),  # cavalcade3
    0xc2cfe624: (0, 0, 0xdb12a428),  # inflatabletowring
    0xc4a0e84a: (0, 85, 0xbd8d7d0c),  # trailersmoker
    0xc50e1fdc: (0, 0, 0xc8bf48a5),  # yakuruna
    0xc69dd688: (0, 85, 0x18c04aef),  # trailercar
    0xc9c60901: (0, 45, 0xf25a6e6d),  # dzy200
    0xca495705: (0, 45, 0x3e7a0633),  # dodo
    0xcaeaccef: (0, 85, 0x1b9137c9),  # trailerfuel
    0xcb84df29: (0, 55, 0x1ae1f4f1),  # ganado
    0xcbb2be0e: (0, 85, 0xb426a35f),  # trailers
    0xcc891feb: (0, 55, 0x4aebc236),  # sungrazer
    0xcc8a305c: (70, 100, 0x31064503),  # baller8
    0xcd935ef9: (30, 85, 0x22a64c84),  # ripley
    0xce0b9f22: (0, 55, 0x31976eff, 0xfa0fa8ed),  # landstalker2
    0xcf37bcc3: (0, 55, 0x08d5668b),  # crawler
    0xcfb3870c: (0, 70, 0x7c8b5f44),  # speedo
    0xcff986eb: (0, 55, 0x088f693d),  # schafters
    0xd09e6bcd: (0, 30, 0xb24c4aa7, 0x780f5bbd),  # ambulance2
    0xd0cac6ca: (0, 85, 0x5ba8ed10),  # trailerboats4
    0xd1abb666: (0, 85, 0x96ebb49b),  # freighttrailer
    0xd2389392: (70, 100, 0x19bb715e),  # dorado
    0xd3be5f0c: (0, 70, 0x05565162),  # penumbraff
    0xd3d366b1: (0, 85, 0xd558906a),  # asterope2
    0xd4ae63d9: (0, 45, 0xe40f7042),  # seasparrow
    0xd7278283: (30, 100, 0xeed7f4e3),  # emperor
    0xd756460c: (0, 70, 0xafd0eb95),  # buccaneer
    0xd757d97d: (0, 30, 0x2b150455),  # zorrusso
    0xd77e5276: (0, 45, 0x4ec94771),  # reblagts
    0xd7855a4d: (0, 85, 0xbdee6695),  # bus2_dmg
    0xd7c7b446: (0, 55, 0xc2a6cd9a),  # gresleyxt
    0xd80f4a44: (0, 85, 0xd62c3613, 0x4aa3e1c7),  # patriot3
    0xd9484c05: (0, 85, 0x063c948d),  # trailermotorbike
    0xdcbe2e3f: (0, 55, 0xd56e84b5),  # woodland
    0xddc0337e: (0, 85, 0xf4e594de),  # sandking_4dr
    0xde05fb87: (0, 85, 0xbee6131d),  # zombieb
    0xdff0594c: (30, 100, 0x2df9b0aa),  # caddy2
    0xe1b7c320: (0, 55, 0x9b6022cf, 0x3eb95635),  # montagne
    0xe1ffe934: (0, 85, 0xc9e8bfc7),  # trailerboats3
    0xe2234987: (0, 55, 0xe02f6fe6),  # dominatorclassic
    0xe36b87a2: (0, 0, 0xbca08d5a),  # sedna
    0xe3788bb1: (0, 85, 0x40826429),  # impaler5
    0xe43c11e5: (0, 55, 0x51051bf6),  # fr36
    0xe550775b: (0, 30, 0xb54987a2),  # paragon
    0xe593f7e3: (0, 0, 0xddab84b2),  # kayak
    0xe5b3aca1: (0, 55, 0xa46c1f91),  # dominator9
    0xe5ba6858: (0, 85, 0x03127ce8),  # blazer4
    0xe82ae656: (0, 85, 0xf820bb4e),  # baletrailer
    0xe8ee6ce3: (70, 100, 0x15f4283d, 0x44d11ad0),  # allander
    0xe9805550: (0, 70, 0x300e089b),  # penumbra
    0xea6a047f: (0, 45, 0xe5ed040f),  # hellion
    0xea794ba2: (0, 85, 0x92037f3c),  # trailerlivestock
    0xebc24df2: (0, 45, 0xce9f7ac0),  # swift
    0xed7eada4: (0, 85, 0xaf55a8fb, 0x000efac4),  # minivan
    0xedb3aebd: (0, 55, 0x7493ebe6),  # greta
    0xedd516c6: (0, 55, 0x8fc5d841, 0xf2ecaa9d),  # buffalo
    0xf0e46aee: (0, 0, 0xbfddb0a5, 0x6e7bb6c7),  # coastguard
    0xf219af13: (0, 0, 0x7352bf49, 0x713d7d65),  # rhode
    0xf26ceff9: (0, 70, 0x78e9ef4b),  # ruiner
    0xf38c4245: (0, 30, 0xf5cc1166),  # jugular
    0xf3a5f200: (30, 85, 0xfd99cc83),  # caracara4x4
    0xf4ad296a: (0, 85, 0xd9b0387d),  # trailergooseneck
    0xf4e1aa15: (0, 85, 0xf9c2cc89, 0x4efa9fda),  # scorcher
    0xf55d2f7a: (0, 70, 0x43196508),  # impaler6
    0xf57463bb: (0, 85, 0xa5f3f945, 0xd1ca1b21),  # bus2
    0xf589baf2: (0, 85, 0x9bffa85b),  # traileruld2
    0xf8c2e0e7: (30, 85, 0xfa27ef3a),  # kamacho
    0xf8d48e7a: (30, 100, 0xf6cb23b8),  # journey
    0xfa9d4065: (0, 55, 0x2bfe3e58),  # devanity
    0xfc878c91: (0, 55, 0xdce3d960),  # sentinelclassic2
    0xfcfcb68b: (0, 45, 0x183a6592),  # cargobob
    0xfd128dfd: (0, 55, 0xa7f3ae94),  # vamos
    0xfdaebf27: (0, 55, 0xda5c6966, 0x186742c0),  # aleutian
    0xfe6d9e0b: (0, 55, 0x24c93ece),  # dominatorbuggy
    0xfefd644f: (30, 85, 0xcec05464),  # bison
    0xff2cd77b: (0, 55, 0xafa90497),  # bogan
}
