"""Fourth paint layer on parked vehicles without HQ models.

Require a complete saved layer in a verified base specification.
Only replace existing IDs. Preserve independent highlights, including
earlier selections. Exclude kit and inventory layouts.
"""

FINISH = '6791dbb5'
BASE = 'e2a9482f'
HIGHLIGHT = '68dbe4f2'
SLOTS = (FINISH, BASE, HIGHLIGHT)
TITLES = {FINISH: 'Paint 4 · finish', BASE: 'Paint 4 · base colour', HIGHLIGHT: 'Paint 4 · reflected highlight'}

PARENTS = frozenset((
    0x01001431, 0x0149a726, 0x01e1d966, 0x065aa600, 0x06cfa812, 0x07259033, 0x0964d648, 0x0ca83a08,
    0x0e86ae22, 0x10b9f4c7, 0x1132d570, 0x117ed2ff, 0x1443b526, 0x1728ea6c, 0x17a34651, 0x18376ebf,
    0x1851d85b, 0x1984a2f7, 0x1a38a161, 0x1cc19090, 0x1eb42426, 0x1f928d91, 0x2133b4cf, 0x218feffd,
    0x232c3ca5, 0x249d00ac, 0x2585646f, 0x26735585, 0x26c970ec, 0x27a29910, 0x2bbbe198, 0x2c10bf9e,
    0x2c58a993, 0x2c8cb179, 0x2d3e2823, 0x2e7d15b9, 0x2e8cc62c, 0x2eaeb651, 0x2f36d291, 0x2fde2883,
    0x30cf2056, 0x31011a63, 0x31316c86, 0x32f647a3, 0x3428acdb, 0x342e1bf9, 0x346f3ccb, 0x356067eb,
    0x362abda8, 0x36c9349b, 0x36eeb224, 0x38f3e4a4, 0x39312602, 0x396e0307, 0x39b9a0ce, 0x3ca48cd0,
    0x3cf0ca24, 0x3eaff1c5, 0x3f1eb7aa, 0x3f40074d, 0x3faf577b, 0x3fca752f, 0x404d278e, 0x43600744,
    0x43beeef5, 0x44e411ae, 0x45172385, 0x45aee369, 0x46629c1d, 0x47111439, 0x4784a840, 0x47b1dd74,
    0x47c5836b, 0x47d8b61b, 0x48feacdd, 0x4b03a6a1, 0x4b196e53, 0x4c0570b9, 0x4cc8f313, 0x4ce93f64,
    0x4dae9380, 0x4deaf235, 0x4e8bb2b2, 0x4f12676a, 0x514f58ec, 0x51500efd, 0x52a3f6e4, 0x536ca685,
    0x54b4b867, 0x5721c4fc, 0x57651a6a, 0x58218e50, 0x585680d0, 0x59746377, 0x5990a709, 0x599601fd,
    0x59ce98dc, 0x5b85c3f9, 0x5d9e21ca, 0x5dd1b21f, 0x5deedb0e, 0x5e7fdde4, 0x5ec61e24, 0x5f10e5a5,
    0x62a655c1, 0x63909d0b, 0x639d9174, 0x6770e33a, 0x67745b8a, 0x67a6bea5, 0x67ff847a, 0x68c089f2,
    0x69c2a4f8, 0x6a1e83c0, 0x6c924103, 0x6dd5125c, 0x6f3d88ae, 0x702128f8, 0x70664773, 0x73135938,
    0x73468c9d, 0x73eee962, 0x7419b187, 0x74dbfbc4, 0x7569733c, 0x7a900566, 0x7af3298d, 0x7b1acbdf,
    0x7ba6b135, 0x7ccaf49c, 0x7d787491, 0x7ffe857c, 0x816aa04b, 0x81f2f6ea, 0x826ad942, 0x843ee82a,
    0x8511ea22, 0x859cb80b, 0x87641314, 0x89a3db38, 0x89e0c48f, 0x89e39d94, 0x8b146c0d, 0x8c79e413,
    0x8ca88fd8, 0x8d8e859e, 0x8d9683a5, 0x8f6a43a6, 0x9087c5c2, 0x90e9892a, 0x91190fa2, 0x95306f4b,
    0x967b74a7, 0x98833252, 0x990e884c, 0x994c6bda, 0x9dc36949, 0x9e172411, 0x9e920f7d, 0x9efc21cf,
    0x9fc178a2, 0xa04260ec, 0xa07a6ffc, 0xa09665ff, 0xa0b199bd, 0xa276b6a2, 0xa27b628a, 0xa2e11a44,
    0xa38f1b97, 0xa3b864b8, 0xa4179310, 0xa494bb2a, 0xa5335c8d, 0xa669b8ec, 0xa6f14c32, 0xa86618a8,
    0xa8bbc45b, 0xa8c73c2a, 0xa9d503fd, 0xab8f37f1, 0xabe22fe2, 0xac8c4be0, 0xaf36f3bf, 0xafa21a9c,
    0xb06b8e0d, 0xb0777b9a, 0xb1ca32c5, 0xb1f46c18, 0xb1f751ee, 0xb31671bb, 0xb48a278b, 0xb5035a42,
    0xb5a77fba, 0xb98426f2, 0xbb3d3243, 0xbc07cac4, 0xbc8e2b32, 0xbc8e7004, 0xbdf0d12f, 0xbe9df279,
    0xc1ebc6ca, 0xc24d5184, 0xc52613a1, 0xc54e7359, 0xc574bdff, 0xc5c69856, 0xc661d4ef, 0xc730eae5,
    0xc9d5b490, 0xcb8c090e, 0xcbd18223, 0xd128409f, 0xd34eaffd, 0xd3c4d000, 0xd4f5123f, 0xd5b753f8,
    0xd6255176, 0xd7873e8c, 0xd84f8b2f, 0xdab8bad5, 0xdbce7ac0, 0xdc09a1ad, 0xdfbdbec0, 0xdfecc070,
    0xe0ce81b3, 0xe11ff508, 0xe1c49656, 0xe250b6ff, 0xe30dafd0, 0xe4a6cba8, 0xe5923f51, 0xea74c394,
    0xee3bc21b, 0xeeb1d06e, 0xeed89621, 0xeefcc88a, 0xf17ab9be, 0xf3bf7feb, 0xf434edc6, 0xf558809a,
    0xf56e7d96, 0xf60b0cbd, 0xf75256fc, 0xf7972973, 0xf8225d74, 0xf82d8848, 0xf911a3e8, 0xf9276b99,
    0xf97c9cc8, 0xfa175f9e, 0xfa8cb2f2, 0xfb4c30f3, 0xfd186b59, 0xfd55cac8, 0xfd5a426b, 0xfdb853f7,
    0xff156055, 0xff1f7f9d, 0xff4207fb, 0xffab2103,
))

PAIR_ITEMS = frozenset((
    0x024cc18e, 0x03cbf61d, 0x0482029b, 0x04e06848, 0x060f8f69, 0x067eae42, 0x06895989, 0x074dd848,
    0x07542ba7, 0x084df392, 0x086b2076, 0x0a75641d, 0x0a98af51, 0x0baed76b, 0x0c48e287, 0x0e693b0b,
    0x0fa5f528, 0x111a6bff, 0x12062745, 0x121f4fe9, 0x143f89b7, 0x14d35c9c, 0x170b07de, 0x18eda1a3,
    0x18eef6e3, 0x197ba9d8, 0x1a65494b, 0x1ac1cca1, 0x1adc52b0, 0x1ade31ac, 0x1bdf7259, 0x1cde42f5,
    0x1e6de1a7, 0x1f83bf95, 0x2078f940, 0x23917f89, 0x23d4a595, 0x241026a3, 0x24aa4833, 0x2604abf4,
    0x2647d5a2, 0x28140b9f, 0x28870f8f, 0x29c40a4b, 0x2ad07136, 0x2aee17a7, 0x2d32cc5e, 0x2e05dede,
    0x2ebd178c, 0x2ed04715, 0x3080a943, 0x30c7ace3, 0x32b633d8, 0x341e502d, 0x341f3334, 0x34568dc8,
    0x34ba36ff, 0x34bfb52e, 0x35b891ac, 0x36105f5e, 0x3689ea30, 0x36d04a1d, 0x373e4d24, 0x3767fb4d,
    0x390796f4, 0x3ad1bfc0, 0x3b020578, 0x3b9380f3, 0x3e3bcef2, 0x41d5e6d4, 0x41fad09a, 0x45b3a347,
    0x46c965aa, 0x473e6a4c, 0x479905a0, 0x4931d18a, 0x49ff5363, 0x4a20587a, 0x4a329ce5, 0x4bb53125,
    0x4c07016c, 0x4dc905da, 0x4fdd1ecd, 0x5038fe2c, 0x507bf801, 0x50abf6d1, 0x51f4c13f, 0x53398394,
    0x54873050, 0x54cd96f4, 0x5a587152, 0x5b2b69dc, 0x5c3b43f7, 0x5d9f4765, 0x5e9e2540, 0x5ebb4e7e,
    0x614ecb2b, 0x62535b59, 0x62e7ebc1, 0x6386f158, 0x63d6257d, 0x642130b3, 0x67871897, 0x6835fe4a,
    0x68770c11, 0x69a9d9ef, 0x6b089fa4, 0x6b519936, 0x6bca90b0, 0x6d5711a7, 0x6dbd44bb, 0x6e95936b,
    0x6f7b1524, 0x727ae9c3, 0x734cad9f, 0x742510f8, 0x774d5787, 0x7816809f, 0x781d405b, 0x78615ea8,
    0x7a0579d4, 0x7abb590f, 0x7bb4409a, 0x7d4d8752, 0x7d8c72a3, 0x7f350603, 0x816e98b2, 0x830a3cc0,
    0x837bc078, 0x846ea48b, 0x85b8a888, 0x86610b65, 0x86d7ae61, 0x899ef70a, 0x8b593e37, 0x8c61eb2c,
    0x8db1c26f, 0x8ddb7761, 0x9389ed32, 0x953e5264, 0x955956a2, 0x95865b3d, 0x96406a9f, 0x96615dc1,
    0x96c59c1b, 0x97f03c14, 0x98f021d9, 0x998baa50, 0x99a4517d, 0x9a2b4d6d, 0x9d81929a, 0x9ee5bd55,
    0x9f9cc95d, 0xa0bd9b13, 0xa0f1b312, 0xa3ba77b1, 0xa51bb932, 0xa543408d, 0xa65bff57, 0xa8019126,
    0xa810377a, 0xa85d143f, 0xa8846726, 0xa898004a, 0xac0552cd, 0xac62f35d, 0xadf689c6, 0xaea18e88,
    0xaf036f51, 0xafa027d3, 0xb04e590c, 0xb2365ac5, 0xb23adc36, 0xb3b9b4ca, 0xb3c66817, 0xb8b9fd0e,
    0xbb93c9ed, 0xbbe7dba5, 0xbbea8798, 0xbe8879c5, 0xbeed0bae, 0xbfb5e24a, 0xc1a08a52, 0xc1cc5fa6,
    0xc2fd208c, 0xc40eb36f, 0xc5c13c55, 0xc6655967, 0xc6785ca2, 0xc68d4c7d, 0xc7b86841, 0xc7df6043,
    0xc9cdfc0e, 0xcb39b87b, 0xcb55b65c, 0xcc56eda4, 0xcc5fb3ba, 0xcc7d2d10, 0xce0eb3bd, 0xce637fc3,
    0xcf26d158, 0xd05d67e5, 0xd2ed942f, 0xd3d4d400, 0xd3fb1a0d, 0xd5db539d, 0xd6a29058, 0xd73ae4b7,
    0xd78c5aaf, 0xd858553c, 0xd924280c, 0xda19f152, 0xda2cfdb7, 0xdaf0ed34, 0xdca804d9, 0xdd5bbc32,
    0xddbf504e, 0xddf9671e, 0xde035f81, 0xdeb14f88, 0xdedca2c5, 0xdf3c3636, 0xe0a3b68c, 0xe0ccd834,
    0xe11fa733, 0xe3cc3218, 0xe3da661f, 0xe3e5096b, 0xe645c767, 0xe679795e, 0xe766717d, 0xe7aa7f9b,
    0xe8262935, 0xe84561ff, 0xe8d23b92, 0xea252a62, 0xeb944607, 0xf078bf5c, 0xf0bfcd47, 0xf1b09c29,
    0xf4c8a111, 0xf5dcf1e7, 0xf71f0359, 0xf85d57e2, 0xf8849c46, 0xfaa4ba57, 0xfb8ba2be, 0xfd200c47,
    0xfe907b4a, 0xfe9e41c1,
))

PARENT_IDS = tuple('%08x' % w for w in sorted(PARENTS))

# Model, exact specification, accepted words in each layer component,
# and the index of the first new option for each extended list.
MODELS = {
    0x02e19879: (0x1f1fc479, {  # tiptruck
        FINISH: (0x94c04466,),
        BASE: (0x3de3284b, 0xb6831b62),
        HIGHLIGHT: (0xa93ca54f, 0xd8882d17),
    }, {BASE: 0, HIGHLIGHT: 0}),
    0x0a90ed5c: (0xac7440a2, {  # phantom3
        FINISH: (0x94c04466,),
        BASE: (0x88ecaf9e, 0xb6831b62, 0xfffdfbbb),
        HIGHLIGHT: (0x0b408cf7, 0x3e4c14ae, 0xd8882d17),
    }, {BASE: 0, HIGHLIGHT: 0}),
    0x21eee87d: (0x975cd01f, {  # packer
        FINISH: (0x94c04466,),
        BASE: (0x5a9322dc, 0xcbedff36, 0xfffdfbbb, 0xf53403d1),
        HIGHLIGHT: (0x0b408cf7, 0x4af335af, 0xedf2ac40, 0x639d8ae5),
    }, {BASE: 3, HIGHLIGHT: 3}),
    0x270b486f: (0x1518755b, {  # bombora
        FINISH: (0x94c04466,),
        BASE: (0x3de3284b, 0xc47597f9, 0xb6831b62, 0xf53403d1),
        HIGHLIGHT: (0xa754aca4, 0xa93ca54f, 0x639d8ae5, 0xd8882d17),
    }, {BASE: 2, HIGHLIGHT: 2}),
    0x2954a08a: (0xb9befc06, {  # iota
        FINISH: (0x9438ce08, 0x94c04466),
        BASE: (0x2cb79d89, 0x3de3284b, 0x80f50643, 0xba389a28, 0xfa315f54, 0xf53403d1),
        HIGHLIGHT: (0x3589bbd2, 0x47363c7c, 0xa86b4966, 0xa93ca54f, 0xd66da9aa, 0x639d8ae5),
    }, {FINISH: 0, BASE: 5, HIGHLIGHT: 5}),
    0x2a54c47d: (0x96dec03f, {  # supervolito
        FINISH: (0x9438ce08, 0x94c04466, 0xe5b22796),
        BASE: (0x18ed2048, 0x9c17668c, 0xb6831b62, 0xba353b84, 0xcd232200, 0xd9444619, 0xf7a4905e, 0x6d9de6ae),
        HIGHLIGHT: (0x7cf38a13, 0x7fd42636, 0x8bca3e86, 0x90cedbf1, 0xc3e692c9, 0xd6bdacef, 0xd8882d17, 0x08d64357),
    }, {BASE: 7, HIGHLIGHT: 7}),
    0x2a72beab: (0xf2ca45bb, {  # trailersmall
        FINISH: (0x10c5820e, 0x76b9942b, 0x94c04466),
        BASE: (0x910d22be, 0xd282ba9b, 0xf7a4905e, 0xfc966e0e),
        HIGHLIGHT: (0x27121983, 0x48ce3287, 0x8bca3e86, 0x7940efd0),
    }, {BASE: 3, HIGHLIGHT: 3}),
    0x32b91ae8: (0x133b5da6, {  # biff
        FINISH: (0x9438ce08, 0x94c04466),
        BASE: (0x045996cd, 0x3de3284b, 0x84c35615),
        HIGHLIGHT: (0x680bccc7, 0x766d5c31, 0xa93ca54f),
    }, {FINISH: 0}),
    0x32e37f93: (0xbea7203b, {  # airgator
        FINISH: (0x94c04466,),
        BASE: (0x482f3226, 0xb6831b62),
        HIGHLIGHT: (0x56d78909, 0xd8882d17),
    }, {BASE: 0, HIGHLIGHT: 0}),
    0x35ed670b: (0xead13a83, {  # mule
        FINISH: (0x9438ce08, 0x94c04466),
        BASE: (0x3de3284b, 0x715fd87b, 0xd282ba9b, 0xda29d896, 0xfffdfbbb, 0x88ecaf9e),
        HIGHLIGHT: (0x0b408cf7, 0x1ca3ba07, 0x48ce3287, 0xa93ca54f, 0xcb6b25c8, 0x3e4c14ae),
    }, {FINISH: 0, BASE: 5, HIGHLIGHT: 5}),
    0x375e35b9: (0xebfd24d5, {  # furrowtc2350
        FINISH: (0x76b9942b, 0x94c04466),
        BASE: (0xb6831b62, 0xda29d896),
        HIGHLIGHT: (0xcb6b25c8, 0xd8882d17),
    }, {FINISH: 0, BASE: 0, HIGHLIGHT: 0}),
    0x3c8e7b9d: (0x9c6d8c2d, {  # train
        FINISH: (0x94c04466, 0x010d7ced, 0x5a0289ca, 0x9d82d9ba, 0xd62841c3),
        BASE: (0xfa315f54,),
        HIGHLIGHT: (0xa86b4966,),
    }, {FINISH: 1}),
    0x3d8bfbdc: (0x7112730e, {  # trailerbox
        FINISH: (0x2caa6afb, 0x94c04466),
        BASE: (0x3de3284b, 0xc4757933),
        HIGHLIGHT: (0xa93ca54f, 0xbf4cc4ee),
    }, {FINISH: 0}),
    0x44623884: (0x01e9ad4f, {  # caddy
        FINISH: (0x9438ce08, 0x94c04466),
        BASE: (0x28e5ea1d, 0x2cb79d89, 0x372301f3, 0x3de3284b, 0xb6831b62, 0xf53403d1),
        HIGHLIGHT: (0x3589bbd2, 0x8e3ca8e4, 0xa93ca54f, 0xe16d0de4, 0x639d8ae5, 0xd8882d17),
    }, {FINISH: 0, BASE: 4, HIGHLIGHT: 4}),
    0x5a82f9ae: (0xd05ceb56, {  # hauler
        FINISH: (0x9438ce08, 0x94c04466),
        BASE: (0x174812cc, 0x3ce5cce7, 0xcd232200),
        HIGHLIGHT: (0x0736cd77, 0x7aba5461, 0x7fd42636),
    }, {FINISH: 0}),
    0x6827cf72: (0xde7b4163, {  # stockade
        FINISH: (0x10c5820e, 0x2caa6afb, 0x94c04466),
        BASE: (0x3de3284b, 0xb6831b62),
        HIGHLIGHT: (0xa93ca54f, 0xd8882d17),
    }, {FINISH: 2, BASE: 0, HIGHLIGHT: 0}),
    0x7c034b63: (0x61803094, {  # metromule
        FINISH: (0x94c04466,),
        BASE: (0x482f3226, 0xb6831b62),
        HIGHLIGHT: (0x56d78909, 0xd8882d17),
    }, {BASE: 0, HIGHLIGHT: 0}),
    0x9a5b1dcc: (0x2f0cab8f, {  # rubble
        FINISH: (0x60d778e7, 0x9438ce08, 0x94c04466),
        BASE: (0x18ed2048, 0x3de3284b, 0x76c5aebe, 0x910d22be, 0xa0c98af9, 0xaf3a8f6a, 0xc4f16a96, 0xcbedff36, 0xfa315f54, 0xfffdfbbb),
        HIGHLIGHT: (0x0b408cf7, 0x13a9ac86, 0x27121983, 0x380fd407, 0x4af335af, 0x52319b8b, 0x7c77d901, 0x90cedbf1, 0xa86b4966, 0xa93ca54f),
    }, {FINISH: 2}),
    0x9c46d824: (0xe63a8533, {  # mb210
        FINISH: (0x9438ce08, 0x94c04466),
        BASE: (0x3de3284b, 0xd282ba9b, 0xb6831b62),
        HIGHLIGHT: (0x48ce3287, 0xa93ca54f, 0xd8882d17),
    }, {FINISH: 0, BASE: 2, HIGHLIGHT: 2}),
    0xa5be6c3c: (0xe8690b0a, {  # bison4
        FINISH: (0x94c04466, 0xd4d6e739),
        BASE: (0x5a9322dc, 0xb6831b62),
        HIGHLIGHT: (0xd8882d17, 0xedf2ac40),
    }, {FINISH: 0, BASE: 0, HIGHLIGHT: 0}),
    0xb12314e0: (0xfc6a76cb, {  # towtruck
        FINISH: (0x9438ce08, 0xef4c7845, 0x94c04466),
        BASE: (0x2cb79d89, 0x3de3284b, 0xb6831b62),
        HIGHLIGHT: (0x3589bbd2, 0xa93ca54f, 0xd8882d17),
    }, {FINISH: 2, BASE: 0, HIGHLIGHT: 0}),
    0xb79c1bf5: (0x57c265a6, {  # shamal
        FINISH: (0x94c04466,),
        BASE: (0x3de3284b, 0x42553ecd, 0x910d22be, 0xb6831b62),
        HIGHLIGHT: (0x27121983, 0xa93ca54f, 0xe749c36b, 0xd8882d17),
    }, {BASE: 3, HIGHLIGHT: 3}),
    0xc50e1fdc: (0xc8bf48a5, {  # yakuruna
        FINISH: (0x94c04466,),
        BASE: (0x3de3284b, 0x66e5a947),
        HIGHLIGHT: (0xa93ca54f, 0xd0c728cd),
    }, {BASE: 0, HIGHLIGHT: 0}),
    0xcd935ef9: (0x22a64c84, {  # ripley
        FINISH: (0x35d2a0e0, 0x94c04466),
        BASE: (0x3de3284b, 0x5a9322dc, 0xf53403d1),
        HIGHLIGHT: (0xa93ca54f, 0xedf2ac40, 0x639d8ae5),
    }, {FINISH: 0, BASE: 2, HIGHLIGHT: 2}),
    0xd4ae63d9: (0xe40f7042, {  # seasparrow
        FINISH: (0x10c5820e, 0x94c04466, 0xd4d6e739),
        BASE: (0x3de3284b, 0x52ef9d22, 0x174812cc),
        HIGHLIGHT: (0x9c09626f, 0xa93ca54f, 0x7aba5461),
    }, {BASE: 2, HIGHLIGHT: 2}),
    0xdff0594c: (0x2df9b0aa, {  # caddy2
        FINISH: (0x94c04466,),
        BASE: (0x9b4d1634, 0xdbbdd9d9, 0xb6831b62),
        HIGHLIGHT: (0xa403d401, 0xd1a1d64c, 0xd8882d17),
    }, {BASE: 2, HIGHLIGHT: 2}),
    0xe5ba6858: (0x03127ce8, {  # blazer4
        FINISH: (0x9438ce08, 0x94c04466, 0xd4d6e739),
        BASE: (0xb6831b62, 0xba353b84),
        HIGHLIGHT: (0x7cf38a13, 0xd8882d17),
    }, {BASE: 0, HIGHLIGHT: 0}),
}

LABELS = {
    '010d7ced': 'Stainless Steel',
    '08d64357': 'HQ #4B5056 · Reflection references differ',
    '0b408cf7': 'Harbor Grey · HQ #E6E5E2 · Palette #D8D6D0/#E6E5E2 · Reflection references differ',
    '10c5820e': 'Matte Metallic · Factory finish · Source values differ',
    '174812cc': 'Brilliant Silver · HQ #B4B4B4',
    '18ed2048': 'Dark Blue · HQ #10214A',
    '1ca3ba07': 'Pure Black · HQ #464646 · Reflection references differ',
    '27121983': 'Silver · HQ #999BA0 · Reflection references differ',
    '28e5ea1d': 'Lime · HQ #6EB800 · Palette #568F00',
    '2caa6afb': 'Matte Solid · Factory finish · Source values differ',
    '2cb79d89': 'Quartz Grey · HQ #858585',
    '3589bbd2': 'Quartz Grey · HQ #858585 · Reflection references differ',
    '35d2a0e0': 'Coated metal, rough 2 · Factory finish · Source values differ',
    '372301f3': 'Ultra Blue · HQ #0E316D · Palette #28529B',
    '3de3284b': 'Off White · HQ #C3C3C3 · Palette #D8D8D8/#E6E6E6',
    '3e4c14ae': 'Red · HQ #9E0000 · Reflection references differ',
    '42553ecd': 'Steel Blue · HQ #5F6E7C',
    '47363c7c': 'Nautical Blue · HQ #375871 · Reflection references differ',
    '482f3226': 'Honey Yellow · HQ #E6A216',
    '48ce3287': 'Rhino Grey · HQ #BEBEBE · Reflection references differ',
    '4af335af': 'Cloud Grey · HQ #B2B2B7 · Reflection references differ',
    '52ef9d22': 'Tanker Grey White · HQ #AFAFAF',
    '56d78909': 'Honey Yellow · HQ #E6A216 · Reflection references differ',
    '5a0289ca': 'Steel',
    '5a9322dc': 'Desert Brown · HQ #9E8868',
    '60d778e7': 'Coated metal, satin 2 · Factory finish · Source values differ',
    '639d8ae5': 'White · HQ #D9D9D9 · Palette #D8D8D8/#D9D9D9 · Reflection references differ',
    '66e5a947': 'Bold Blue · HQ #2058C5',
    '6d9de6ae': 'HQ #323B47 · Palette #4B5056',
    '715fd87b': 'Pure Black · HQ #1F1F1F · Palette #464646',
    '76b9942b': 'Default',
    '7940efd0': 'Ash Grey · HQ #4F4B49 · Reflection references differ',
    '7aba5461': 'Brilliant Silver · HQ #B4B4B4 · Reflection references differ',
    '7cf38a13': 'HQ #808181 · Reflection references differ',
    '7fd42636': 'Ink Black · HQ #464444 · Reflection references differ',
    '80f50643': 'Prussian Blue · HQ #293851 · Palette #344561',
    '88ecaf9e': 'Red · HQ #9E0000',
    '8bca3e86': 'Steel Grey · HQ #515459 · Reflection references differ',
    '8e3ca8e4': 'Lime · HQ #568F00 · Reflection references differ',
    '90cedbf1': 'Dark Blue · HQ #10214A · Reflection references differ',
    '910d22be': 'Silver · HQ #6F7278 · Palette #999BA0',
    '9438ce08': 'Metallic · Factory finish · Source values differ',
    '94c04466': 'Gloss',
    '9b4d1634': 'Electric Blue · HQ #0CA7C3 · Palette #0FB1AE',
    '9c09626f': 'Tanker Grey White · HQ #AFAFAF · Reflection references differ',
    '9c17668c': 'Space Blue · HQ #153951 · Palette #225475',
    '9d82d9ba': 'Chrome',
    'a403d401': 'Sea Green · HQ #034C45 · Reflection references differ',
    'a754aca4': 'Pure White · HQ #FFFFFF · Reflection references differ',
    'a86b4966': 'HQ #BAB8B8 · Reflection references differ',
    'a93ca54f': 'Off White · HQ #E6E6E6 · Palette #D8D8D8/#E6E6E6 · Reflection references differ',
    'b6831b62': 'Black · HQ #0D0D0D · Palette unknown',
    'ba353b84': 'HQ #808181',
    'ba389a28': 'Nautical Blue · HQ #284357 · Palette #375871',
    'c3e692c9': 'Graphite Black · HQ #494949 · Reflection references differ',
    'c47597f9': 'Pure White · HQ #FFFFFF',
    'cb6b25c8': 'Forest Green · HQ #454E41 · Reflection references differ',
    'cbedff36': 'Cloud Grey · HQ #B2B2B7',
    'cd232200': 'Ink Black · HQ #262626 · Palette #464444',
    'd0c728cd': 'Bold Blue · HQ #2058C5 · Reflection references differ',
    'd1a1d64c': 'Electric Blue · HQ #0FB1AE · Reflection references differ',
    'd282ba9b': 'Rhino Grey · HQ #BEBEBE',
    'd4d6e739': 'Satin Solid · Factory finish · Source values differ',
    'd62841c3': 'Gloss 2',
    'd66da9aa': 'Prussian Blue · HQ #344561 · Reflection references differ',
    'd6bdacef': 'Space Blue · HQ #225475 · Reflection references differ',
    'd8882d17': 'Black · HQ #0D0D0D · Palette unknown · Reflection references differ',
    'd9444619': 'Graphite Black · HQ #232323 · Palette #494949',
    'da29d896': 'Forest Green · HQ #113B00 · Palette #454E41',
    'dbbdd9d9': 'Sea Green · HQ #00403A · Palette #034C45',
    'e16d0de4': 'Ultra Blue · HQ #28529B · Reflection references differ',
    'e749c36b': 'Steel Blue · HQ #5F6E7C · Reflection references differ',
    'edf2ac40': 'Desert Brown · HQ #9E8868 · Reflection references differ',
    'ef4c7845': 'Coated metal, smooth · Factory finish · Source values differ',
    'f53403d1': 'White · HQ #D7D7D7 · Palette #D8D8D8/#D9D9D9',
    'f7a4905e': 'Steel Grey · HQ #515459',
    'fa315f54': 'HQ #B8B8B8 · Palette #BAB8B8',
    'fc966e0e': 'Ash Grey · HQ #4F4B49',
    'fffdfbbb': 'Harbor Grey · HQ #CDCDCD · Palette #D8D6D0/#E6E5E2',
}

COLORS = {
    '08d64357': '4b5056',
    '0b408cf7': 'e6e5e2',
    '174812cc': 'b4b4b4',
    '18ed2048': '10214a',
    '1ca3ba07': '464646',
    '27121983': '999ba0',
    '28e5ea1d': '6eb800',
    '2cb79d89': '858585',
    '3589bbd2': '858585',
    '372301f3': '0e316d',
    '3de3284b': 'c3c3c3',
    '3e4c14ae': '9e0000',
    '42553ecd': '5f6e7c',
    '47363c7c': '375871',
    '482f3226': 'e6a216',
    '48ce3287': 'bebebe',
    '4af335af': 'b2b2b7',
    '52ef9d22': 'afafaf',
    '56d78909': 'e6a216',
    '5a9322dc': '9e8868',
    '639d8ae5': 'd9d9d9',
    '66e5a947': '2058c5',
    '6d9de6ae': '323b47',
    '715fd87b': '1f1f1f',
    '7940efd0': '4f4b49',
    '7aba5461': 'b4b4b4',
    '7cf38a13': '808181',
    '7fd42636': '464444',
    '80f50643': '293851',
    '88ecaf9e': '9e0000',
    '8bca3e86': '515459',
    '8e3ca8e4': '568f00',
    '90cedbf1': '10214a',
    '910d22be': '6f7278',
    '9b4d1634': '0ca7c3',
    '9c09626f': 'afafaf',
    '9c17668c': '153951',
    'a403d401': '034c45',
    'a754aca4': 'ffffff',
    'a86b4966': 'bab8b8',
    'a93ca54f': 'e6e6e6',
    'b6831b62': '0d0d0d',
    'ba353b84': '808181',
    'ba389a28': '284357',
    'c3e692c9': '494949',
    'c47597f9': 'ffffff',
    'cb6b25c8': '454e41',
    'cbedff36': 'b2b2b7',
    'cd232200': '262626',
    'd0c728cd': '2058c5',
    'd1a1d64c': '0fb1ae',
    'd282ba9b': 'bebebe',
    'd66da9aa': '344561',
    'd6bdacef': '225475',
    'd8882d17': '0d0d0d',
    'd9444619': '232323',
    'da29d896': '113b00',
    'dbbdd9d9': '00403a',
    'e16d0de4': '28529b',
    'e749c36b': '5f6e7c',
    'edf2ac40': '9e8868',
    'f53403d1': 'd7d7d7',
    'f7a4905e': '515459',
    'fa315f54': 'b8b8b8',
    'fc966e0e': '4f4b49',
    'fffdfbbb': 'cdcdcd',
}

def _complete(words, allowed):
    import garagefactory as gf
    if not PARENTS.isdisjoint(words):
        return False
    for slot in SLOTS:
        present = [w for w in words if w in gf.GROUPS[slot]]
        if len(present) != 1 or present[0] not in allowed[slot]:
            return False
    return True


def available(model, spec, words, children, slots):
    import garagefactory as gf
    entry = MODELS.get(model)
    if not entry or entry[0] != spec or not _complete(words, entry[1]):
        return {}
    for row in children:
        item = row['item']
        if row['slot'] in slots or item in PARENTS or item in PAIR_ITEMS:
            return {}
        if any(item in gf.GROUPS[s] or item in gf.ITEMS[s] for s in SLOTS):
            return {}
    return {s: entry[1][s] for s in entry[2]}


def affected(model, swap):
    entry = MODELS.get(model)
    if not entry:
        return False
    touched = set(swap['put']) | set(swap['drop'])
    return any(touched.intersection(entry[1][s][start:]) for s, start in entry[2].items())


def valid(model, original, swap, changed):
    import garagefactory as gf
    if not original or swap.get('rows') or not _complete(changed, MODELS[model][1]):
        return False
    for s in SLOTS:
        selected = [w for w in swap['put'] if w in gf.GROUPS[s]]
        if selected and [w for w in changed if w in gf.GROUPS[s]] != selected:
            return False
    return True


def describe(available, titles, names, colors):
    for slot, ids in available.items():
        titles[slot] = TITLES[slot]
        for word in ids:
            key = '%08x' % word
            names[key] = LABELS[key]
            if key in COLORS:
                colors[key] = COLORS[key]
