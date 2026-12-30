# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Hairstyles and beards the game's own characters wear that no barber sells and hairdata.py doesn't list: whose body
they are for and a name. Written by tools/gen_hairkits.py: see there."""

HAIR = {
    'lucia': {
        'Afro puff, curly (collarbone length), style 0 (NPC)': '0d0c4602 4fdf7267 8e0d48fa a72f0fa9 aa693ad6 d7560a51',
        'Afro puff, curly (shoulder length), style 0 (NPC)': '0379fe70 1912ec6a 63fd9682 7b0571e4 8325c822 85a8fb3c 96394884 b3309359 b99c0e05 e4d4f6d1',
        'Afro puff, curly (shoulder length), style 2 (NPC)': '720a3219',
        'Afro puff, curly (shoulder length), style 4 (NPC)': '5985ee32 97452a61 dbe0c086',
        'Afro, braided (long), style 7 (NPC)': '6e5004fb f40c715f',
        'Afro, curly (chin length), style 15 (NPC)': '0d26eb06 e634721f fba87ca7',
        'Afro, curly (very short), style 0 (NPC)': '020eceab 049dfa21 2347f4a7 282e6256 308751f3 39d7bc5d 4d621498 513687e8 bf975e40 cb112b33 cf8a5a11 '
            'de91555c e72bdaaf ef1908d4 f6e45eae',
        'Bob, curly (ear length), style 19 (NPC)': 'b1fe74d5',
        'Bob, curly (short), style 24 (NPC)': 'd930f6bf',
        'Bob, curly (shoulder length), style 12 (NPC)': 'd75a2a4d',
        'Bob, straight (chin length), style 0 (NPC)': '05224a81 37199b3a 3d0ba95a 47c0b520 71911d11 96ffdd4d a46b74d7 bd8c7927 d344135f d5fb187f eabe9d0c '
            'ee615bf8',
        'Bob, straight (chin length), style 1 (NPC)': 'efee5a3d',
        'Bob, straight (chin length), style 2 (NPC)': '024be8e7 1000844c 1103951d 1f4531a0 34e65ce2 4634ff7f 4f3c9522 64163d36 7f8bf421 87968436 9d5fafc8 '
            'a9ab466a b69063b0 bdd667cd cb2ffaa8 cd9d0e4d d8109471 dc3dab8e ef0e512f f38a4b64 f69ee3e8',
        'Bob, straight (chin length), style 7, fringe 1 (NPC)': '1aa2cd9f b41c6862',
        'Bob, straight (shoulder length), style 0 (NPC)': '184af2ec ebfaec96',
        'Bob, straight (shoulder length), style 1 (NPC)': '32888fe4 800f961c 8eba3371 adbf865c b22d0f2b c55cb696 c58e5dfa',
        'Bob, straight (shoulder length), style 16 (NPC)': '0e77973c 3d9a9460 50733ccc 5ffaf307 83e81989 8abb77a8 95a458cf 96c835aa eb3053e4',
        'Bob, straight (very long), style 0 (NPC)': 'a6a9a0ac b812023a eb6b68ec',
        'Bob, wavy (ear length), style 25 (NPC)': 'b4c808cc ee6c712e',
        'Bob, wavy (shoulder length), style 0 (NPC)': '3eff8812 ab4183e2',
        'Bob, wavy (shoulder length), style 15 (NPC)': '0c59358c 793ef115 e0e9d730 ff24e274',
        'Bob, wavy (shoulder length), style 6 (NPC)': 'da1c2445',
        'Box braids, braided (very long), style 1 (NPC)': '08c87562 0b631050 8722e103 8fa57f25',
        'Bun, curly (short), style 3 (NPC)': '32cd28cf',
        'Bun, curly (shoulder length), style 23 (NPC)': '4f50c913',
        'Bun, straight (chin length), style 14 (NPC)': '28f7ec9a 68081e19',
        'Bun, straight (chin length), style 18 (NPC)': '4bf0b4c1 95a16d86 a86cdbd5',
        'Bun, straight (collarbone length), style 1 (NPC)': '3fc4b6e2 64fe8159 76cc24f4 c85dc816 ef8985de',
        'Bun, straight (shoulder length), style 20 (NPC)': '7df51d74',
        'Bun, straight (shoulder length), style 24 (NPC)': '47df9cee 8f29141d c97a8416 d530b2c7 eaeede43',
        'Bun, wavy (collarbone length), style 1 (NPC)': '024914b8 0b8cec2e 29876da3 37bc807a 4cf32a0b 5fa9cf78 6a0c2923 71d8f3d6 87d059e0 965101b8 a807a525 '
            'df84dd98 e7f752cb f04170ad f9df48d3',
        'Bun, wavy (long), style 9 (NPC)': '1fd4854a 3243d622 38a71033 465039c2 57a9c9c0 5c889b8c 5d4a9973 701f76d8 70710fab 83afc94e 88b02022 '
            '8cecf02d 95eb2e34 98cf68bc 9a2205b5 a226ae63 a726d028 a7d8748e bf9d8dfc d1254132 d57106fd da4c31e2',
        'Bun, wavy (shoulder length), style 4 (NPC)': '099ddf76 133d5fd1 38d2bde3 c16acf11 db3f82ba',
        'Buzz cut, straight (very short), style 6 (NPC)': '0400c305 182ce289 1b534700 3672a27b 395e71b2 3d9ff633 3fb2307f 46c12f6f 4fb50911 589f6a7e 5a0973c4 '
            '67c23c7b 69023e23 893cefc8 a238d55d ae52638e bea62f79 dd764c3a ddec8524 f2b12a95 faa80a68 fb8c110f '
            'fde6f86b',
        'Cornrows, braided (collarbone length), style 4 (NPC)': '856aa7a9',
        'Cornrows, braided (collarbone length), style 6 (NPC)': 'cb70d94f',
        'Cornrows, braided (collarbone length), style 9 (NPC)': '9e11f34e ea65fc96 fc730122',
        'Cornrows, braided (long), style 15 (NPC)': 'a26140ad',
        'Cornrows, braided (long), style 2 (NPC)': 'b449d789',
        'Cornrows, braided (very long), style 5 (NPC)': '48046a85 aa07a0fc',
        'Cornrows, curly (short), style 7 (NPC)': '9c95791f',
        'Cornrows, straight (collarbone length), style 0 (NPC)': 'ee2977b3',
        'Curtains, straight (shoulder length), style 1 (NPC)': 'cfabcda4',
        'Dreadlocks, braided (collarbone length), style 8 (NPC)': '3beecee1 49df6ac2 64eaa0d8 92af8029 a516a163 e6b22465',
        'Dutch braid, wavy (long), style 1 (NPC)': '281f07b5 4083387d 4dc95309 5a1e6bab 5ce7f146 62c9fb96 72bc9b7b 7a20abab 813817f8 9eb6f36f a66082c2 '
            'b5237ef1 c75de30d e6cd55e2 ebe70f3e ef2595c3',
        'French braid, straight (chin length), style 2 (NPC)': '150a6f6c 1cfe4697 6834ae2b',
        'French braid, straight (collarbone length), style 0 (NPC)': '408eb235',
        'Half bun, braided (long), style 1 (NPC)': '30c621fd 9d7e540d f4e4fb29',
        'Half bun, wavy (chin length), style 4 (NPC)': 'f116b600',
        'Half bun, wavy (very long), style 3 (NPC)': '0d9e8615 879b59da 8dd18022 e8f38cf1',
        'Knot, braided (shoulder length), style 0 (NPC)': '19443acb',
        'Lob, straight (collarbone length), style 20 (NPC)': 'c3bf63d0 efc00420',
        'Lob, straight (collarbone length), style 6 (NPC)': '46207c94 7fe52293',
        'Lob, straight (long), style 18 (NPC)': '05085ac3 05a86a6b 063a969c 0bb6cb69 16f03509 1b433107 1f251ffa 27eaae3c 2b487876 374b4d78 416e38df '
            '5452d928 5ac29c02 6504f926 6874288d 6ae4787c 6b45a089 759da82d 7d22ef18 7f548b9d 8b721568 8f2237af '
            '964ec3d5 9acf69d0 9d5c5fdd a27d6925 b0e97f9c ba93b22d bf6d03ef c0b50402 cff2e9e2 d340732e e64241f1 '
            'e7c874cc e883da7d eb555ab0 ebe8be56 ee1ddf10 f24a0d7d',
        'Lob, straight (long), style 2 (NPC)': '8ab4e6c3',
        'Lob, straight (long), style 44 (NPC)': '09f4ef4f 72cc9f14 7ad2ae8e c20c9a12',
        'Lob, straight (long), style 49 (NPC)': '6efdf1ba 9980c6bb c4101bd9 dd44c16a',
        'Lob, straight (shoulder length), style 37 (NPC)': '52f81f2f b44b4c7c',
        'Lob, straight (very long), style 23 (NPC)': 'b12491a7',
        'Lob, wavy (collarbone length), style 0 (NPC)': 'b73c513a d63f8eb4',
        'Lob, wavy (collarbone length), style 45 (NPC)': '0b2c0dc1 27aeac5f',
        'Lob, wavy (collarbone length), style 7 (NPC)': '3dc66799 6d1e7b09 bcafb675 e1a7938f',
        'Lob, wavy (long), style 0 (NPC)': '010c8f9c 017ae5f6 1037e044 1c94874f 1e2ccc80 1f69ceb2 28ca57aa 2a2be31e 2ed081c0 362bebb4 3ab68437 '
            '40c88f13 414dd770 50a4b00f 595bbc88 5d5bff64 6251a642 643455ea 6a3c276a 702bff3e 75477954 81f79524 '
            '85ff1ac3 95029147 a2f4c63b a7d90435 ab78d975 ab82bd79 ac48725a b1bb63c8 e3d3576a efa48293 f0cb831e '
            'f2f73ac4 f4cbffa9 ff0ffd7d',
        'Lob, wavy (long), style 17 (NPC)': '9f9d82fa e26f6993',
        'Lob, wavy (long), style 31 (NPC)': 'e51f14b8',
        'Mullet, straight (chin length), style 4 (NPC)': '2ad58a84 4eacd643 9437817a c38d1206 c4858ea8 d9324ab2',
        'Pigtails, braided (chin length), style 1 (NPC)': '09a1cce0 8224530f ae669b64 b18c377a',
        'Pigtails, braided (very long), style 7 (NPC)': '7103a0e6 76368fa5',
        'Pigtails, wavy (chin length), style 4 (NPC)': '160b095d 754294e1',
        'Pigtails, wavy (very long), style 2 (NPC)': '0ccb31ad 1e2bd46e 1ec4de04 213e5121 303df892 61ceb816 79e20f87 7fed784d 85cf0f27 95ec431c c5952342 '
            'e881f149',
        'Pixie cut, straight (ear length), style 1 (NPC)': '7bbc9b5a 8f8442f5 a145e678 a963f6a8 bcea9db9 edce0d82',
        'Pixie cut, straight (ear length), style 4 (NPC)': '7e5fc5de 9a5e2eaa',
        'Pixie cut, straight (short), style 9 (NPC)': '02b10e01 058f561c 0d67236d 0fb3a7b6 1d6a4323 24570322 25bb0c10 2e1fc4d6 4a1e1cbe 4f204756 8d58a332 '
            '9fab47d7 ad2e03bc b7c5780b dd4b5bf3 feaca9f4 fffbdf20',
        'Pixie cut, straight (very short), style 0 (NPC)': '45e2946e 9dc4c967 9ee8ee47 e02d1478',
        'Pixie cut, straight (very short), style 14, fringe 3 (NPC)': 'e38f426d fb04aebb fee37915',
        'Ponytail, braided (very long), style 17 (NPC)': '4ce44d58 8c9f3e05 bf10dd91',
        'Ponytail, braided (very long), style 3 (NPC)': 'b34c0ecc',
        'Ponytail, braided (very long), style 32 (NPC)': 'cca938c6 f7a4620e',
        'Ponytail, curly (ear length), style 38, fringe 3 (NPC)': '4350d05e',
        'Ponytail, curly (long), style 8 (NPC)': '682cf092',
        'Ponytail, curly (very long), style 23 (NPC)': '22062b0b 6ffac938 bf84f0bc',
        'Ponytail, straight (collarbone length), style 30 (NPC)': '791fef88 dcfd5829',
        'Ponytail, straight (ear length), style 25 (NPC)': '04548650',
        'Ponytail, straight (long), style 10 (NPC)': '208db6bc 44ed7f7b 69ba4918 7c28edf5 e2ec95ad',
        'Ponytail, straight (long), style 15 (NPC)': '3dd43c5d cddf582c',
        'Ponytail, wavy (long), style 1 (NPC)': '3c978c63 47c6dd21 515761c6 56ac3709 60398c14 6be889a8 72113171 7c45aa62 8a8fc6f6 8f7d7a5d 989ee32c '
            '98d16379 cf5040bb d3c5bc78 ebd7ce1c f3bd5992',
        'Ponytail, wavy (long), style 16 (NPC)': '03d869f2 0671ed12 2b18b65f 2f90c26d 3331fb97 3db7db9d 43b1e058 44ace24a 5da674e1 6ec09125 7856753f '
            '8948731b 9a890e09 abcdaf66 ac04afd8 bc93d0f2 bdb85ba0 bee1b65a e6868106 f00bb90d',
        'Ponytail, wavy (long), style 29 (NPC)': '01818e56 2a21960a 88e7c833 a219121b e1458453',
        'Ponytail, wavy (long), style 9 (NPC)': '106de4e4 1d698225 2fb326b8 47f8d3fd 553a51d1 592a7660 7ee89d2c b1428af8 bb6e3e3c c52c51b8 d703f567 '
            'f4de2dc9 fe284059',
    },
    'jason': {
        'Afro puff, curly (ear length), style 1 (NPC)': '137ac825 60f81379',
        'Afro, braided (collarbone length), style 6 (NPC)': '24f828a8',
        'Afro, curly (short), style 17, fringe 2 (NPC)': '7fa66dee',
        'Afro, curly (short), style 9, fringe 3 (NPC)': 'f5686632',
        'Afro, curly (very short), style 1 (NPC)': '03b9f633 11cc1514 1c05fe3d 36183b5c 4c04ab9d 4f9870fc 5da0c4a3 6065b7b2 62551609 63d7966d 8815e784 '
            'ba8e34a3 c4cc667a c7165e19 d9cb5b09 de169b8e eb4c82fd ed78214a f815c480 fba5a278 fbf9c71c',
        'Afro, curly (very short), style 3 (NPC)': 'f34fda59',
        'Bob, wavy (collarbone length), style 0 (NPC)': '4b6daa84',
        'Box braids, braided (chin length), style 3, fringe 2 (NPC)': '0749b2d2 b6e8934e',
        'Box braids, braided (collarbone length), style 5 (NPC)': 'cf093a22 e5349f01',
        'Box braids, braided (shoulder length), style 4 (NPC)': '91baceb0',
        'Bun, curly (short), style 11 (NPC)': '091b60a3',
        'Buzz cut, curly (very short), style 5, fringe 2 (NPC)': 'd7bedd6b',
        'Buzz cut, straight (shaved), style 1, fringe 3 (NPC)': '024cf158 079ced27 21c2dadc 3ae311a7 3d9a63e0 43f81a27 4db228cc 5d841e0c 99d4a069 9bc4edf6 9d81466b '
            'd2c21243 da05112c e4f1b6a2',
        'Buzz cut, straight (shaved), style 11 (NPC)': 'ac5724f1 fa5d87ad',
        'Buzz cut, straight (shaved), style 12 (NPC)': '88361a58',
        'Buzz cut, straight (shaved), style 2 (NPC)': '416c646b',
        'Buzz cut, straight (shaved), style 3, fringe 2 (NPC)': 'a3e0b1ef',
        'Buzz cut, straight (shaved), style 8, fringe 1 (NPC)': '505dc783 722efcb7 ea74af88 edabb147',
        'Buzz cut, straight (short), style 0 (NPC)': 'ed2b8c31',
        'Buzz cut, wavy (shaved), style 7, fringe 1 (NPC)': 'c97b72b3',
        'Caesar cut, curly (very short), style 1, fringe 1 (NPC)': '87e0daef 8f20a9a1 970def55',
        'Caesar cut, straight (short), style 2, fringe 1 (NPC)': '476bfc94',
        'Caesar cut, wavy (short), style 5, fringe 3 (NPC)': '6cdbfe1d',
        'Comb over, straight (short), style 1 (NPC)': '22a23631 bf710da7',
        'Comb over, straight (short), style 3 (NPC)': '58f120b4',
        'Comb over, wavy (short), style 0, fringe 1 (NPC)': '0a43f7f7 1054a8ed 2fe2c334 54cc905f 54e19085 8b82fdcb b1a54a0b b4dbcd24 d99a1bad f67d506a',
        'Cornrows, braided (chin length), style 1 (NPC)': '9987b04f a6f94b32 b94fefdf bc740e5e d45de3fb',
        'Cornrows, braided (ear length), style 10 (NPC)': '692714cf bf8878ac',
        'Cornrows, braided (ear length), style 11, fringe 1 (NPC)': '872f1ef4 ab630e10',
        'Cornrows, braided (ear length), style 12, fringe 1 (NPC)': '0ff55d0d 3d380d25',
        'Cornrows, braided (ear length), style 13, fringe 2 (NPC)': 'b0d66036',
        'Cornrows, curly (chin length), style 3 (NPC)': '385c7a73 5805ba99 7dc1053b 80d98c40 96e52816 9e49471f f280eebd fcdb8372',
        'Cornrows, straight (collarbone length), style 14 (NPC)': '3edf289b 6f24dccc f63b3ef6',
        'Crew cut, curly (short), style 3, fringe 3 (NPC)': '081460fb 81c4d361',
        'Crew cut, straight (short), style 0 (NPC)': '510e5fd7',
        'Crew cut, straight (short), style 0, fringe 3 (NPC)': '451662a6 79fca2f5 db348ee4',
        'Crew cut, straight (short), style 4 (NPC)': '59419a10 62ec262d 6760af12 6e6bc464 84d47139 97e89205 98de437e baa35cda bb6358fa c8293f66 cb78fe85 '
            'e9f9921f eeb53f9d',
        'Crew cut, wavy (short), style 0 (NPC)': '02469f79 0311046c 0412a311 06ef28c6 1e4d5786 3b7e11e3 580e8bce 6bf0f2c8 73da0376 c02044c1 e997eef0 '
            'f5400568',
        'Curtains, wavy (chin length), style 0 (NPC)': '202a809e 361d2a8d 5a7f78a6 5b5176eb 67d41020 7eb23ddc ac80c910 b01efd8a dfab4159 e4c94605',
        'Dreadlocks, braided (ear length), style 21 (NPC)': 'a908212e b3ca8190 c6bd5c98',
        'Dreadlocks, braided (long), style 0 (NPC)': 'eaa15c9d',
        'Dreadlocks, braided (long), style 26, fringe 2 (NPC)': '35cdf6b9',
        'Dreadlocks, braided (shoulder length), style 28 (NPC)': '26d1688a 2c319f0f 488259a4 519fa732 5a5dfd5b a9efe05a ad4a1229 e12c509b e2ddf535',
        'Dreadlocks, curly (shoulder length), style 36, fringe 1 (NPC)': 'a13925a2',
        'Dreadlocks, curly (shoulder length), style 39, fringe 1 (NPC)': '9bc60565',
        'Dreadlocks, straight (ear length), style 22 (NPC)': '5f0cdaaa 8b0017a4',
        'Dreadlocks, straight (ear length), style 4, fringe 3 (NPC)': '05a3ecbd 0bc94311 2d57eb87 39d20ccb 433795aa 5b1a8720 5c0bcd43 6aedbab0 8c43e824 8e713205 b69513b7 '
            'd4d77bf2 e7c0529c',
        'Dreadlocks, straight (short), style 24 (NPC)': '308b3109',
        'Dreadlocks, twisted (collarbone length), style 19, fringe 2 (NPC)': '2a62ca5b',
        'Dreadlocks, twisted (ear length), style 23 (NPC)': 'e12d1f9b',
        'Dreadlocks, twisted (ear length), style 27 (NPC)': '8479b198',
        'Ear tuck, straight (collarbone length), style 0 (NPC)': '7e906bbf',
        'Finger waves, wavy (shaved), style 0, fringe 1 (NPC)': '76ad9433 e13ba9da',
        'Finger waves, wavy (shaved), style 1, fringe 2 (NPC)': 'ba179c86',
        'Flat top, straight (short), style 0, fringe 1 (NPC)': '0537d43c 3ecbc767 4856009d 4d14a950 546f9747 69a7e922 6b62fcf7 76bfe7c8 8069c68e 844bc85e b2b9f9da '
            'b8d27589 d33af78e e0946339 e944084e e9671c9b f7deb98a fe597f9f',
        'Flow, straight (chin length), style 28 (NPC)': '45bce572',
        'Flow, straight (ear length), style 5 (NPC)': '8671df20 91e762c0 a39ebaa9 da5b2203 df26a25e',
        'Flow, straight (short), style 8, fringe 3 (NPC)': '954df7cf',
        'Flow, wavy (chin length), style 27 (NPC)': '3f93a5d1',
        'Flow, wavy (chin length), style 7 (NPC)': '5d84ab57',
        'Flow, wavy (collarbone length), style 0 (NPC)': '5a972413 7915e0f8',
        'Flow, wavy (ear length), style 18 (NPC)': '15be4b4a 249e520d ba70a725',
        'Flow, wavy (long), style 0 (NPC)': '679ef0f1',
        'Flow, wavy (short), style 0 (NPC)': '027e576d 15ba0028 25c71e02 314234f8 435e5930 4c8c6dcc 51272922 5a1f86b2 87036079 a1889467 d436f9c3 '
            'd4f6cf3c d6eb009d d9d60511 e81ea2ae eb01fee2 fd7bd00e',
        'Flow, wavy (short), style 23, fringe 3 (NPC)': 'dffa8928',
        'Flow, wavy (shoulder length), style 24 (NPC)': '0ed7bb50 1b3d1e4f 3ac3f0bc 45b385b4 4badf3f8 5da158bd 627f68be 76f5fa46 7769a7f6 937f6b92 9feee69b '
            'a983ba17 b15724e3 b622e0b0 b8e286ba c2fdff5c d650e7a6 e52be02c ec393436 f48f8daa f4e7c8b7',
        'Fohawk, straight (short), style 0 (NPC)': '16521638 21786237 533cc363 58624f2a 59755214 73a2042d 772d8d84 8503a6f0 9d795957',
        'Fohawk, straight (very short), style 4, fringe 2 (NPC)': '5b6c237f',
        'Half bun, straight (chin length), style 0, fringe 1 (NPC)': 'de768796',
        'Half bun, wavy (shoulder length), style 0 (NPC)': '1b7e8fee',
        'High top, curly (short), style 1, fringe 1 (NPC)': '1ced7756 29442484 603b9276 6cbdb75f 6dfcadf8 7bb8496f 8447a21c b6064a61',
        'Lob, wavy (shoulder length), style 32 (NPC)': '840d4b5a',
        'Mohawk, curly (very short), style 1 (NPC)': '4bfa7563',
        'Mohawk, twisted (short), style 2, fringe 2 (NPC)': 'ca5ea58d eab151c1',
        'Mullet, straight (chin length), style 12 (NPC)': '113628df',
        'Mullet, straight (shoulder length), style 0 (NPC)': '06e09a76 8f272733 d599945d',
        'Mullet, wavy (collarbone length), style 19 (NPC)': '0aacae9d 31619ac0',
        'Mullet, wavy (ear length), style 0 (NPC)': '246bc6ba 41f3697b 51cdb949 52fef6d6 561e2a1e 6018910d 6b7954d4 7924f02b c45ed890 eeb4ae43',
        'Mullet, wavy (ear length), style 1, fringe 3 (NPC)': '1ea3e1ee 417b0e08 97965806 bf61a79c c330ecb9 c7dc01c4 dac3deea f63bbc7f',
        'Mullet, wavy (shoulder length), style 16, fringe 3 (NPC)': '0091ac53 2a7d7f7e 2ea5484e 5a5ee0d4 7e7e2134 7ede28ea d9a3df5c fb63a14b',
        'Pixie cut, wavy (ear length), style 1 (NPC)': '532edd20 9013ea92',
        'Pompadour, straight (ear length), style 1, fringe 2 (NPC)': '8eb4f9c4',
        'Pompadour, straight (short), style 0, fringe 1 (NPC)': '1eb871f8 28f217c3 48585597 5618f118 61db0994 628c899b 6bd49b4b 74512d24 8a19d7d5 a49d8cdc a8339638 '
            'ab961bad b80235d5 bd68bf52 cfc7640f dde701ae ebea1cbc f9b3b84f fa76389c',
        'Ponytail, curly (shoulder length), style 3 (NPC)': '381db2ec 9c005408 9d1be78c',
        'Ponytail, straight (shoulder length), style 20 (NPC)': '54fb2489',
        'Ponytail, straight (shoulder length), style 4 (NPC)': '0918c71b 6f4d8e0f',
        'Ponytail, wavy (chin length), style 21, fringe 3 (NPC)': '520c9e4a',
        'Quiff, straight (short), style 0 (NPC)': '0cde9b5e 10005ac6 1acd6acc 1bd46dd6 288052a1 32619a00 33172207 37bef11e 44ab3e93 44c65772 4bcecb8a '
            '4efd5337 4f519eb3 4fb0db3a 509322ce 5dfaf126 6198c341 69c18f2b 6e1b9267 725af07d 77857ace 7c74af19 '
            '86a5db96 885c1c7b 96c26174 abd10b8d b695f8ee b739249d b9b6f37c c3d6894f c488bd00 c506c038 cbe597d9 '
            'cf2f548d d2e32648 dcf0f010 dd42c64b df694074 e52f8605 ec8c8e4b ed3e5afe efb8eb37 f2a3c085 f37072a2 '
            'f39022c6 fc402db2',
        'Quiff, straight (short), style 1, fringe 2 (NPC)': '4711f366 5297fd74 e9981963',
        'Quiff, straight (short), style 2, fringe 2 (NPC)': '7a1eaf49',
        'Quiff, straight (short), style 6, fringe 2 (NPC)': '1efe0d5d 6eaf7d7a 80e6a1e8',
        'Receding hair, straight (chin length), style 0 (NPC)': '0179c749 01dccfff 14e9ee29 15008047 324fa5a0 46b151b7 6492ed4f 65ac0c68 9b32f775 c7c5d3e2 da28f8a8 '
            'e34e0af2 eab4dd87 f83d34d0 fcb33a70',
        'Receding hair, straight (ear length), style 4 (NPC)': '21f48f29 5e3d25a6 d7337111',
        'Receding hair, straight (short), style 1 (NPC)': '1b6a5075 38dfad92 774dacdd af8bc8db',
        'Receding hair, straight (shoulder length), style 0 (NPC)': '7344bfeb 9646d84e e808226a',
        'Receding hair, wavy (short), style 2 (NPC)': '49b75ce1 5a6254ff acc63236 c7ab64d9',
        'Receding hair, wavy (short), style 5 (NPC)': 'a2ae96e6 cc11fd2d',
        'Spiky, straight (short), style 0, fringe 1 (NPC)': '2ba0383f 36253441 5b9603ea',
        'Spiky, straight (short), style 0, fringe 3 (NPC)': '5e5d7688',
        'Spiky, straight (very short), style 4, fringe 2 (NPC)': 'abdd25cd f197ac78',
        'Spiky, straight (very short), style 6 (NPC)': '7a538a07',
        'Top knot, braided (long), style 2, fringe 2 (NPC)': '623a3675 b126e7cd',
    },
}
BEARD = {
    'Box beard, style 0 (NPC)': '30786cf3 3b5882b3 4dd927b8 66a8d953 94fb35f7',
    'Box beard, style 1 (NPC)': '0612f442 0c30ff5e 15229c61 1ae09de1 1cce135c 28ebc3f3 2b173e4e 35e452cc 3952691c 3d535466 3e3e649c '
        '43b7ee6f 4765688a 49f88a6c 4c170fc5 51dc0bd7 550010ff 5a72a700 624cacb8 6721b542 7567d2ee 78435785 '
        '7bfc6a13 7e27f3e6 8a8d7c19 932a1dea 936618ea 996d1af8 9d1b2c70 9f9ca637 a0cf1b58 a0e0b957 a19c3556 '
        'a1faba6b b4195ea8 b593e2c1 bd5f7134 caf20c59 d078890e d9e50d83 e714c49e f69fc6f8 f8aa67c9 fc61f058',
    'Box beard, style 4 (NPC)': 'fa0cb16e',
    'Chin strip, style 0 (NPC)': '0b4cfd38 16099e41 18e89783 3ca55efc 3fd66646 46aa7306 7f29f080 94c78f43 997f999f 9d85a0bf ce4b0ec5 '
        'd2908bc0 e4492f2d ea4b3a49 eff0c594 f27fd72a f4dad054 f518d020',
    'Facial hair (NPC)': '00b91c72 012d7485 021da23c 02f950a4 0386fc25 03e20b53 04d9924d 0dc13f43 11e6da7c 120241a7 18c57d8e '
        '1a5519a0 1ad5b363 1bc1db97 1ee09662 22b6b6d0 239d37c0 260c36d6 26136e9b 2807c0c0 2a619f9c 2b21283b '
        '2c6fdeef 2cb12c06 2cf788d3 2e8cd0ef 2ea52c8f 30bae2ec 30e9744f 38e8d96a 394f110b 39c07990 3aa661c4 '
        '3d68b7c6 3dba822c 3dc31e72 3e138847 444a5cf1 497a3543 4a00a92d 4dd96db9 53145781 54fe1e77 55e122ee '
        '5d5c33d5 5db57859 5de93a3f 5e17d06b 61bec308 625b5f9d 654b8e2e 6617ba13 679e39e4 6b04d5ee 6e35720f '
        '6e8d3f2f 6ea39a2e 6fff9e87 70797ad1 70dde7ca 71b0ce4b 7450fc2c 7695d4e3 77c6616d 8223c765 82eba13d '
        '84db5820 857f6cf3 87764bfc 88a9469c 8a640cd9 90ea2438 927f8795 92a829ba 939a0821 95000ab7 9602f095 '
        '9f68e207 a07b0a45 a091638c a56a7eb3 a68de403 a7e2b5b5 ab3a9362 ac450a01 ae78db93 b1a4976b b94d7579 '
        'bb92260c bd5e85e9 c0f56186 c1e99226 c33fdaf1 c3ff668e c484145d c5492806 c5aecc9b c85587ee c8a6fa95 '
        'c93b6e00 cbaa2add cbf3034f cdcc1869 d1a44440 d5d618fa d6376754 d6862f76 d6f0d983 d87b0209 dbc8564d '
        'dc9877f5 dce29530 e1be9e5d e4e89a20 e766e56d e78e1f52 e9d43a1a ebf17845 ec4bd2de eccc02ca ee25f026 '
        'ee71dd0d f418387f f539528f f782f327 fb5c402b fc41b9b8',
    'Full beard, style 11 (NPC)': 'ecc4860e',
    'Full beard, style 12 (NPC)': '0054a8c3',
    'Full beard, style 14 (NPC)': 'e603a96c',
    'Full beard, style 7 (NPC)': '0aeea96b 0f973a16 183fc40d 26816090 35a10463 46099fa0 4690243d 53683a5d 54b6c08a 5c47c9fc 61b756fb '
        '70ecf566 7dcb92b7 7ff416d0 806a19fc 816f144e 92fcbf21 94aec285 9b5bcdd7 a3886038 a481dfeb a915694a '
        'b526052d b6b7fedf b9f60d13 c96a2443 d7abc0c6 dbe650f3 e1705673 e2b3e048 e6f46747 efb5f2fe fba40ad6',
    'Goatee, style 1 (NPC)': '3b863dcb',
    'Goatee, style 2 (NPC)': '1515d7b6 22c1730d 37e39d7d 38402046 4196b0e3 4af6c5b3 4c34c61f 5cb9e939 63197628 6d7b8abc 6fed0c87 '
        '73b8165d 7a2e2109 7e7937fb 848cb56e 87bc4a81 8b724339 9265d360 94e65781 960b671f 96a2dd3a 981cdf26 '
        '9d45683f a0f36e3b a9e30efe b6911cea b825ab83 c39933e2 cab3509e cccbc647 cf404d70 cf9accc1 f0f890e0 '
        'fa56a15c fd54a834',
    'Imperial moustache, style 0 (NPC)': 'eb824c42',
    'Imperial moustache, style 1 (NPC)': '14ba1c1c',
    'Long full beard, style 0 (NPC)': '9a7b9b59 cdbe01dd',
    'Moustache, style 2 (NPC)': '00cffadc 0c0f14c6 230842a8 3088ddb9 3a45f133 47c40c1f 523b210d 5d4bb3d6 60293ab9 60cabe3c 672bc9c2 '
        '69944fcf 7215dd62 745be1ee a6124562 b7926862 c56b8644 c8d58d10 e326c1ba f7186995',
    'Stubble, style 0 (NPC)': '0fe6690e 55ea8a91 5b660164 609c8849 6f4925a2 71a82de8 7933d123 8305cd13 8754d941 8d23e4df 8f78fdad '
        '9cb69828 a40b12ad a52214ab aed72815 b251435d c3d450f7 c8046ec3 c925db92 c986dd74 cddbe4fe d440f2e8 '
        'd5c8f628 d5de0a76 e809aecd ed89a455',
}
_NAME = {k: (who, n) for who, d in HAIR.items() for n, ks in d.items() for k in ks.split()}
_NAME.update((k, ('jason', n)) for n, ks in BEARD.items() for k in ks.split())
STYLES = frozenset(int(k, 16) for d in HAIR.values() for ks in d.values() for k in ks.split())
BEARDS = frozenset(int(k, 16) for ks in BEARD.values() for k in ks.split())


def body(kit):
    """'lucia' or 'jason' for a kit (8 hex digits) of this list, else None."""
    return _NAME.get(kit, (None, None))[0]


def name(kit):
    return _NAME.get(kit, (None, None))[1]
