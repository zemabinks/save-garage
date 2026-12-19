"""Experimental replacement-part colours and wear on base-spec parked records.

Require a single saved part in this exact channel. The common list has
separate IDs for the two channels. Keep model-specific factory choices
first, including any original wear values whose coat definitions differ.
A swatch represents the local HQ palette. Other known values are named
separately where the two palette readings disagree.
"""

SLOTS = {
    'd9e0e552': ('replacement_part1_wear', 'Replacement colour 1 · finish and wear'),
    '4240f27e': ('replacement_part1_colour', 'Replacement colour 1'),
    'a23f3b0d': ('replacement_part2_wear', 'Replacement colour 2 · finish and wear'),
    '6333473d': ('replacement_part2_colour', 'Replacement colour 2'),
}

# Model → base specification and slots with a saved example.
# A single ID is the original value on a model with no earlier list.
MODELS = {
    0x02e19879: (0x1f1fc479, {  # tiptruck
        '4240f27e': None, '6333473d': None, 'a23f3b0d': None, 'd9e0e552': None,
    }),
    0x0a90ed5c: (0xac7440a2, {  # phantom3
        '4240f27e': None, '6333473d': None, 'a23f3b0d': None, 'd9e0e552': None,
    }),
    0x0bee388d: (0x2fd6b71d, {  # digger
        'a23f3b0d': 0xf9cd880e, 'd9e0e552': 0x5b569236,
    }),
    0x21eee87d: (0x975cd01f, {  # packer
        '4240f27e': None, '6333473d': None, 'a23f3b0d': None, 'd9e0e552': None,
    }),
    0x2954a08a: (0xb9befc06, {  # iota
        '4240f27e': None, '6333473d': None, 'a23f3b0d': None, 'd9e0e552': None,
    }),
    0x32b91ae8: (0x133b5da6, {  # biff
        '4240f27e': None, '6333473d': None, 'a23f3b0d': None, 'd9e0e552': None,
    }),
    0x35ed670b: (0xead13a83, {  # mule
        '4240f27e': None, '6333473d': None, 'a23f3b0d': None, 'd9e0e552': None,
    }),
    0x3d6aaa9b: (0x59b4e6e4, {  # freight
        'a23f3b0d': 0x7f5777a6, 'd9e0e552': 0x19c04ef8,
    }),
    0x45d56ada: (0xdcf24943, {  # ambulance
        'a23f3b0d': 0x7f5777a6, 'd9e0e552': 0x133dd64b,
    }),
    0x58e49664: (0x3478b0c8, {  # forklift
        'a23f3b0d': 0x7f5777a6, 'd9e0e552': 0x26736e43,
    }),
    0x59b35f0c: (0x3bc85b48, {  # transgressor
        '4240f27e': 0x07a51890, '6333473d': 0x9082d434, 'a23f3b0d': 0xca50a6d2, 'd9e0e552': 0xc3f86f2e,
    }),
    0x5a82f9ae: (0xd05ceb56, {  # hauler
        '4240f27e': None, '6333473d': None,
    }),
    0x5d0aac8f: (0x1c765f87, {  # airtug
        'a23f3b0d': None, 'd9e0e552': None,
    }),
    0x5e2e6cb6: (0xa48aa301, {  # crane
        'a23f3b0d': 0x7f5777a6, 'd9e0e552': 0x133dd64b,
    }),
    0x7074f39d: (0x94ba1172, {  # bulldozer
        'a23f3b0d': 0x1934ebfc, 'd9e0e552': 0x19c04ef8,
    }),
    0x70cb15b3: (0x019b0403, {  # guardiantx2
        '4240f27e': None, '6333473d': None,
    }),
    0x744ca80d: (0x9f7edb61, {  # taco
        '4240f27e': 0xb89521e7, '6333473d': 0x22935640,
    }),
    0x7a61b330: (0x52bd63a8, {  # benson
        '4240f27e': None, '6333473d': None, 'a23f3b0d': None, 'd9e0e552': None,
    }),
    0x810369e2: (0xe46ef6a3, {  # dump
        'a23f3b0d': 0xca50a6d2, 'd9e0e552': 0x19c04ef8,
    }),
    0x9a5b1dcc: (0x2f0cab8f, {  # rubble
        '4240f27e': None, '6333473d': None, 'a23f3b0d': None, 'd9e0e552': None,
    }),
    0x9c46d824: (0xe63a8533, {  # mb210
        '4240f27e': None, '6333473d': None, 'a23f3b0d': None, 'd9e0e552': None,
    }),
    0xa5be6c3c: (0xe8690b0a, {  # bison4
        '4240f27e': None, '6333473d': None,
    }),
    0xb12314e0: (0xfc6a76cb, {  # towtruck
        '4240f27e': None, '6333473d': None, 'a23f3b0d': None, 'd9e0e552': None,
    }),
    0xbe819c63: (0x7ad0649c, {  # rentalbus
        '4240f27e': None, '6333473d': None, 'd9e0e552': 0x58c66bc7,
    }),
    0xd80f4a44: (0xd62c3613, {  # patriot3
        '4240f27e': None, '6333473d': None,
    }),
}

# Paired part IDs, menu colour and display name. None means the pack omits the ID.
_PALETTE = (
    (0x042de822, 0xa7ee0648, '0d0d0d', 'Black · HQ #0D0D0D · Palette unknown'),
    (0x99c3f7fc, 0x52178b92, '1f1f1f', 'Pure Black · HQ #1F1F1F · Palette #464646'),
    (0x60a9c57f, 0xfd2bdc0f, '262626', 'Ink Black · HQ #262626 · Palette #464444'),
    (0x88f0c37d, 0xf6775da9, '252525', 'Onyx Black · HQ #252525 · Palette #494949'),
    (0xe6031d90, 0xf2611982, '363636', 'Raven Black · HQ #363636 · Palette #494949'),
    (0x91d6ac71, 0xecfe7900, '232323', 'Graphite Black · HQ #232323 · Palette #494949'),
    (0x80be8eb2, 0x5a588eba, '25282e', 'HQ #25282E · Palette #45474C'),
    (0xac9efaaf, 0x5741b440, '23292e', 'Gunmetal · HQ #23292E · Palette #494C4E'),
    (0x7d8c9097, 0x9ab2814a, '383430', 'Anthracite Grey · HQ #383430 · Palette #4E4C4A'),
    (0x438bdb82, 0xed7cb064, '474747', '#474747'),
    (0xb5256374, 0xb5203113, '585654', 'Chalk Grey · #585654'),
    (0x7fd3aee8, 0x0bbc3c6f, '646464', 'Granite Grey · #646464'),
    (0x032363f4, 0x1263cdb0, '858585', 'Quartz Grey · #858585'),
    (0xc82f6e6a, 0xd228f3c3, '565758', 'Cashmere Grey · #565758'),
    (0x27c87d9f, 0x54ae6cb4, '82828a', 'Storm Grey · #82828A'),
    (0xbdd11d03, 0xae758707, '404243', 'Smoke Grey · HQ #404243 · Palette #4F4F4F'),
    (0xd4d34384, 0x6cdf7baa, '5a5a5a', 'Lead Grey · #5A5A5A'),
    (0x63898bee, 0x2510e729, '6a6a6a', 'Iron Grey · #6A6A6A'),
    (0x4c40497e, 0x5e813c00, '6d7b8f', 'Cadet Grey · #6D7B8F'),
    (0xfc60444b, 0x36d891cd, 'cdcdcd', 'Harbor Grey · HQ #CDCDCD · Palette #D8D6D0 / #E6E5E2'),
    (0x82e166ce, 0xd032e38a, 'b2b2b7', 'Cloud Grey · #B2B2B7'),
    (0xa4d10587, 0x4879d584, 'bebebe', 'Rhino Grey · #BEBEBE'),
    (0x7a254d03, 0x5266c41f, '6d6d6d', 'HQ #6D6D6D · Palette #838282'),
    (0x98635a30, 0x689b7d54, '4f4b49', 'Ash Grey · #4F4B49'),
    (0xc05577aa, 0x32c135dc, '808181', '#808181'),
    (0x3d0d746b, 0xdd4ac5aa, '646469', 'Fossil Grey · #646469'),
    (0xa73609b8, 0x0c1c2828, '7f766c', 'Lava Grey · #7F766C'),
    (0x710fab30, 0xdc35e8cc, '515459', 'Steel Grey · #515459'),
    (0xf3c0cd4e, 0xa368a6c6, '34383b', 'Dark Silver · HQ #34383B · Palette #4B4F51'),
    (0x9b6a291c, 0xb25bb22e, '323b47', 'HQ #323B47 · Palette #4B5056'),
    (0xaf0d24ea, 0xa75304ca, '333333', 'Stone Silver · HQ #333333 · Palette #4B4A4A'),
    (0x7458f298, 0x0c789c9a, '272b30', 'Midnight Silver · HQ #272B30 · Palette #44494F'),
    (0xb0ab86d2, 0x26ed1e1a, '37393a', 'Diamond Silver · HQ #37393A · Palette #505050'),
    (0x3a61468b, 0xe0d5dffe, '4a4c4e', '#4A4C4E'),
    (0x497f2aac, 0x362d72c1, 'b4b4b4', 'Brilliant Silver · #B4B4B4'),
    (0x05b097c3, 0xa924e10d, '6f7278', 'Silver · HQ #6F7278 · Palette #999BA0'),
    (0x4a0033c7, 0xd7e1f471, '777c87', 'Blue Silver · #777C87'),
    (0x4f4872f6, 0xc1a35bac, '526c8d', 'London Grey · #526C8D'),
    (0xf2718899, 0x4951173e, 'b3b9c9', 'Frost White · #B3B9C9'),
    (0xbfafbf8e, 0x22935640, 'd7d7d7', 'White · HQ #D7D7D7 · Palette #D8D8D8 / #D9D9D9'),
    (0xb5d95d5f, None, 'ffffff', 'Pure White · #FFFFFF'),
    (0xd746ca24, 0x7b0caf3a, 'bab4a4', '#BAB4A4'),
    (0xb89521e7, 0x5d5698b0, 'c3c3c3', 'Off White · HQ #C3C3C3 · Palette #D8D8D8 / #E6E6E6'),
    (0xe1a57a2f, 0x56b96611, 'b8b8b8', 'HQ #B8B8B8 · Palette #BAB8B8'),
    (0x503d7df7, 0x0a1f6b1d, 'b8a582', 'Cream · #B8A582'),
    (0xb622f836, 0xabbf4b0a, '330000', 'Black Red · HQ #330000 · Palette #670707'),
    (0x87b99b19, 0xfb57dda1, '570900', 'Dark Red · HQ #570900 · Palette #690000'),
    (0x55ee9053, 0x22350452, '9e0000', 'Red · #9E0000'),
    (0x94ad3e86, 0x39dda65c, 'bf0606', 'Bright Red · #BF0606'),
    (0xa0a2d90d, 0x57ab7227, '8a0b00', 'Torino Red · #8A0B00'),
    (0xc38a78a8, 0xd004ea7b, 'd40000', 'Formula Red · HQ #D40000 · Palette #B50202'),
    (0xcca9263b, 0xe52c579e, '781616', 'Graceful Red · #781616'),
    (0x78193b12, 0xb357241e, '661313', 'Garnet Red · #661313'),
    (0xb0ec738f, 0x662f9fbe, '923b41', 'Light Garnet Red · #923B41'),
    (0xc758efac, 0x04afb2d5, '8c3b3b', 'Worn Red · #8C3B3B'),
    (0x591f72fd, 0x09433783, '822300', 'Desert Red · #822300'),
    (0x822181fc, 0x7221cf0b, '730922', 'Cabernet Red · #730922'),
    (0x81fbb89f, 0xd17b7459, '7d0017', 'Candy Red · #7D0017'),
    (0xb2ea0686, 0x82978196, '8f481f', 'Golden Red · #8F481F'),
    (0x0152d96b, 0x82419726, 'aa250e', 'Blaze Red · #AA250E'),
    (0x0cd2b1a1, 0x6c6fd2fe, 'ab2503', 'Lava Red · #AB2503'),
    (0x0c9d5382, 0x96208d2b, '800120', 'Mahogany · #800120'),
    (0x07a51890, 0x4be85102, '57171e', 'Maroon · HQ #57171E · Palette #693037'),
    (0xc0acdfd3, 0x9082d434, '9c000e', 'Torero Red · #9C000E'),
    (0xe841baf7, 0xc2f454e7, '442128', 'Plum Red · HQ #442128 · Palette #67333D'),
    (0x3b633a84, 0x923616d7, '943d03', 'Sunrise Orange · #943D03'),
    (0xb199cb4a, 0x941b7749, 'bd4800', 'HQ #BD4800 · Palette #BA7A27'),
    (0x2fce6464, 0x66c53976, 'ab3f00', 'Orange · HQ #AB3F00 · Palette #AB6800'),
    (0x13399a59, 0x1dd9a50b, 'eb9617', 'Amber Orange · HQ #EB9617 · Palette #DA7A17'),
    (0x91435e93, 0xef137b4a, 'feae1d', 'Gold Orange · HQ #FEAE1D · Palette #D49D39'),
    (0x2ca584a3, 0x7f84e764, 'f56a2a', 'Fire Orange · HQ #F56A2A · Palette #D27924'),
    (0xa737350a, 0xc7500133, 'c5613c', '#C5613C'),
    (0x648bcb3e, 0x9da9221a, '7f3715', 'Rust Orange · #7F3715'),
    (0x6b7c3930, 0xbff4aeef, 'e05707', 'HQ #E05707 · Palette #B6561E'),
    (0xcc00c8ac, 0x800829d6, 'de6910', 'Bright Orange · HQ #DE6910 · Palette #BF5A0E'),
    (0xa604e560, 0x0317e556, 'cc8b4e', 'Worn Orange · #CC8B4E'),
    (0x246c0b53, 0x9685663e, 'd6a97c', 'Worn Light Orange · #D6A97C'),
    (0x3c092d05, 0x48340c26, 'f27e11', 'Taxi Yellow · HQ #F27E11 · Palette #C47E13'),
    (0xfbc4818c, 0xab2d3b4c, 'd9a600', 'Race Yellow · #D9A600'),
    (0x2f390c52, 0xdecb94d4, 'bfba17', 'Yellow Bird · HQ #BFBA17 · Palette #999529'),
    (0xe70412a3, 0xdc565d6e, 'd4b044', 'Mustard Yellow · HQ #D4B044 · Palette #BFA041'),
    (0x615e4c44, 0x00683ec3, 'd6d300', 'Lemon Yellow · HQ #D6D300 · Palette #C6C309'),
    (0x951be671, 0x1363ec31, 'ffda04', 'Canary Yellow · HQ #FFDA04 · Palette #D1B409'),
    (0x819e0182, 0xbc4b5717, 'fdcb18', 'HQ #FDCB18 · Palette #C9A115'),
    (0x47a5fafe, 0xf1c9370c, 'e6a216', 'Honey Yellow · #E6A216'),
    (0x9851cdef, 0xfd7cb317, '85612c', 'Yellow Bronze · #85612C'),
    (0x0a7d9732, 0xd3ba157f, '9e7242', 'Classic Gold · #9E7242'),
    (0x94b56235, 0x9cc1f04f, 'dbd172', 'Cream Gold · HQ #DBD172 · Palette #FFF382'),
    (0x3c49a2c1, 0xe0c5d408, '877868', 'Champagne · #877868'),
    (0x4f04ef87, 0xa5ccbd70, '918264', 'Dark Champagne · #918264'),
    (0x3c5c3cd7, 0x473b5963, '85785f', 'Dark Ivory · #85785F'),
    (0xd879f91d, 0x42896612, '9e8c77', 'Honey Beige · #9E8C77'),
    (0x53e9235e, 0xfc86bea9, '8c601d', 'Golden Brown · #8C601D'),
    (0xe354e298, 0x25f42ec5, '5c2504', 'Choco Orange · #5C2504'),
    (0x550333bb, 0xfb74e83c, '543713', 'Choco Brown · #543713'),
    (0x4823e0d6, 0xeda0ca8d, '453328', 'Dark Beechwood Brown · HQ #453328 · Palette #544135'),
    (0xc67dc266, 0xcb8c08e1, '6b5651', 'Beechwood Brown · #6B5651'),
    (0xc9928b3c, 0xba42d7dc, '82493e', 'Biston Brown · #82493E'),
    (0x4e22e2cd, 0x9629f455, '665b54', 'Worn Brown · #665B54'),
    (0xae9bbc27, 0x2464ad66, '524541', 'Worn Dark Brown · #524541'),
    (0x8a3d1984, 0xeb2f0364, '694832', 'Medium Brown · #694832'),
    (0x0f6101cb, 0x4e763371, '6f533e', 'Cedar Brown · #6F533E'),
    (0x9509ebf6, 0x9b232197, '423825', 'Umber Brown · HQ #423825 · Palette #524630'),
    (0xfdeb1709, 0x362f71d4, '706c66', 'Oyster Beige · #706C66'),
    (0x7dedeee4, 0xb01afee6, '7f766c', 'Cotton Brown · #7F766C'),
    (0x792dc5bd, 0xa42f2258, '5c4e42', 'Gray Brown · #5C4E42'),
    (0xfb5b52f5, 0x9bf64330, '5f554b', 'Night Brown · #5F554B'),
    (0xd962e3f3, 0x22d7ab51, '5d4837', 'Mocha Brown · HQ #5D4837 · Palette #6D6157'),
    (0x60a9a22f, 0xe66a80bc, '894b33', '#894B33'),
    (0x78fadc16, 0x83cf8df7, '4a3a35', 'Hickory Brown · HQ #4A3A35 · Palette #544540'),
    (0x78011b29, 0x3f321268, '784d18', '#784D18'),
    (0x72c25e50, 0x6e274730, '3d2700', 'Brown · HQ #3D2700 · Palette #544935'),
    (0xfa414aaa, 0x4738c9bc, '7a6b58', 'Faded Brown · #7A6B58'),
    (0xa49078c9, 0x4b2ae445, '826d58', 'Light Brown · #826D58'),
    (0x55c3eb56, 0xffb01246, '8c785a', 'Straw Beige · #8C785A'),
    (0xded7a1be, 0xfb3eb318, '7a7262', 'Worn Straw Beige · #7A7262'),
    (0x929882af, 0x43020b55, '736b5d', 'Pueblo Beige · #736B5D'),
    (0x4fa8d150, 0x9079505a, 'bfb7a0', 'Oat Beige · #BFB7A0'),
    (0xcc420664, 0xcd2d6df5, 'a08874', 'Dark Beige · #A08874'),
    (0xadb38202, 0x22662862, 'decfb8', 'Thunder Beige · #DECFB8'),
    (0xf9fcdda3, 0x28cd9e78, '7d7670', 'Pastel Beige · #7D7670'),
    (0x6a439526, 0x0fdb7968, 'f2df90', 'Ivory Beige · HQ #F2DF90 · Palette #C8B772'),
    (0x9640f784, 0x85238ba9, 'ad9277', 'Camel Beige · #AD9277'),
    (0xbae80e6e, 0x7328db36, 'bfaa7e', 'Desert Tan · #BFAA7E'),
    (0x9875c40d, 0x6d192ec6, '9e8868', 'Desert Brown · #9E8868'),
    (0x0ad011f2, 0x6e1ed143, 'a1896c', 'Beach Sand · #A1896C'),
    (0xda62ff7f, 0x26da8ecc, '998d73', 'Sun Bleached Sand · HQ #998D73 · Palette #89806C'),
    (0x2fadf618, 0xd8b6676e, '4a4d2e', 'Moss Brown · HQ #4A4D2E · Palette #515435'),
    (0xea7a1171, 0x2f1ebb35, '4d4427', 'Olive Drab · HQ #4D4427 · Palette #4C4D26'),
    (0x9c262fcd, 0x5d22c73f, '4f5c3f', 'Olive Green · #4F5C3F'),
    (0x82f2db8f, 0xec411f78, '585c39', 'Olive Army Green · #585C39'),
    (0xa2098377, 0x8adf9148, '12331b', 'Hunter Green · HQ #12331B · Palette #1B4B28'),
    (0x9e27dc88, 0x3feaea7d, '475c47', '#475C47'),
    (0x087434de, 0x1be25bc8, '113b00', 'Forest Green · HQ #113B00 · Palette #454E41'),
    (0xb3225ba3, 0x80dde896, '002622', 'Dark Green · HQ #002622 · Palette #344F38'),
    (0xfc8a7fd0, 0xb1a00c78, '2f4233', 'Worn Dark Green · HQ #2F4233 · Palette #445047'),
    (0xe7975bd0, 0x5304b2a7, '0d5713', 'Green · #0D5713'),
    (0x8cbe4dce, 0xe77a509b, '04451a', 'Util Green · HQ #04451A · Palette #3E5D44'),
    (0x42ee9224, 0xcd323341, '093b1e', 'Racing Green · HQ #093B1E · Palette #0D532A'),
    (0x52ba2288, 0x4fd53771, '26481f', 'HQ #26481F · Palette #305728'),
    (0x7fcf9a02, 0x2f29c996, '7da674', 'HQ #7DA674 · Palette #94C589'),
    (0x440d0a28, 0x1c1955ef, '828a5a', 'Pistachio Green · HQ #828A5A · Palette #848774'),
    (0xbe00aaf4, 0x54a7f62f, '61815e', 'Sage Green · #61815E'),
    (0x87973910, 0xbf0fa571, '8b8f63', 'Uniform Green · HQ #8B8F63 · Palette #8A8778'),
    (0xdcdcb3a5, 0x7cbac57e, '678900', 'Pear Green · #678900'),
    (0xea7831a5, 0xe50c0fd4, '95a86d', 'Crocodile Green · #95A86D'),
    (0x020d2073, 0x7a391419, 'a7b580', 'Light Olive Green · #A7B580'),
    (0xd95ec889, 0xa109d603, '98cc50', 'Chartreuse Green · HQ #98CC50 · Palette #A9E458'),
    (0xb1d4f0f0, 0x8c21409f, '4bc415', 'Parakeet Green · #4BC415'),
    (0x1b2ca7f0, 0xbad6d826, '26481f', 'HQ #26481F · Palette #2E5526'),
    (0x573a7a8d, 0xdce3ccfa, '40a756', 'Emerald Green · #40A756'),
    (0xe315b8ad, 0x0df46375, '4ec553', '#4EC553'),
    (0x90c1c3e7, 0xf66bd9b6, '459f25', 'Slime Green · #459F25'),
    (0xd1244096, 0x77635b5f, '7d8b7e', 'Ice Green · #7D8B7E'),
    (0x052a784b, 0xc6f0e6c4, '2e5444', 'HQ #2E5444 · Palette #048180'),
    (0xff00050a, 0x3e0a6752, '466152', 'Jungle Green · #466152'),
    (0x689d5d2c, 0x4a4f82c3, '56963b', 'Bright Green · #56963B'),
    (0x7e75d8f8, 0xd8a182c5, '6eb800', 'Lime · HQ #6EB800 · Palette #568F00'),
    (0x84cba0a4, 0x459483ca, '418503', 'Lime Green · #418503'),
    (0x14c83d59, 0x104145c8, '47783c', 'Securicor Green · #47783C'),
    (0x43e79fcc, 0xdc02f144, '3a4d39', 'Worn Green · #3A4D39'),
    (0x557c011f, 0x1e53c059, '00403a', 'Sea Green · HQ #00403A · Palette #034C45'),
    (0x44dd15cf, 0xc4da715d, '214537', 'Dark Sea Green · HQ #214537 · Palette #274D3E'),
    (0x6807f8e9, 0x9c053a92, '6b8f85', 'Sea Wash · #6B8F85'),
    (0x174dae2f, 0x6bde71c4, '0e4b4f', 'Gasoline Blue Green · #0E4B4F'),
    (0xab3cebe0, 0x46a5e3d4, '3a4f5e', 'Sea Foam Blue · #3A4F5E'),
    (0x43a9cdf5, 0x3e39d2ae, '142a3d', 'HQ #142A3D · Palette #46515B'),
    (0x1f94b383, 0x90a4d35d, '001329', 'Black Blue · HQ #001329 · Palette #444F5E'),
    (0x246908b8, 0x60060b11, '10214a', 'Dark Blue · #10214A'),
    (0xc2ea2036, 0xc30f20f7, '1e2042', 'Midnight Blue · HQ #1E2042 · Palette #30525E'),
    (0xbf81f0e1, 0xed07cf6e, '001c32', 'Nightshade Blue · HQ #001C32 · Palette #525166'),
    (0xfadced6c, 0x4e4ba856, '112d69', 'Blue · HQ #112D69 · Palette #0F1C69'),
    (0x952ceb2a, 0x48b63221, '001c59', 'Met Blue · HQ #001C59 · Palette #1A4673'),
    (0x90ed99c4, 0xe69fdf01, '1f3e73', 'Lightning Blue · #1F3E73'),
    (0xa3705c8c, 0x4633e794, '1c2f4f', 'Saxony Blue · HQ #1C2F4F · Palette #273C5E'),
    (0x09528108, 0x2afee402, '004266', '#004266'),
    (0xdd714c63, 0xa2327bcb, '006f9d', 'Spinnaker Blue · #006F9D'),
    (0x10372cea, 0xca7c4c61, '07143d', 'Galaxy Blue · HQ #07143D · Palette #10256B'),
    (0xcfb4934f, 0x2be1138d, '384054', 'Harbor Blue · HQ #384054 · Palette #4B546B'),
    (0x38fd49a8, 0x85749988, '3b4e78', 'Mariner Blue · #3B4E78'),
    (0x0ac01df3, 0x71546def, '284357', 'Nautical Blue · HQ #284357 · Palette #375871'),
    (0x47624f6d, 0x023970ec, '5f6e7c', 'Steel Blue · #5F6E7C'),
    (0x04e044a0, 0x7423e926, '359ba1', 'Turquoise · HQ #359BA1 · Palette #388A8E'),
    (0x7b4417ac, 0xecef5dbd, '2058c5', 'Bold Blue · #2058C5'),
    (0x14324168, 0xf7421813, '3dccc7', 'Light Turquoise · HQ #3DCCC7 · Palette #80B8CE'),
    (0x6bcbef01, 0x792cedd0, '5ba3f0', 'Baby Blue · HQ #5BA3F0 · Palette #94ABC3'),
    (0x1a6fb3aa, 0xa2ebeece, '12298c', 'Dark Brilliant Blue · HQ #12298C · Palette #33679D'),
    (0x8d9e713e, 0x7b948111, '1b6bc7', 'Azure Blue · #1B6BC7'),
    (0xa68cacc1, 0xa820407f, '293851', 'Prussian Blue · HQ #293851 · Palette #344561'),
    (0x817db87b, 0x2eba4bf2, '9abac5', '#9ABAC5'),
    (0x0b253bc4, 0x78916730, '0ca7c3', 'Electric Blue · HQ #0CA7C3 · Palette #0FB1AE'),
    (0x42dd6169, 0x9b0fb9e4, '2b537c', 'Denim Blue · #2B537C'),
    (0xa3e1be80, 0x463f8659, '00999c', 'Breakfast Blue · HQ #00999C · Palette #377D7E'),
    (0xb79f1858, 0xb7d562ad, '19b3b0', 'Bright Breakfast Blue · HQ #19B3B0 · Palette #4DC8C6'),
    (0x23cf1513, 0x33c13c2e, '107df0', 'French Blue · #107DF0'),
    (0xf774531d, 0x74909cd4, '0f357d', 'HQ #0F357D · Palette #445893'),
    (0x03d1dee2, 0x71731f9e, 'a2cfed', '#A2CFED'),
    (0x67c06934, 0x03900074, '4ecccf', 'Mist Blue · HQ #4ECCCF · Palette #55BCC5'),
    (0x806ae04f, 0xafc5b850, '153951', 'Space Blue · HQ #153951 · Palette #225475'),
    (0x31eeedd0, 0xe8c944c2, '2571db', 'HQ #2571DB · Palette #436ECF'),
    (0x56baba13, 0x23457196, '074eb8', 'Admiral Blue · HQ #074EB8 · Palette #036FC5'),
    (0xb6c618be, 0x0caff396, '497987', 'Planet Blue · #497987'),
    (0x60edd222, 0x817b412b, '508dbf', 'Bright Sky Blue · #508DBF'),
    (0x93714ee0, 0xf98b72f6, '3e627a', 'Surf Blue · #3E627A'),
    (0xfc7fc427, 0x194054d3, '8d9fb8', 'Diamond Blue · #8D9FB8'),
    (0xde9d1592, 0x13d2201b, '18a6c9', 'Maui Blue Poly · HQ #18A6C9 · Palette #1EAACD'),
    (0xbe34dee9, 0x64cb1124, '006cab', 'Util Bright Blue · #006CAB'),
    (0xcc5fd651, 0x3edc2a99, '0055c4', 'Bright Blue · #0055C4'),
    (0x68bedc5f, 0x3607e5a2, '0e316d', 'Ultra Blue · HQ #0E316D · Palette #28529B'),
    (0xd8d3554a, 0xf8e935ae, '3c4152', 'Worn Blue · HQ #3C4152 · Palette #4D5262'),
    (0xa2f6df35, 0xae8ac790, '50398b', 'Indigo · #50398B'),
    (0x5e8b8e31, 0x5c96d270, '332f59', 'Purple Blue · HQ #332F59 · Palette #4D3F7A'),
    (0x284666c4, 0xe718fafe, '180026', 'Black Purple · HQ #180026 · Palette #4D086E'),
    (0xea89a3eb, 0xa4c82d4f, '320b38', 'Eggplant Purple · HQ #320B38 · Palette #561260'),
    (0x3db1ae2b, 0x04b4d039, '54285e', 'HQ #54285E · Palette #63306E'),
    (0x165897d8, 0xaec8ce2d, '862ecc', 'Pure Violet · #862ECC'),
    (0x0d22814b, 0x9d7f5630, '7e3c4d', '#7E3C4D'),
    (0x85decac9, 0x050aac63, '7d0046', 'Dark Magenta · #7D0046'),
    (0x38758d4f, 0xc80632ab, '320642', 'Purple Met · HQ #320642 · Palette #55196E'),
    (0x9d769b5c, 0xc567cbc1, 'db2c7b', 'Hot Pink · #DB2C7B'),
    (0x6010501f, 0xba656c58, 'b381a0', 'Baby Pink · #B381A0'),
    (0xff5b8964, 0x96e78ed6, 'd68383', 'Salmon Pink · #D68383'),
    (0x97e502d3, 0x5ebdb557, 'bd5246', 'Vermillion Pink · #BD5246'),
    (0x3e67c474, 0x8306cced, 'be8b8f', 'Crepe Pink · #BE8B8F'),
    (0x43140f1c, 0x908bb829, 'a65872', 'Charm Pink · #A65872'),
    (0xb72011d7, 0xad9127a4, '733f49', '#733F49'),
    (0x86700036, 0x68392d72, '8c627c', 'Pearl Pink · #8C627C'),
    (0x61096692, 0xfeeac315, '802d45', 'Dark Pink · #802D45'),
    (0x0efbde11, 0x79db72eb, 'b35286', 'HQ #B35286 · Palette #775E6F'),
    (0x399b94cd, 0x0fade0f5, 'ab505f', 'Rose Pink · #AB505F'),
    (0x8ad68279, 0x319db30f, 'b31b37', '#B31B37'),
    (0x1c3ff41f, 0x7a17385f, 'ca3dcc', 'Atomic Pink · #CA3DCC'),
    (0xb8cd3002, 0xecb70e0f, 'a63283', 'Light Deep Pink · #A63283'),
    (0x290aa8c1, 0x25467ac7, 'b84f7b', 'Medium Pink · #B84F7B'),
    (0x1a420547, 0xe16fe168, '996767', 'Pale Grey Pink · #996767'),
    (0x5dbf16ff, 0x70e2e5bd, '801830', '#801830'),
    (0xa7b3ac0e, 0xf44337a3, 'b3364a', 'Paradise Pink · #B3364A'),
    (0xa4e5f701, 0x91464b2f, '99695a', '#99695A'),
    (0x9c808e26, 0xf720bf0e, '282828', 'Tanker Charcoal · #282828'),
    (0x8273a367, 0xabbeabb8, 'afafaf', 'Tanker Grey White · #AFAFAF'),
    (0xa769e604, 0xfb3408d2, '4f4f4f', 'Tanker Pewter · #4F4F4F'),
    (0x27bda188, 0x940b1ff7, '363029', 'Tanker Brown · #363029'),
    (0xd11b0e52, 0xd17ed88f, '55301f', '#55301F'),
    (0x11d0adbc, 0x4f3f6175, '294228', 'Tanker Green · #294228'),
    (0x472a9dd3, 0x8bbb0e41, '2c567a', 'Tanker Blue · #2C567A'),
    (0x00f29c66, 0x20d0e705, '8e9ba3', 'Tanker Sky Blue · #8E9BA3'),
)

_WEAR = {
    0x024cbd61: 'Gloss · Wear 2',
    0x0ea568a4: 'Gloss · Wear 3',
    0x133dd64b: 'Default · Wear 1',
    0x1934ebfc: 'Default · Wear 2',
    0x19c04ef8: 'Metallic · Wear 1',
    0x26736e43: 'Metallic · Wear 3',
    0x58c66bc7: 'Coated metal, satin, second pattern · Wear 1',
    0x5b569236: 'Default · Wear 2',
    0x633d7d12: 'Metallic · Wear 2',
    0x6933122a: 'Default · Wear 3',
    0x73603720: 'Gloss · Wear 2',
    0x7e46611f: 'Default · Wear 3',
    0x7f5777a6: 'Default · Wear 1',
    0xb5bf9bf2: 'Coated metal, satin · Wear 3',
    0xb6e8b794: 'Metallic · Wear 2',
    0xc3f86f2e: 'Gloss · Wear 1',
    0xca50a6d2: 'Metallic · Wear 1',
    0xd8a80991: 'Gloss · Wear 3',
    0xed23b57f: 'Metallic · Wear 3',
    0xf9cd880e: 'Gloss · Wear 1',
}

COMMON = {
    'd9e0e552': (0x133dd64b, 0xc3f86f2e, 0x5b569236, 0x73603720, 0x6933122a, 0x0ea568a4),
    '4240f27e': tuple(row[0] for row in _PALETTE if row[0] is not None),
    'a23f3b0d': (0x7f5777a6, 0xf9cd880e, 0x1934ebfc, 0x024cbd61, 0x7e46611f, 0xd8a80991),
    '6333473d': tuple(row[1] for row in _PALETTE if row[1] is not None),
}
_COLORS = {w: rgb for a, b, rgb, _ in _PALETTE for w in (a, b) if w is not None}
_NAMES = {w: label for a, b, _, label in _PALETTE for w in (a, b) if w is not None}
_NAMES.update(_WEAR)


def available(model, spec, words, children, slot_id):
    import garagefactory as gf
    entry = MODELS.get(model)
    if not entry or entry[0] != spec:
        return {}
    out = {}
    for slot, single in entry[1].items():
        group = gf.GROUPS[slot]
        sh = slot_id(SLOTS[slot][0])
        if any(c['slot'] == sh or c['item'] in gf.ITEMS[slot] or c['item'] in group for c in children):
            continue
        saved = [w for w in words if w in group]
        if len(saved) != 1:
            continue
        original = (single,) if single is not None else gf.OPTIONS[model][slot]
        if saved[0] in original or saved[0] in COMMON[slot]:
            out[slot] = tuple(original) + tuple(w for w in COMMON[slot] if w not in original)
    return out


def describe(groups, labels, names, colors):
    for slot, options in groups.items():
        labels[slot] = SLOTS[slot][1]
        for word in options:
            key = '%08x' % word
            names[key] = _NAMES[word]
            if word in _COLORS:
                colors[key] = _COLORS[word]


def affected(model, swap):
    if model not in MODELS:
        return ()
    import garagefactory as gf
    parts = set(swap['put']).union(swap['drop'])
    return tuple(slot for slot in MODELS[model][1] if not gf.GROUPS[slot].isdisjoint(parts))


def valid(slots, available_groups, swap, changed):
    import garagefactory as gf
    for slot in slots:
        group = gf.GROUPS[slot]
        selected = [w for w in swap['put'] if w in group]
        removed = [w for w in swap['drop'] if w in group]
        options = available_groups.get(slot, ())
        if len(selected) != 1 or len(removed) > 1 or any(w not in options for w in selected + removed):
            return False
        if [w for w in changed if w in group] != selected:
            return False
    return True
