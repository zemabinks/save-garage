"""Experimental finish lists for models with a matching saved panel.

Each entry needs an exact base specification and one known part.
Inventory-backed parts and linked kit lists stay outside this route.
"""

SLOTS = {
    '58ebcb76': ('respray_chs_frame', 'Chassis frame finish'),
    '41d16c7e': ('respray_int_inlay1', 'Interior main inlay finish'),
    '2d2757fb': ('respray_ext_trim1', 'Exterior trim finish'),
    'f9391309': ('respray_int_trim1', 'Interior trim finish'),
    '3140aebb': ('respray_int_seat_outter', 'Interior seat · outer textile'),
    '36cedde9': ('respray_int_seat_center', 'Interior seat · centre textile'),
    '59682587': ('respray_int_seat_inner', 'Interior seat · inner textile'),
    '2a8f6816': ('respray_int_pedals', 'Interior pedal finish'),
    'cdac6fc5': ('respray_int_speakers', 'Interior speaker finish'),
    '562e47cd': ('respray_chs_fuel_tank', 'Fuel tank finish'),
    '287b46b3': ('respray_sus_wishbones', 'Wishbone finish'),
    '33aa7c14': ('respray_int_piping', 'Interior piping finish'),
    'f49f3c7d': ('respray_sus_axles', 'Axle finish'),
    '40c38113': ('window_tint_r_windscreen', 'Rear window · tint channel'),
    '312aab15': ('window_tint_r_windows', 'Rear side windows · tint channel'),
    '1466f110': ('window_tint_f_windscreen', 'Windscreen · tint channel'),
    '75139cd6': ('window_tint_f_windows', 'Front side windows · tint channel'),
    '578961cd': ('respray_int_steering', 'Interior steering wheel finish'),
    '72c8fc3a': ('respray_int_dashboard', 'Interior dashboard finish'),
    '568c4dc1': ('respray_int_dash_lower', 'Interior lower dashboard finish'),
    '10d5fcf9': ('respray_int_roof_lining', 'Interior roof lining finish'),
}

NAMES = {
    0x0180c1fb: 'Black Plastic',
    0x02d41a6b: 'Material cfdf6412 · Finish 2ddf822e · Primary textile',
    0x0414deb6: 'Tertiary textile · Release tertiary',
    0x05a4c397: 'Wheel rim colour link',
    0x06eaccf0: 'Quaternary textile · Release primary',
    0x077d721a: 'Plain Steel',
    0x082dc138: 'Tint channel B · 082dc138',
    0x0bf79fac: 'Material d8c794ee · Finish 2ddf822e · Quaternary textile',
    0x0eac3be5: 'Black Plastic',
    0x1144035d: '12K Gold',
    0x119237e7: 'Material cfdf6412 · Finish 2ddf822e · Secondary textile',
    0x12c6ed10: 'Primary textile · Release 51cabc8c',
    0x1511a446: 'Chrome',
    0x16160ca0: 'Secondary textile · Release 50b905ad',
    0x170960df: 'Anodized Pink',
    0x172cc303: 'Primary textile · Release primary',
    0x1812f664: 'Material de388f28 · Finish ba1bc026 · 1812f664',
    0x1b3a2178: 'Tertiary textile · Release secondary',
    0x1d74cdfd: 'Primary textile · Release d8ffabb7',
    0x1e65a928: 'Anodized Black',
    0x1ea2c502: 'Material d8c794ee · Finish 2ddf822e · Primary textile',
    0x1f4af94f: 'Tertiary textile · Release primary',
    0x1fd97ccb: 'Secondary textile · Release primary',
    0x201e2d5a: 'Pink',
    0x24468729: 'Material c68f25a2 · Finish 28fdc2b4',
    0x24e91310: '12K Brushed Gold',
    0x280c86e3: 'Gray',
    0x29a37809: 'Twill Weave Gloss Carbon',
    0x2a33f552: 'Orange',
    0x2ad2e055: 'Material 8be9fb71 · Finish ea45bdf1',
    0x2b1c3691: 'Tint channel A · 2b1c3691',
    0x2d2061fd: 'Material d8c794ee · Finish 2ddf822e · Secondary textile',
    0x2eac7586: 'Plain Steel',
    0x2f284a6a: 'Material 13fc80f9 · Finish bea78320',
    0x2fa4bf9e: 'Tint channel C · 2fa4bf9e',
    0x3014d8bc: 'Lime',
    0x30adfe19: 'Material 4f24ef88 · Tertiary textile · 30adfe19',
    0x33461995: 'Material 5a2d392d · Finish ba1bc026',
    0x336fce27: 'Material 504197f2 · Finish e5194973',
    0x33c919eb: '24K Gold',
    0x34989169: 'Release 51cabc8c · Primary textile · 34989169',
    0x3678a28e: 'Plain Steel',
    0x3707df14: 'Orange',
    0x3920f9db: 'Release e506a8bb · Secondary textile · 3920f9db',
    0x3c3d0247: 'Pink',
    0x3d27e542: 'Material 58c65d54 · Finish 2f6ac83a',
    0x3d6b5b2b: 'Tint channel B · 3d6b5b2b',
    0x3dd22b38: 'Material 504197f2 · Finish e5194973',
    0x3ed4ec5a: 'Stainless Steel',
    0x3f4a6782: 'Anodized Yellow',
    0x44bf1dc8: 'Material 58c65d54 · Finish 2f6ac83a',
    0x45291cad: 'Primary textile · Release 51cabc8c',
    0x45555cf5: 'Material 4aaad638 · Primary textile · 45555cf5',
    0x4832a64f: 'Anodized Purple',
    0x48e3289d: 'Material 8efb8526 · Tertiary textile · 48e3289d',
    0x48f2fe58: 'Release f6014ab0 · Primary textile · 48f2fe58',
    0x4992648f: 'Material 4aaad638 · Secondary textile · 4992648f',
    0x4a54bf5a: 'Black Plastic · Channel 4ec57c33',
    0x4ba5b062: 'Material 8efb8526 · Primary textile · 4ba5b062',
    0x4c4c75ac: 'Primary textile · Release tertiary',
    0x505bfda6: 'Chrome finish',
    0x513b6098: 'Tertiary textile · Release primary',
    0x52890b94: 'Material 005cba2b · Finish e2a99479',
    0x53796e68: 'Material 43755c56 · Primary textile · 53796e68',
    0x53ae062a: 'Material 175a4ba2 · Secondary textile · 53ae062a',
    0x53d76233: 'Twill Weave Gloss Carbon',
    0x54550555: 'Material 13fc80f9 · Finish 42725904',
    0x55ebcaa8: 'Material 49e0b69f · Quaternary textile · 55ebcaa8',
    0x565bd799: 'Black',
    0x56fa1a4a: 'Release 51cabc8c · Primary textile · 56fa1a4a',
    0x573ab4b6: 'Release e506a8bb · Primary textile · 573ab4b6',
    0x59901fd5: 'Tertiary paint link · Material 2eb0ea83',
    0x59ac1fd7: 'Tint channel B · 59ac1fd7',
    0x5a76f4d5: 'Material c68f25a2 · Finish 68bef743',
    0x5b42940b: 'Material 13fc80f9 · Finish 42725904',
    0x5b4da05c: 'Chrome finish',
    0x5ce8c3d5: 'Material a8b5b36f · Finish e5194973',
    0x5d2e8d24: 'Material 4aaad638 · Tertiary textile · 5d2e8d24',
    0x5d9df3ec: 'Primary textile · Release tertiary',
    0x5e19943a: 'Anodized Green',
    0x5e3342e9: 'Chrome',
    0x5f48500b: 'Secondary textile · Release 51cabc8c',
    0x61385e2c: 'Primary textile · Release tertiary',
    0x6650af28: 'Chrome',
    0x67b361ec: 'Material adece8be · Finish 60b2e79f · 67b361ec',
    0x689dbdba: 'Tint channel A · 689dbdba',
    0x68bc3b8f: 'Black Plastic',
    0x68db4388: 'Tint channel B · 68db4388',
    0x68f8d5a2: 'White',
    0x69f4d17a: 'Stainless Steel',
    0x6b42d88c: 'Material 175a4ba2 · Tertiary textile · 6b42d88c',
    0x6b6e8c17: 'Release e506a8bb · Primary textile · 6b6e8c17',
    0x6ba1ef7a: 'Material 4aaad638 · Finish 2ddf822e · 6ba1ef7a',
    0x6c513c10: 'Green',
    0x6ca5c600: 'Primary paint link · Material 2eb0ea83',
    0x6e503b0e: 'Material c68f25a2 · Finish 2cb33535',
    0x6f8d2a32: 'Tertiary paint link · Material 39dc93c7',
    0x6fb411f0: 'Quaternary textile · Release primary',
    0x70169c68: 'Forged Gloss Carbon',
    0x703a8afe: 'Twill Weave Matte Carbon',
    0x708876eb: 'Material 8efb8526 · Quaternary textile · 708876eb',
    0x758daa04: 'Release d6c40c36 · Quaternary textile · 758daa04',
    0x759572e6: 'Material d8c794ee · Finish 2ddf822e · Tertiary textile',
    0x76b30b0e: 'Material 49e0b69f · Primary textile · 76b30b0e',
    0x770362b8: 'Anodized Black',
    0x779dbecb: 'Twill Weave Matte Carbon',
    0x77f205b7: 'Black',
    0x79505443: 'Primary textile · Release 50b905ad',
    0x7d036adc: 'Lime',
    0x7db64f61: 'Secondary textile · Release 51cabc8c',
    0x80a43924: 'Secondary textile · Release primary',
    0x83610288: '24K Gold',
    0x83f17461: 'Tint channel C · 83f17461',
    0x84d03735: 'Material f596fdc4 · Finish 43352ca4 · 84d03735',
    0x84eb439f: 'Release d6c40c36 · Primary textile · 84eb439f',
    0x852b9f34: 'Material cfdf6412 · Finish 2ddf822e · Quaternary textile',
    0x853bd58f: 'Primary paint link · Material 39dc93c7',
    0x8590b365: 'Black Plastic · Channel e506a8bb',
    0x877cfbae: 'Secondary paint link · Material 2eb0ea83',
    0x89d711b0: 'Secondary textile · Release 50b905ad',
    0x8b4f0da6: 'Painted · Secondary paint reference',
    0x8ebd048b: 'Release f6014ab0 · Secondary textile · 8ebd048b',
    0x8fe653d5: '22K Gold',
    0x92b7684f: 'Satin Chrome',
    0x933bae96: 'Material 504197f2 · Finish e5194973',
    0x93cb5045: '18K Rose Gold',
    0x951d9c0c: 'Tint channel A · 951d9c0c',
    0x96fc8ceb: 'Material 4aaad638 · Quaternary textile · 96fc8ceb',
    0x974ff7fa: 'Twill Weave Gloss Carbon',
    0x978ed02d: 'Material c68f25a2 · Finish cafc226f',
    0x98dca1cf: 'Primary textile · Release 50b905ad',
    0x995ea9c5: 'Painted · Tertiary paint reference',
    0x9ab5f228: 'Material 36676c18 · Finish 2ddf822e · Primary textile',
    0x9e9d73f0: 'Default · Primary textile',
    0x9f3e274a: 'Default',
    0x9fa2a539: 'Primary textile · Release d8ffabb7',
    0xa00caca8: 'Tertiary paint reference · Material 8c45797b',
    0xa0a4f35b: 'Material 24b55fec · Finish 73796693',
    0xa3f0849d: 'Material 36676c18 · Finish 2ddf822e · Quaternary textile',
    0xa415828d: 'Black Plastic · Primary textile',
    0xa68919ee: 'Primary textile · Release 51cabc8c',
    0xa6cfb4ef: '12K Gold',
    0xa6faf744: 'White',
    0xa793a3a8: '22K Brushed Gold',
    0xa7eae4b2: 'Material cfdf6412 · Finish 2ddf822e · Tertiary textile',
    0xa83393f7: 'Quaternary textile · Release secondary',
    0xa849a654: 'Gray',
    0xa99a2814: 'Secondary textile · Release 51cabc8c',
    0xa99fb9ce: 'Default',
    0xaacce8a4: 'Secondary textile · Release secondary',
    0xab093064: 'Purple',
    0xaeceba26: 'Stainless Steel',
    0xb2cd5229: 'Primary paint reference · Material 8c45797b',
    0xb370d8b2: 'Tint channel C · b370d8b2',
    0xb3d51e5f: 'Default · Tertiary textile',
    0xb45d502d: 'Satin Black',
    0xb4b56072: 'Painted · Primary paint reference',
    0xb4ffd0b4: 'Release f6014ab0 · Quaternary textile · b4ffd0b4',
    0xb50a23fb: 'Secondary textile · Release tertiary',
    0xb544dac8: 'Copper',
    0xb6f00609: 'Material 8efb8526 · Secondary textile · b6f00609',
    0xb6f9540b: 'Release f6014ab0 · Primary textile · b6f9540b',
    0xb79f63ea: 'Material 39dc93c7 · Finish 68bef743',
    0xb8eb1fd7: 'Secondary textile · Release 50b905ad',
    0xb8f4dc82: 'Chrome finish',
    0xbba5933d: 'Release 51cabc8c · Secondary textile · bba5933d',
    0xbc44a5fc: 'Tertiary textile · Release tertiary',
    0xbd3ec594: 'Secondary paint link · Material 39dc93c7',
    0xbdc32765: 'Black Plastic · Channel f6014ab0',
    0xbe587b46: 'Material de388f28 · Finish ba1bc026',
    0xc01cb321: 'Yellow',
    0xc13eb932: 'Material b4a12a90 · Finish 2ddf822e · Secondary textile',
    0xc3eab0c6: 'Plain Gloss Carbon',
    0xc68604ac: 'Material de388f28 · Finish ba1bc026',
    0xc6f8b8a7: 'Primary paint reference · Material c2e5a554',
    0xc7070d48: 'Default · Release primary textile',
    0xc7e4b7d0: 'Anodized Orange',
    0xc8754da6: 'Material 36676c18 · Finish 2ddf822e · Secondary textile',
    0xca6c3113: 'Black Plastic · Channel d6c40c36',
    0xcb4f2490: 'Chrome',
    0xcb6acd88: 'Tertiary textile · Release primary',
    0xcc0d6d7c: 'Chrome finish',
    0xcc1e7b4f: '18K Gold',
    0xd10fed8f: 'Primary textile · Release primary',
    0xd18886f8: 'Secondary textile · Release d8ffabb7',
    0xd24943b1: 'Material 4f24ef88 · Primary textile · d24943b1',
    0xd31a0961: 'Tertiary textile · Release 50b905ad',
    0xd4116600: '24K Brushed Gold',
    0xd53dd531: 'Secondary paint reference · Material c2e5a554',
    0xd5b96227: 'Default · Quaternary textile',
    0xd6fa8190: 'Tertiary textile · Release 51cabc8c',
    0xd7df5f32: 'Material 39dc93c7 · Finish 26400a11',
    0xd9a9e891: 'Purple',
    0xdabc7892: 'Material de388f28 · Primary textile · dabc7892',
    0xdc603878: 'Chrome finish',
    0xdc70043b: 'Default',
    0xdc8f9a58: 'Tertiary textile · Release d8ffabb7',
    0xdc9895f1: 'Green',
    0xde6c6db6: 'Tint channel C · de6c6db6',
    0xdee75a5d: 'Material 49e0b69f · Secondary textile · dee75a5d',
    0xe07e9b46: 'Material 479a10e6 · Primary textile · e07e9b46',
    0xe2463bd1: 'Secondary textile · Release secondary',
    0xe4f58e1b: 'Material 24b55fec · Finish 73796693',
    0xe598e636: 'Material de388f28 · Finish ba1bc026 · Quaternary textile',
    0xe6d643c9: 'Primary textile · Release secondary',
    0xe80ddcc2: 'Anodized Black',
    0xe8ca09f3: 'Satin Chrome',
    0xebf8b742: 'Material 479a10e6 · Secondary textile · ebf8b742',
    0xed0d96d6: 'Material 36676c18 · Finish 2ddf822e · Tertiary textile',
    0xedf222d0: 'Satin Chrome',
    0xf1956017: 'Primary textile · Release 50b905ad',
    0xf317660f: 'Material 175a4ba2 · Primary textile · f317660f',
    0xf429e0ef: 'Release 51cabc8c · Quaternary textile · f429e0ef',
    0xf5964ddf: 'Forged Dry Carbon',
    0xf5d1a2df: 'Carbon fibre finish',
    0xf6d5c170: 'Yellow',
    0xf7081bc2: 'Material 4f24ef88 · Secondary textile · f7081bc2',
    0xf8273c61: 'Default',
    0xf95b2eb3: 'Primary textile · Release primary',
    0xfc2cc028: 'Secondary textile · Release primary',
    0xfcdfaa9c: 'Tint channel A · fcdfaa9c',
}

_LIST_1 = (
    0x33461995, 0x336fce27, 0x44bf1dc8, 0x52890b94, 0xa00caca8, 0xa0a4f35b, 0xb2cd5229,
    0xb79f63ea, 0xdc603878,
)

_LIST_2 = (
    0x2f284a6a, 0x3dd22b38, 0x5b42940b, 0xbe587b46, 0xe4f58e1b,
)

_LIST_3 = (
    0x1d74cdfd, 0x98dca1cf, 0xa68919ee, 0xa99a2814, 0xb8eb1fd7, 0xd6fa8190,
)

_LIST_4 = (
    0x12c6ed10, 0x16160ca0, 0x79505443, 0x7db64f61, 0xd31a0961, 0xdc8f9a58,
)

_LIST_5 = (
    0x45291cad, 0x5f48500b, 0x89d711b0, 0x9fa2a539, 0xd18886f8, 0xf1956017,
)

_LIST_6 = (
    0x689dbdba, 0x59ac1fd7, 0x83f17461,
)

_LIST_7 = (
    0xfcdfaa9c, 0x082dc138, 0xde6c6db6,
)

_LIST_8 = (
    0x951d9c0c, 0x68db4388, 0xb370d8b2,
)

_LIST_9 = (
    0x2b1c3691, 0x3d6b5b2b, 0x2fa4bf9e,
)

_LIST_10 = (
    0x05a4c397, 0x170960df, 0x201e2d5a, 0x24e91310, 0x280c86e3, 0x29a37809, 0x2a33f552,
    0x2eac7586, 0x3014d8bc, 0x3707df14, 0x3c3d0247, 0x3ed4ec5a, 0x3f4a6782, 0x4832a64f,
    0x565bd799, 0x59901fd5, 0x5e19943a, 0x5e3342e9, 0x68f8d5a2, 0x6c513c10, 0x6ca5c600,
    0x703a8afe, 0x770362b8, 0x77f205b7, 0x7d036adc, 0x83610288, 0x877cfbae, 0xa6cfb4ef,
    0xa6faf744, 0xa849a654, 0xab093064, 0xb45d502d, 0xb544dac8, 0xc01cb321, 0xc7e4b7d0,
    0xd9a9e891, 0xdc9895f1, 0xf6d5c170,
)

_LIST_11 = (
    0x172cc303, 0x61385e2c, 0x80a43924, 0xa83393f7, 0xcb6acd88,
)

_LIST_12 = (
    0x0eac3be5, 0x53d76233, 0x5b4da05c, 0xa793a3a8, 0xa99fb9ce, 0xc7070d48, 0xe8ca09f3,
)

_LIST_13 = (
    0x0180c1fb, 0x8fe653d5, 0x92b7684f, 0xa415828d, 0xcc0d6d7c,
)

_LIST_14 = (
    0x077d721a, 0x1e65a928, 0x6650af28, 0x69f4d17a, 0x9f3e274a,
)

_LIST_15 = (
    0x1511a446, 0xdc70043b,
)

_LIST_16 = (
    0x24468729, 0x2ad2e055, 0x5a76f4d5, 0x5ce8c3d5, 0x6e503b0e, 0x978ed02d, 0xb8f4dc82,
    0xc6f8b8a7, 0xd53dd531,
)

_LIST_17 = (
    0x1144035d, 0x33c919eb, 0x4a54bf5a, 0x505bfda6, 0x68bc3b8f, 0x70169c68, 0x779dbecb,
    0x8590b365, 0x8b4f0da6, 0x93cb5045, 0x974ff7fa, 0x995ea9c5, 0xaeceba26, 0xb4b56072,
    0xbdc32765, 0xc3eab0c6, 0xca6c3113, 0xcc1e7b4f, 0xd4116600, 0xe80ddcc2, 0xedf222d0,
    0xf5964ddf, 0xf5d1a2df,
)

_LIST_18 = (
    0x54550555, 0x933bae96, 0xc68604ac, 0xe598e636,
)

_LIST_19 = (
    0x0bf79fac, 0x1ea2c502, 0x2d2061fd, 0x759572e6, 0x9ab5f228, 0xa3f0849d, 0xc8754da6,
    0xed0d96d6,
)

_LIST_20 = (
    0x172cc303, 0x1d74cdfd, 0x80a43924, 0x98dca1cf, 0xa68919ee, 0xa99a2814, 0xb8eb1fd7,
    0xd6fa8190,
)

_LIST_21 = (
    0x12c6ed10, 0x16160ca0, 0x79505443, 0x7db64f61, 0xaacce8a4, 0xd31a0961, 0xdc8f9a58,
    0xfc2cc028,
)

_LIST_22 = (
    0x1fd97ccb, 0x45291cad, 0x5f48500b, 0x89d711b0, 0x9fa2a539, 0xd18886f8, 0xf1956017,
    0xf95b2eb3,
)

_LIST_23 = (
    0x3d27e542, 0x6f8d2a32, 0x853bd58f, 0xbd3ec594, 0xd7df5f32,
)

_LIST_24 = (
    0x3678a28e, 0xcb4f2490, 0xf8273c61,
)

_LIST_25 = (
    0x0180c1fb, 0x8fe653d5, 0x92b7684f, 0xcc0d6d7c,
)

_LIST_26 = (
    0x54550555, 0x933bae96, 0xc68604ac,
)

_LIST_27 = (
    0x1d74cdfd, 0x80a43924, 0x98dca1cf, 0xa68919ee, 0xa99a2814, 0xb8eb1fd7, 0xd6fa8190,
)

_LIST_28 = (
    0x12c6ed10, 0x16160ca0, 0x79505443, 0x7db64f61, 0xd31a0961, 0xdc8f9a58, 0xfc2cc028,
)

_LIST_29 = (
    0x1fd97ccb, 0x45291cad, 0x5f48500b, 0x89d711b0, 0x9fa2a539, 0xd18886f8, 0xf1956017,
)

_LIST_30 = (
    0x172cc303, 0x1d74cdfd, 0x61385e2c, 0x80a43924, 0x98dca1cf, 0xa68919ee, 0xa83393f7,
    0xa99a2814, 0xb8eb1fd7, 0xcb6acd88, 0xd6fa8190,
)

_LIST_31 = (
    0x0414deb6, 0x06eaccf0, 0x12c6ed10, 0x16160ca0, 0x4c4c75ac, 0x513b6098, 0x79505443,
    0x7db64f61, 0xaacce8a4, 0xd10fed8f, 0xd31a0961, 0xdc8f9a58, 0xfc2cc028,
)

_LIST_32 = (
    0x1b3a2178, 0x1f4af94f, 0x1fd97ccb, 0x45291cad, 0x5d9df3ec, 0x5f48500b, 0x6fb411f0,
    0x89d711b0, 0x9fa2a539, 0xb50a23fb, 0xbc44a5fc, 0xd18886f8, 0xe2463bd1, 0xe6d643c9,
    0xf1956017, 0xf95b2eb3,
)

_LIST_33 = (
    0x02d41a6b, 0x0bf79fac, 0x119237e7, 0x1ea2c502, 0x2d2061fd, 0x759572e6, 0x852b9f34,
    0x9ab5f228, 0x9e9d73f0, 0xa3f0849d, 0xa7eae4b2, 0xb3d51e5f, 0xc13eb932, 0xc8754da6,
    0xd5b96227, 0xed0d96d6,
)

_LIST_34 = (
    0x951d9c0c, 0x68db4388,
)

_LIST_35 = (
    0x2b1c3691, 0x3d6b5b2b,
)

_LIST_36 = (
    0x12c6ed10, 0x16160ca0, 0x79505443, 0x7db64f61, 0xd10fed8f, 0xd31a0961, 0xdc8f9a58,
)

_LIST_37 = (
    0x45291cad, 0x5f48500b, 0x89d711b0, 0x9fa2a539, 0xd18886f8, 0xf1956017, 0xf95b2eb3,
)

_LIST_38 = (
    0x172cc303, 0x1d74cdfd, 0x61385e2c, 0x80a43924, 0x98dca1cf, 0xa68919ee, 0xa99a2814,
    0xb8eb1fd7, 0xcb6acd88, 0xd6fa8190,
)

_LIST_39 = (
    0x0414deb6, 0x12c6ed10, 0x16160ca0, 0x4c4c75ac, 0x513b6098, 0x79505443, 0x7db64f61,
    0xaacce8a4, 0xd10fed8f, 0xd31a0961, 0xdc8f9a58, 0xfc2cc028,
)

_LIST_40 = (
    0x34989169, 0x53ae062a, 0x67b361ec, 0x6b42d88c, 0xbba5933d, 0xf317660f,
)

_LIST_41 = (
    0x30adfe19, 0x6b6e8c17, 0x8ebd048b, 0xb6f9540b, 0xd24943b1, 0xf7081bc2,
)

_LIST_42 = (
    0x1812f664, 0x45555cf5, 0x4992648f, 0x56fa1a4a, 0x5d2e8d24, 0x6ba1ef7a, 0x84d03735,
    0x96fc8ceb, 0xdabc7892, 0xf429e0ef,
)

_LIST_43 = (
    0x53796e68, 0xe07e9b46, 0xebf8b742,
)

_LIST_44 = (
    0x3920f9db, 0x48e3289d, 0x48f2fe58, 0x4ba5b062, 0x55ebcaa8, 0x573ab4b6, 0x708876eb,
    0x758daa04, 0x76b30b0e, 0x84eb439f, 0xb4ffd0b4, 0xb6f00609, 0xdee75a5d,
)

_LIST_45 = (
    0x48e3289d, 0x48f2fe58, 0x4ba5b062, 0x55ebcaa8, 0x573ab4b6, 0x708876eb, 0x758daa04,
    0x76b30b0e, 0x84eb439f, 0xb4ffd0b4,
)

# Model, specification and slot-specific finish lists.
MODELS = {
    0x0273c534: (0xa42ed8f0, {'2d2757fb': _LIST_1, 'f9391309': _LIST_2, '3140aebb': _LIST_3, '36cedde9': _LIST_4, '59682587': _LIST_5, '40c38113': _LIST_6, '312aab15': _LIST_7, '1466f110': _LIST_8, '75139cd6': _LIST_9, '578961cd': _LIST_40, '72c8fc3a': _LIST_42}),  # flatdeck
    0x02e19879: (0x1f1fc479, {'58ebcb76': _LIST_10, '3140aebb': _LIST_11, '2a8f6816': _LIST_12, 'cdac6fc5': _LIST_13, '562e47cd': _LIST_14, 'f49f3c7d': _LIST_15, '40c38113': _LIST_6, '1466f110': _LIST_8, '75139cd6': _LIST_9, '568c4dc1': _LIST_43}),  # tiptruck
    0x05071b2d: (0x945f421f, {'2d2757fb': _LIST_16}),  # duster2
    0x0535315e: (0xc37c2860, {'41d16c7e': _LIST_17, '3140aebb': _LIST_11, '1466f110': _LIST_8}),  # pulsebike
    0x0a90ed5c: (0xac7440a2, {'58ebcb76': _LIST_10, '2a8f6816': _LIST_12, 'cdac6fc5': _LIST_13, '562e47cd': _LIST_14, 'f49f3c7d': _LIST_15, '10d5fcf9': _LIST_44}),  # phantom3
    0x1517d4d9: (0x0f10e079, {'2d2757fb': _LIST_16, '3140aebb': _LIST_11}),  # polmav
    0x17df5ec2: (0xc60abead, {'2d2757fb': _LIST_1, 'f9391309': _LIST_2, '3140aebb': _LIST_3, '36cedde9': _LIST_4, 'cdac6fc5': _LIST_18, '33aa7c14': _LIST_19, '1466f110': _LIST_8, '75139cd6': _LIST_9, '578961cd': _LIST_40}),  # squalo
    0x21eee87d: (0x975cd01f, {'58ebcb76': _LIST_10, '3140aebb': _LIST_11, '2a8f6816': _LIST_12, 'cdac6fc5': _LIST_13, '562e47cd': _LIST_14, 'f49f3c7d': _LIST_15, '40c38113': _LIST_6, '312aab15': _LIST_7, '1466f110': _LIST_8, '75139cd6': _LIST_9}),  # packer
    0x220b7718: (0x33529661, {'2d2757fb': _LIST_1, 'f9391309': _LIST_2, '3140aebb': _LIST_3, 'cdac6fc5': _LIST_18, '40c38113': _LIST_6, '312aab15': _LIST_7, '1466f110': _LIST_8, '75139cd6': _LIST_9, '578961cd': _LIST_40}),  # pontoon
    0x255fc509: (0x97694636, {'2d2757fb': _LIST_1, 'f9391309': _LIST_2, '3140aebb': _LIST_3, '59682587': _LIST_5}),  # fortune
    0x270b486f: (0x1518755b, {'2d2757fb': _LIST_1, 'f9391309': _LIST_2, '3140aebb': _LIST_20, '36cedde9': _LIST_21, '59682587': _LIST_22, 'cdac6fc5': _LIST_18, '1466f110': _LIST_8, '75139cd6': _LIST_9}),  # bombora
    0x2954a08a: (0xb9befc06, {'58ebcb76': _LIST_10, '3140aebb': _LIST_11, '2a8f6816': _LIST_12, 'cdac6fc5': _LIST_13, '562e47cd': _LIST_14, 'f49f3c7d': _LIST_15, '40c38113': _LIST_6, '1466f110': _LIST_8, '75139cd6': _LIST_9, '568c4dc1': _LIST_43}),  # iota
    0x2a54c47d: (0x96dec03f, {'2d2757fb': _LIST_16, '3140aebb': _LIST_11}),  # supervolito
    0x2f03547b: (0x1e1731d8, {'2d2757fb': _LIST_16, '10d5fcf9': _LIST_44}),  # buzzard
    0x32b91ae8: (0x133b5da6, {'58ebcb76': _LIST_10, '3140aebb': _LIST_11, '2a8f6816': _LIST_12, 'cdac6fc5': _LIST_13, '562e47cd': _LIST_14, 'f49f3c7d': _LIST_15, '40c38113': _LIST_6, '312aab15': _LIST_7, '1466f110': _LIST_8, '75139cd6': _LIST_9, '10d5fcf9': _LIST_44}),  # biff
    0x32e37f93: (0xbea7203b, {'58ebcb76': _LIST_23, '2d2757fb': _LIST_1, 'f9391309': _LIST_2}),  # airgator
    0x35ed670b: (0xead13a83, {'58ebcb76': _LIST_10, '2a8f6816': _LIST_12, 'cdac6fc5': _LIST_13, '562e47cd': _LIST_14, 'f49f3c7d': _LIST_15, '40c38113': _LIST_6, '1466f110': _LIST_8, '75139cd6': _LIST_9}),  # mule
    0x375e35b9: (0xebfd24d5, {'58ebcb76': _LIST_10, '287b46b3': _LIST_24}),  # furrowtc2350
    0x39d6779e: (0xef8a85cf, {'2d2757fb': _LIST_16, '3140aebb': _LIST_11}),  # duster
    0x3c7261b2: (0xa7181c8f, {'2d2757fb': _LIST_1, 'f9391309': _LIST_2, '3140aebb': _LIST_3, '36cedde9': _LIST_4, '59682587': _LIST_5, 'cdac6fc5': _LIST_18, '1466f110': _LIST_8, '75139cd6': _LIST_9, '578961cd': _LIST_40, '72c8fc3a': _LIST_42}),  # blade500
    0x3d961290: (0x9188c58f, {'2d2757fb': _LIST_1, 'f9391309': _LIST_2, '3140aebb': _LIST_3, '59682587': _LIST_5, '1466f110': _LIST_8, '75139cd6': _LIST_9, '72c8fc3a': _LIST_42}),  # dinghy
    0x3f119114: (0x402c0938, {'2d2757fb': _LIST_16}),  # jet
    0x443aefb6: (0xa3b70ce1, {'58ebcb76': _LIST_10}),  # voyager
    0x44623884: (0x01e9ad4f, {'58ebcb76': _LIST_10, '2a8f6816': _LIST_12, 'cdac6fc5': _LIST_13, '287b46b3': _LIST_24, 'f49f3c7d': _LIST_15, '1466f110': _LIST_8}),  # caddy
    0x45990315: (0xe1e5b6cf, {'287b46b3': _LIST_24}),  # ridgway
    0x45d56ada: (0xdcf24943, {'58ebcb76': _LIST_10, '3140aebb': _LIST_11, '2a8f6816': _LIST_12, '562e47cd': _LIST_14, '287b46b3': _LIST_24, 'f49f3c7d': _LIST_15, '40c38113': _LIST_6, '312aab15': _LIST_7, '1466f110': _LIST_8, '75139cd6': _LIST_9, '568c4dc1': _LIST_43, '10d5fcf9': _LIST_44}),  # ambulance
    0x4912da6a: (0x4b80236a, {'2d2757fb': _LIST_1, 'f9391309': _LIST_2, '3140aebb': _LIST_3, '36cedde9': _LIST_4, '59682587': _LIST_5, 'cdac6fc5': _LIST_18, '33aa7c14': _LIST_19, '40c38113': _LIST_6, '312aab15': _LIST_7, '1466f110': _LIST_8, '75139cd6': _LIST_9, '72c8fc3a': _LIST_42}),  # hemming
    0x4c80eb0e: (0x5a9a0d44, {'3140aebb': _LIST_11, '40c38113': _LIST_6, '312aab15': _LIST_7, '1466f110': _LIST_8, '75139cd6': _LIST_9, '568c4dc1': _LIST_43}),  # airbus
    0x50f2d941: (0xb3b0865a, {'2d2757fb': _LIST_1, 'f9391309': _LIST_2, '3140aebb': _LIST_3, '36cedde9': _LIST_4, 'cdac6fc5': _LIST_18, '40c38113': _LIST_6, '312aab15': _LIST_7, '1466f110': _LIST_8, '75139cd6': _LIST_9}),  # dibnah
    0x58e49664: (0x3478b0c8, {'3140aebb': _LIST_11, '2a8f6816': _LIST_12}),  # forklift
    0x59b35f0c: (0x3bc85b48, {'58ebcb76': _LIST_10, '562e47cd': _LIST_14, '287b46b3': _LIST_24, 'f49f3c7d': _LIST_15}),  # transgressor
    0x5a82f9ae: (0xd05ceb56, {'58ebcb76': _LIST_10, '3140aebb': _LIST_11, '2a8f6816': _LIST_12, '562e47cd': _LIST_14, 'f49f3c7d': _LIST_15, '10d5fcf9': _LIST_44}),  # hauler
    0x5a9ec131: (0x96948428, {'58ebcb76': _LIST_10, '3140aebb': _LIST_11, '2a8f6816': _LIST_12, '562e47cd': _LIST_14, 'f49f3c7d': _LIST_15, '40c38113': _LIST_6, '312aab15': _LIST_7, '1466f110': _LIST_8, '75139cd6': _LIST_9}),  # brigade
    0x5d0aac8f: (0x1c765f87, {'58ebcb76': _LIST_10, '2a8f6816': _LIST_12, '562e47cd': _LIST_14, '287b46b3': _LIST_24}),  # airtug
    0x5f677ec0: (0xc7373323, {'2d2757fb': _LIST_1, 'f9391309': _LIST_2, '3140aebb': _LIST_3, '36cedde9': _LIST_4, '59682587': _LIST_5, 'cdac6fc5': _LIST_18, '33aa7c14': _LIST_19, '40c38113': _LIST_6, '312aab15': _LIST_7, '1466f110': _LIST_8, '75139cd6': _LIST_9, '578961cd': _LIST_40}),  # shasa
    0x65bca221: (0xe61037dc, {'58ebcb76': _LIST_10, 'cdac6fc5': _LIST_25, '562e47cd': _LIST_14, 'f49f3c7d': _LIST_15}),  # firetruk2
    0x65ec9656: (0x6a4ce228, {'2d2757fb': _LIST_1, 'f9391309': _LIST_2, '3140aebb': _LIST_3, '36cedde9': _LIST_4, '59682587': _LIST_5, 'cdac6fc5': _LIST_18, '33aa7c14': _LIST_19}),  # seaenchantress
    0x6827cf72: (0xde7b4163, {'58ebcb76': _LIST_10, '2a8f6816': _LIST_12, '562e47cd': _LIST_14, 'f49f3c7d': _LIST_15, '40c38113': _LIST_6, '312aab15': _LIST_7, '1466f110': _LIST_8, '75139cd6': _LIST_9}),  # stockade
    0x68874308: (0x40419174, {'2d2757fb': _LIST_1, 'f9391309': _LIST_2, '59682587': _LIST_5, '40c38113': _LIST_6, '312aab15': _LIST_7, '1466f110': _LIST_8, '75139cd6': _LIST_9, '578961cd': _LIST_40, '72c8fc3a': _LIST_42}),  # cretacean
    0x69f61675: (0xb1b1f166, {'2d2757fb': _LIST_1, 'f9391309': _LIST_2, '3140aebb': _LIST_3, '36cedde9': _LIST_4, '59682587': _LIST_5, 'cdac6fc5': _LIST_18, '33aa7c14': _LIST_19, '1466f110': _LIST_8, '75139cd6': _LIST_9}),  # clarion
    0x6c2bb75f: (0xbece1b79, {'2d2757fb': _LIST_1, 'f9391309': _LIST_2, 'cdac6fc5': _LIST_26, '33aa7c14': _LIST_19}),  # calder
    0x7074f39d: (0x94ba1172, {'58ebcb76': _LIST_10, '3140aebb': _LIST_11, '1466f110': _LIST_8, '568c4dc1': _LIST_43}),  # bulldozer
    0x70cb15b3: (0x019b0403, {'58ebcb76': _LIST_10, '3140aebb': _LIST_11, '2a8f6816': _LIST_12, 'cdac6fc5': _LIST_13, '562e47cd': _LIST_14, 'f49f3c7d': _LIST_15}),  # guardiantx2
    0x744ca80d: (0x9f7edb61, {'58ebcb76': _LIST_10, '3140aebb': _LIST_11, '2a8f6816': _LIST_12, '562e47cd': _LIST_14, 'f49f3c7d': _LIST_15, '40c38113': _LIST_6, '312aab15': _LIST_7, '1466f110': _LIST_8, '75139cd6': _LIST_9, '10d5fcf9': _LIST_44}),  # taco
    0x77f52591: (0xcd08ccee, {'58ebcb76': _LIST_10, '3140aebb': _LIST_11, '2a8f6816': _LIST_12, 'cdac6fc5': _LIST_13, '287b46b3': _LIST_24, 'f49f3c7d': _LIST_15, '1466f110': _LIST_8, '75139cd6': _LIST_9, '578961cd': _LIST_41}),  # golfcarthotrod
    0x7a61b330: (0x52bd63a8, {'58ebcb76': _LIST_10, '2a8f6816': _LIST_12, '562e47cd': _LIST_14, 'f49f3c7d': _LIST_15, '40c38113': _LIST_6, '1466f110': _LIST_8, '75139cd6': _LIST_9}),  # benson
    0x7c0d5fbd: (0x9a7bbcdf, {'2d2757fb': _LIST_1, 'f9391309': _LIST_2, '3140aebb': _LIST_3, '36cedde9': _LIST_4, '59682587': _LIST_5, 'cdac6fc5': _LIST_18, '33aa7c14': _LIST_19, '578961cd': _LIST_40}),  # speeder700gt
    0x8332a49a: (0x4f16d5ea, {'2d2757fb': _LIST_1, 'f9391309': _LIST_2, '3140aebb': _LIST_27, '36cedde9': _LIST_28, '59682587': _LIST_29, 'cdac6fc5': _LIST_18}),  # lurepredator
    0x84718d34: (0x7018b2c7, {'58ebcb76': _LIST_10, '3140aebb': _LIST_11, 'cdac6fc5': _LIST_13, '562e47cd': _LIST_14, 'f49f3c7d': _LIST_15, '40c38113': _LIST_6, '312aab15': _LIST_7, '1466f110': _LIST_8, '75139cd6': _LIST_9, '568c4dc1': _LIST_43}),  # coach
    0x8c0b8052: (0x1b9c3588, {'2d2757fb': _LIST_16, '3140aebb': _LIST_11}),  # mallard
    0x8c308d16: (0x3aa11345, {'2d2757fb': _LIST_1, 'f9391309': _LIST_2, '3140aebb': _LIST_3, '36cedde9': _LIST_4, '59682587': _LIST_5, 'cdac6fc5': _LIST_18, '1466f110': _LIST_8}),  # nepa
    0x8e6971d3: (0x17273549, {'2d2757fb': _LIST_16}),  # jet2
    0x920016f1: (0x016159c9, {'2d2757fb': _LIST_16, '3140aebb': _LIST_11, '10d5fcf9': _LIST_44}),  # volatus
    0x928c8bbc: (0x0a923438, {'2d2757fb': _LIST_1, 'f9391309': _LIST_2, '3140aebb': _LIST_30, '36cedde9': _LIST_31, '59682587': _LIST_32, 'cdac6fc5': _LIST_18, '33aa7c14': _LIST_33}),  # skivvy
    0x9a0dc77f: (0x1091a202, {'2d2757fb': _LIST_1, 'f9391309': _LIST_2, 'cdac6fc5': _LIST_18}),  # seacab
    0x9a5b1dcc: (0x2f0cab8f, {'58ebcb76': _LIST_10, '3140aebb': _LIST_11, '2a8f6816': _LIST_12, 'cdac6fc5': _LIST_13, '562e47cd': _LIST_14, 'f49f3c7d': _LIST_15, '40c38113': _LIST_6, '1466f110': _LIST_8, '75139cd6': _LIST_9, '10d5fcf9': _LIST_44}),  # rubble
    0x9c46d824: (0xe63a8533, {'58ebcb76': _LIST_10, '3140aebb': _LIST_11, '2a8f6816': _LIST_12, '562e47cd': _LIST_14, 'f49f3c7d': _LIST_15, '40c38113': _LIST_6, '1466f110': _LIST_8, '75139cd6': _LIST_9, '10d5fcf9': _LIST_44}),  # mb210
    0x9d0450ca: (0xa02cf032, {'2d2757fb': _LIST_16}),  # maverick
    0xa09e15fd: (0x5d157ebd, {'41d16c7e': _LIST_17, '2d2757fb': _LIST_16}),  # valkyrie
    0xa5be6c3c: (0xe8690b0a, {'58ebcb76': _LIST_10, '3140aebb': _LIST_11, 'cdac6fc5': _LIST_13, 'f49f3c7d': _LIST_15, '40c38113': _LIST_6, '1466f110': _LIST_8, '75139cd6': _LIST_9, '568c4dc1': _LIST_43, '10d5fcf9': _LIST_44}),  # bison4
    0xaa8e730d: (0x52233aa7, {'2d2757fb': _LIST_1, 'f9391309': _LIST_2, '3140aebb': _LIST_3, '36cedde9': _LIST_4, 'cdac6fc5': _LIST_18, '40c38113': _LIST_6, '312aab15': _LIST_7, '1466f110': _LIST_8, '75139cd6': _LIST_9, '72c8fc3a': _LIST_42}),  # torlan
    0xb12314e0: (0xfc6a76cb, {'58ebcb76': _LIST_10, '3140aebb': _LIST_11, '2a8f6816': _LIST_12, 'f49f3c7d': _LIST_15, '1466f110': _LIST_34, '75139cd6': _LIST_35}),  # towtruck
    0xb2cf7250: (0x3c78c80f, {'2d2757fb': _LIST_16}),  # nimbus
    0xb79c1bf5: (0x57c265a6, {'2d2757fb': _LIST_16, '3140aebb': _LIST_11}),  # shamal
    0xb822a1aa: (0xdf4cd0f8, {'58ebcb76': _LIST_10, '2a8f6816': _LIST_12, '562e47cd': _LIST_14, '287b46b3': _LIST_24, 'f49f3c7d': _LIST_15, '40c38113': _LIST_6, '312aab15': _LIST_7, '1466f110': _LIST_8, '75139cd6': _LIST_9}),  # riot
    0xbdfea41a: (0xb118205b, {'2d2757fb': _LIST_1, 'f9391309': _LIST_2, '36cedde9': _LIST_4, '59682587': _LIST_5, 'cdac6fc5': _LIST_18}),  # tao
    0xbe819c63: (0x7ad0649c, {'58ebcb76': _LIST_10, 'cdac6fc5': _LIST_13, '562e47cd': _LIST_14, '287b46b3': _LIST_24, 'f49f3c7d': _LIST_15, '40c38113': _LIST_6, '312aab15': _LIST_7, '1466f110': _LIST_8, '75139cd6': _LIST_9, '578961cd': _LIST_41, '568c4dc1': _LIST_43, '10d5fcf9': _LIST_44}),  # rentalbus
    0xc2974024: (0xb80caac0, {'2d2757fb': _LIST_1, 'f9391309': _LIST_2}),  # seashark
    0xc50e1fdc: (0xc8bf48a5, {'2d2757fb': _LIST_1, 'f9391309': _LIST_2, '3140aebb': _LIST_3, '36cedde9': _LIST_4, 'cdac6fc5': _LIST_18, '33aa7c14': _LIST_19, '40c38113': _LIST_6, '312aab15': _LIST_7, '1466f110': _LIST_8, '75139cd6': _LIST_9, '72c8fc3a': _LIST_42}),  # yakuruna
    0xca495705: (0x3e7a0633, {'578961cd': _LIST_41}),  # dodo
    0xcd935ef9: (0x22a64c84, {'58ebcb76': _LIST_10, '3140aebb': _LIST_11, '2a8f6816': _LIST_12, 'cdac6fc5': _LIST_13, 'f49f3c7d': _LIST_15, '40c38113': _LIST_6, '312aab15': _LIST_7, '1466f110': _LIST_8, '75139cd6': _LIST_9, '10d5fcf9': _LIST_44}),  # ripley
    0xd09e6bcd: (0xb24c4aa7, {'58ebcb76': _LIST_10, '562e47cd': _LIST_14, 'f49f3c7d': _LIST_15}),  # ambulance2
    0xd4ae63d9: (0xe40f7042, {'3140aebb': _LIST_11}),  # seasparrow
    0xd80f4a44: (0xd62c3613, {'3140aebb': _LIST_11, '562e47cd': _LIST_14, '287b46b3': _LIST_24, 'f49f3c7d': _LIST_15, '40c38113': _LIST_6, '312aab15': _LIST_7, '1466f110': _LIST_8, '75139cd6': _LIST_9, '10d5fcf9': _LIST_44}),  # patriot3
    0xdff0594c: (0x2df9b0aa, {'58ebcb76': _LIST_10, '2a8f6816': _LIST_12, 'f49f3c7d': _LIST_15}),  # caddy2
    0xe36b87a2: (0xbca08d5a, {'2d2757fb': _LIST_1, 'f9391309': _LIST_2, '3140aebb': _LIST_3, '36cedde9': _LIST_4, '59682587': _LIST_5, 'cdac6fc5': _LIST_18}),  # sedna
    0xe593f7e3: (0xddab84b2, {'2d2757fb': _LIST_1}),  # kayak
    0xe5ba6858: (0x03127ce8, {'58ebcb76': _LIST_10, 'f49f3c7d': _LIST_15}),  # blazer4
    0xebc24df2: (0xce9f7ac0, {'2d2757fb': _LIST_16}),  # swift
    0xf0e46aee: (0xbfddb0a5, {'2d2757fb': _LIST_1, 'f9391309': _LIST_2, '36cedde9': _LIST_36, '59682587': _LIST_37, '1466f110': _LIST_8, '75139cd6': _LIST_9}),  # coastguard
    0xf219af13: (0x7352bf49, {'2d2757fb': _LIST_1, 'f9391309': _LIST_2, '3140aebb': _LIST_38, '36cedde9': _LIST_39, '40c38113': _LIST_6, '312aab15': _LIST_7, '1466f110': _LIST_8, '75139cd6': _LIST_9, '578961cd': _LIST_40}),  # rhode
    0xf57463bb: (0xa5f3f945, {'3140aebb': _LIST_11, '568c4dc1': _LIST_43}),  # bus2
    0xfcfcb68b: (0x183a6592, {'2d2757fb': _LIST_16, '10d5fcf9': _LIST_45}),  # cargobob
}


# Axle finishes have no prior factory menu. Account for all related words
# and inventory IDs, including the ones that cannot be selected.
_AXLE_WORDS = frozenset((
    0x00028631, 0x03a9e102, 0x08c93239, 0x0e7a0feb, 0x1511a446, 0x193a3d89, 0x1b589cc6,
    0x224bc5f4, 0x2b00dee4, 0x2e6744ee, 0x2f2b550e, 0x381a59c3, 0x43d9f020, 0x49b79e7c,
    0x56c94116, 0x56e788f0, 0x5cad8127, 0x75da269a, 0x77d4e733, 0x7a54cfca, 0x889a6c55,
    0x8adba712, 0xa668ffa2, 0xb692de20, 0xd03e3f5a, 0xd0dc393d, 0xd348a411, 0xd6a8be1a,
    0xd89ef5db, 0xdc70043b, 0xde2586dc, 0xe01e86b6, 0xec0402bd, 0xecd9f0d2, 0xed07a7ec,
    0xf28f4fc7, 0xf4637bf9, 0xf966d6c1, 0xfebfcb69,
))
_AXLE_ITEMS = frozenset((
    0x00e1e044, 0x01fd8a6e, 0x06dbbb3f, 0x0bcbb6aa, 0x0e4c75b4, 0x13f1e215, 0x27ef24bb,
    0x2bbb0826, 0x473aff04, 0x4855c45f, 0x50813d3f, 0x54faba7a, 0x5742fbd9, 0x62f98b0e,
    0x7d2db1d1, 0x83e2063f, 0x85ccd9f9, 0x864dd7ba, 0x88d81021, 0x9a2103a6, 0x9b811ebd,
    0x9bc382c0, 0xa44981fc, 0xaeb74529, 0xb501353b, 0xb7ff57bd, 0xb9df58b9, 0xca69541f,
    0xcda3232b, 0xd005cfe7, 0xdc805d7c, 0xea4040f7, 0xf65a38bd, 0xf7f4448f, 0xfdedda07,
    0xff043e87, 0xff668d8c,
))

# A linked part needs one matching textile colour or glass transmission value.
# The outer slot spelling is the hash input used in the inventory.
_REQUIRED_CHANNEL = {
    0x0414deb6: '7eb78bc5',
    0x06eaccf0: '3ff7d4b1',
    0x12c6ed10: 'a00e9bb6',
    0x16160ca0: '32a87bf6',
    0x172cc303: 'a00e9bb6',
    0x1b3a2178: '7eb78bc5',
    0x1d74cdfd: 'a00e9bb6',
    0x1f4af94f: '7eb78bc5',
    0x1fd97ccb: '32a87bf6',
    0x45291cad: 'a00e9bb6',
    0x4c4c75ac: 'a00e9bb6',
    0x513b6098: '7eb78bc5',
    0x5d9df3ec: 'a00e9bb6',
    0x5f48500b: '32a87bf6',
    0x61385e2c: 'a00e9bb6',
    0x6fb411f0: '3ff7d4b1',
    0x79505443: 'a00e9bb6',
    0x7db64f61: '32a87bf6',
    0x80a43924: '32a87bf6',
    0x89d711b0: '32a87bf6',
    0x98dca1cf: 'a00e9bb6',
    0x9fa2a539: 'a00e9bb6',
    0xa68919ee: 'a00e9bb6',
    0xa83393f7: '3ff7d4b1',
    0xa99a2814: '32a87bf6',
    0xaacce8a4: '32a87bf6',
    0xb50a23fb: '32a87bf6',
    0xb8eb1fd7: '32a87bf6',
    0xbc44a5fc: '7eb78bc5',
    0xcb6acd88: '7eb78bc5',
    0xd10fed8f: 'a00e9bb6',
    0xd18886f8: '32a87bf6',
    0xd31a0961: '7eb78bc5',
    0xd6fa8190: '7eb78bc5',
    0xdc8f9a58: '7eb78bc5',
    0xe2463bd1: '32a87bf6',
    0xe6d643c9: 'a00e9bb6',
    0xf1956017: 'a00e9bb6',
    0xf95b2eb3: 'a00e9bb6',
    0xfc2cc028: '32a87bf6',
    0x02d41a6b: 'a00e9bb6',
    0x0bf79fac: '3ff7d4b1',
    0x119237e7: '32a87bf6',
    0x1ea2c502: 'a00e9bb6',
    0x2d2061fd: '32a87bf6',
    0x759572e6: '7eb78bc5',
    0x852b9f34: '3ff7d4b1',
    0x9ab5f228: 'a00e9bb6',
    0x9e9d73f0: 'a00e9bb6',
    0xa3f0849d: '3ff7d4b1',
    0xa415828d: 'a00e9bb6',
    0xa7eae4b2: '7eb78bc5',
    0xb3d51e5f: '7eb78bc5',
    0xc13eb932: '32a87bf6',
    0xc8754da6: '32a87bf6',
    0xd5b96227: '3ff7d4b1',
    0xe598e636: '3ff7d4b1',
    0xed0d96d6: '7eb78bc5',
    # Steering wheel, dashboard and headliner links.
    0x30adfe19: '7eb78bc5',
    0x34989169: 'a00e9bb6',
    0x3920f9db: '32a87bf6',
    0x45555cf5: 'a00e9bb6',
    0x48e3289d: '7eb78bc5',
    0x48f2fe58: 'a00e9bb6',
    0x4992648f: '32a87bf6',
    0x4ba5b062: 'a00e9bb6',
    0x53796e68: 'a00e9bb6',
    0x53ae062a: '32a87bf6',
    0x55ebcaa8: '3ff7d4b1',
    0x56fa1a4a: 'a00e9bb6',
    0x573ab4b6: 'a00e9bb6',
    0x5d2e8d24: '7eb78bc5',
    0x6b42d88c: '7eb78bc5',
    0x6b6e8c17: 'a00e9bb6',
    0x708876eb: '3ff7d4b1',
    0x758daa04: '3ff7d4b1',
    0x76b30b0e: 'a00e9bb6',
    0x84eb439f: 'a00e9bb6',
    0x8ebd048b: '32a87bf6',
    0x96fc8ceb: '3ff7d4b1',
    0xb4ffd0b4: '3ff7d4b1',
    0xb6f00609: '32a87bf6',
    0xb6f9540b: 'a00e9bb6',
    0xbba5933d: '32a87bf6',
    0xd24943b1: 'a00e9bb6',
    0xdabc7892: 'a00e9bb6',
    0xdee75a5d: '32a87bf6',
    0xe07e9b46: 'a00e9bb6',
    0xebf8b742: '32a87bf6',
    0xf317660f: 'a00e9bb6',
    0xf429e0ef: '3ff7d4b1',
    0xf7081bc2: '32a87bf6',
    # Window routing parts select the existing A, B or C transmission.
    0x082dc138: '8eca95b0',
    0x2b1c3691: 'a008b82c',
    0x2fa4bf9e: 'a6c3459d',
    0x3d6b5b2b: '8eca95b0',
    0x59ac1fd7: '8eca95b0',
    0x689dbdba: 'a008b82c',
    0x68db4388: '8eca95b0',
    0x83f17461: 'a6c3459d',
    0x951d9c0c: 'a008b82c',
    0xb370d8b2: 'a6c3459d',
    0xde6c6db6: 'a6c3459d',
    0xfcdfaa9c: 'a008b82c',
}


def available(model, spec, words, children, slot_id):
    entry = MODELS.get(model)
    if not entry or entry[0] != spec:
        return {}
    import garagefactory as gf
    out = {}
    for slot, parts in entry[1].items():
        sh = slot_id(SLOTS[slot][0])
        group, items = (_AXLE_WORDS, _AXLE_ITEMS) if slot == 'f49f3c7d' else (gf.GROUPS[slot], gf.ITEMS[slot])
        if any(row['slot'] == sh or row['item'] in items for row in children):
            continue
        saved = [w for w in words if w in group]
        if len(saved) != 1 or saved[0] not in parts:
            continue
        channels = {_REQUIRED_CHANNEL[w] for w in parts if w in _REQUIRED_CHANNEL}
        if channels:
            # Keep existing factory restorations available. Only extend a list
            # when its saved source and selected channel are unambiguous.
            original = gf.OPTIONS.get(model, {}).get(slot, ())
            valid = {key for key in channels if sum(w in gf.GROUPS[key] for w in words) == 1}
            if saved[0] in _REQUIRED_CHANNEL and _REQUIRED_CHANNEL[saved[0]] not in valid:
                parts = original
            else:
                parts = tuple(w for w in parts
                              if w in original or w not in _REQUIRED_CHANNEL or _REQUIRED_CHANNEL[w] in valid)
            if len(parts) < 2 or saved[0] not in parts:
                continue
        # Keep the original menu order even after a newly added part is saved.
        previous = gf.OPTIONS.get(model, {}).get(slot, ())
        out[slot] = tuple(w for w in previous if w in parts) + tuple(w for w in parts if w not in previous)
    return out


def describe(panels, labels, names, colors):
    for slot, parts in panels.items():
        labels[slot] = SLOTS[slot][1]
        for word in parts:
            key = '%08x' % word
            names[key] = NAMES[word]
            colors.pop(key, None)
