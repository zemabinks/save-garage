"""Experimental interior stitching for parked base specifications with a shop slot.

IDs follow matching local lists and the existing item table. Only show a colour
when the reference values agree. Exclude parts assigned through a kit.
"""

SLOT = 'respray_int_stitching'

# Part word, display label and optional RGB.
CHOICES = {
    0x00cba985: ('Blue · Shade varies · 00cba985', ''),
    0x017876d7: ('Brown · #894B33 · 017876d7', '894b33'),
    0x046cb5ea: ('Pink · #733F49 · 046cb5ea', '733f49'),
    0x04ecc533: ('Pink · #B381A0 · 04ecc533', 'b381a0'),
    0x070e9fe2: ('Blue · Shade varies · 070e9fe2', ''),
    0x07974f4e: ('Silver · #777C87 · 07974f4e', '777c87'),
    0x08654ecd: ('Green · Shade varies · 08654ecd', ''),
    0x0a52ac5c: ('Beige · #8C785A · 0a52ac5c', '8c785a'),
    0x0ac31ced: ('Pink · #801830 · 0ac31ced', '801830'),
    0x0b17b1f8: ('Green · Shade varies · 0b17b1f8', ''),
    0x0cda5657: ('Bright Orange · #C5613C · 0cda5657', 'c5613c'),
    0x0e91c84f: ('Dark Grey · #4F4F4F · 0e91c84f', '4f4f4f'),
    0x0ed2ec6f: ('Brown · #5C4E42 · 0ed2ec6f', '5c4e42'),
    0x0f3536c1: ('Green · #475C47 · 0f3536c1', '475c47'),
    0x0fb6616f: ('Bright Yellow · Shade varies · 0fb6616f', ''),
    0x1167cc18: ('Bright Orange · Shade varies · 1167cc18', ''),
    0x11d7622a: ('Dark Silver · Shade varies · 11d7622a', ''),
    0x120eedde: ('Green · #466152 · 120eedde', '466152'),
    0x1260c429: ('Grey · #5F6E7C · 1260c429', '5f6e7c'),
    0x12e730f6: ('Bright Orange · Shade varies · 12e730f6', ''),
    0x147f75f2: ('Green · Shade varies · 147f75f2', ''),
    0x14a755c0: ('Light Grey · #BEBEBE · 14a755c0', 'bebebe'),
    0x1733b913: ('Beige · Shade varies · 1733b913', ''),
    0x19805c68: ('Red · #9C000E · 19805c68', '9c000e'),
    0x1b93c177: ('Blue · #107DF0 · 1b93c177', '107df0'),
    0x1ba8d599: ('Light Blue · #1F3E73 · 1ba8d599', '1f3e73'),
    0x1c6eec4a: ('Brown · Shade varies · 1c6eec4a', ''),
    0x1c7303b7: ('Dark Grey · #585654 · 1c7303b7', '585654'),
    0x1cf4aaec: ('Brown · #6B5651 · 1cf4aaec', '6b5651'),
    0x1e28a441: ('Dark Blue · Shade varies · 1e28a441', ''),
    0x1f01e434: ('Yellow · Shade varies · 1f01e434', ''),
    0x2043a8a2: ('Blue · #0055C4 · 2043a8a2', '0055c4'),
    0x2057409a: ('Gold · #8F481F · 2057409a', '8f481f'),
    0x22c4d00e: ('Dark Blue · Shade varies · 22c4d00e', ''),
    0x232af6c4: ('Dark Blue · Shade varies · 232af6c4', ''),
    0x24324b40: ('Tertiary paint link · 24324b40', ''),
    0x2447af7b: ('Dark Blue · Shade varies · 2447af7b', ''),
    0x256f696b: ('Dark Grey · Shade varies · 256f696b', ''),
    0x272895c8: ('Green · #459F25 · 272895c8', '459f25'),
    0x27aae761: ('Light Grey · Shade varies · 27aae761', ''),
    0x27ab2ed9: ('Brown · Shade varies · 27ab2ed9', ''),
    0x27bdf77d: ('Pink · #B3364A · 27bdf77d', 'b3364a'),
    0x2a6ec681: ('Orange · #943D03 · 2a6ec681', '943d03'),
    0x2bb5f277: ('Green · #40A756 · 2bb5f277', '40a756'),
    0x2bc14397: ('Blue · #8D9FB8 · 2bc14397', '8d9fb8'),
    0x2c4b7e0a: ('Beige · Shade varies · 2c4b7e0a', ''),
    0x2cbc99fe: ('Brown · Shade varies · 2cbc99fe', ''),
    0x2e8664b2: ('Beige · #A08874 · 2e8664b2', 'a08874'),
    0x3130d4e3: ('Dark Grey · Shade varies · 3130d4e3', ''),
    0x321f77dd: ('Beige · #B8A582 · 321f77dd', 'b8a582'),
    0x32e6978c: ('Blue · #006F9D · 32e6978c', '006f9d'),
    0x362bf68a: ('Light Blue · Shade varies · 362bf68a', ''),
    0x3641a803: ('Black · Shade varies · 3641a803', ''),
    0x381ea173: ('Green · Shade varies · 381ea173', ''),
    0x398d83d4: ('Red · #AA250E · 398d83d4', 'aa250e'),
    0x3b543a8b: ('Orange · #D6A97C · 3b543a8b', 'd6a97c'),
    0x3bd817d7: ('Brown · #82493E · 3bd817d7', '82493e'),
    0x3cc05ed8: ('Green · Shade varies · 3cc05ed8', ''),
    0x3d90a9b9: ('Dark Red · Shade varies · 3d90a9b9', ''),
    0x3e32530a: ('Green · #7D8B7E · 3e32530a', '7d8b7e'),
    0x423b5613: ('Blue · #1B6BC7 · 423b5613', '1b6bc7'),
    0x43736912: ('Gold · Shade varies · 43736912', ''),
    0x457da0ed: ('Grey · #526C8D · 457da0ed', '526c8d'),
    0x47549683: ('Bright Orange · #CC8B4E · 47549683', 'cc8b4e'),
    0x481d8534: ('Dark Blue · Shade varies · 481d8534', ''),
    0x48e08619: ('Purple · #50398B · 48e08619', '50398b'),
    0x4a97307d: ('Green · Shade varies · 4a97307d', ''),
    0x4b4db495: ('Black · Shade varies · 4b4db495', ''),
    0x4b6666c2: ('Green · #0E4B4F · 4b6666c2', '0e4b4f'),
    0x4c58c2a9: ('Dark Grey · #515459 · 4c58c2a9', '515459'),
    0x4cba3795: ('Dark Grey · #565758 · 4cba3795', '565758'),
    0x4cdbe467: ('Dark Blue · #2C567A · 4cdbe467', '2c567a'),
    0x4cfe5484: ('Dark Red · #9E0000 · 4cfe5484', '9e0000'),
    0x4d5177cb: ('Dark Blue · Shade varies · 4d5177cb', ''),
    0x4ddc4470: ('Beige · #BFB7A0 · 4ddc4470', 'bfb7a0'),
    0x4e3e7b32: ('Beige · #AD9277 · 4e3e7b32', 'ad9277'),
    0x50342b67: ('Green · #6B8F85 · 50342b67', '6b8f85'),
    0x51f5a6c6: ('Secondary paint link · 51f5a6c6', ''),
    0x5381c5d2: ('Brown · #9E8868 · 5381c5d2', '9e8868'),
    0x53c3cff1: ('Blue · Shade varies · 53c3cff1', ''),
    0x54b54adc: ('Green · #678900 · 54b54adc', '678900'),
    0x560154ed: ('Red · #8C3B3B · 560154ed', '8c3b3b'),
    0x5758cb0e: ('Bright Yellow · Shade varies · 5758cb0e', ''),
    0x5863462e: ('Blue · Shade varies · 5863462e', ''),
    0x5c45f24e: ('Bright Yellow · #E6A216 · 5c45f24e', 'e6a216'),
    0x5d23c04e: ('Black · Shade varies · 5d23c04e', ''),
    0x5d5c95b9: ('Blue · #497987 · 5d5c95b9', '497987'),
    0x5e26a8d9: ('Bright Green · Shade varies · 5e26a8d9', ''),
    0x5e3f0f8b: ('Dark Red · Shade varies · 5e3f0f8b', ''),
    0x603530d0: ('Bright Yellow · Shade varies · 603530d0', ''),
    0x61251445: ('White · Shade varies · 61251445', ''),
    0x6221b5fb: ('Pink · #BE8B8F · 6221b5fb', 'be8b8f'),
    0x627274d2: ('Purple · Shade varies · 627274d2', ''),
    0x63f35a9c: ('Dark Blue · Shade varies · 63f35a9c', ''),
    0x64b01e66: ('Dark Silver · Shade varies · 64b01e66', ''),
    0x65a9a8af: ('Dark Red · Shade varies · 65a9a8af', ''),
    0x6909a36f: ('Red · #7D0017 · 6909a36f', '7d0017'),
    0x6af4e86f: ('Beige · #736B5D · 6af4e86f', '736b5d'),
    0x6b677bce: ('Pink · #B84F7B · 6b677bce', 'b84f7b'),
    0x6d6b8198: ('Dark Blue · Shade varies · 6d6b8198', ''),
    0x6e9bbab9: ('Pink · #A65872 · 6e9bbab9', 'a65872'),
    0x6ebccc3f: ('Grey · #6D7B8F · 6ebccc3f', '6d7b8f'),
    0x6ec1fb3a: ('Dark Silver · #4A4C4E · 6ec1fb3a', '4a4c4e'),
    0x739deb74: ('Pink · #D68383 · 739deb74', 'd68383'),
    0x7503cb0e: ('Brown · #6F533E · 7503cb0e', '6f533e'),
    0x754313d0: ('Dark Blue · #3B4E78 · 754313d0', '3b4e78'),
    0x76463149: ('Red · Shade varies · 76463149', ''),
    0x7a40ad30: ('Brown · #694832 · 7a40ad30', '694832'),
    0x7aaeda18: ('Brown · #665B54 · 7aaeda18', '665b54'),
    0x7ab5559d: ('Dark Blue · Shade varies · 7ab5559d', ''),
    0x7d531eed: ('Brown · #7F766C · 7d531eed', '7f766c'),
    0x7dd8ae4d: ('Blue · #508DBF · 7dd8ae4d', '508dbf'),
    0x7e606738: ('Green · Shade varies · 7e606738', ''),
    0x7eefcfb1: ('Brown · Shade varies · 7eefcfb1', ''),
    0x7f5f3c83: ('Green · Shade varies · 7f5f3c83', ''),
    0x804c2687: ('Pink · #996767 · 804c2687', '996767'),
    0x83a3deb5: ('Dark Silver · Shade varies · 83a3deb5', ''),
    0x84c7cefb: ('Pink · #CA3DCC · 84c7cefb', 'ca3dcc'),
    0x84d556be: ('Grey · #AFAFAF · 84d556be', 'afafaf'),
    0x85a7f4e0: ('Green · #61815E · 85a7f4e0', '61815e'),
    0x86f41c71: ('Dark Grey · #646469 · 86f41c71', '646469'),
    0x87a55fe5: ('Orange · Shade varies · 87a55fe5', ''),
    0x87be13e6: ('Beige · #7D7670 · 87be13e6', '7d7670'),
    0x88177175: ('Grey · #808181 · 88177175', '808181'),
    0x881805f6: ('Dark Blue · Shade varies · 881805f6', ''),
    0x891a4de3: ('Black · Shade varies · 891a4de3', ''),
    0x894bcd4a: ('Beige · #706C66 · 894bcd4a', '706c66'),
    0x8aa69637: ('Green · Shade varies · 8aa69637', ''),
    0x8bac48c0: ('Pink · #A63283 · 8bac48c0', 'a63283'),
    0x8be3f056: ('Red · #7E3C4D · 8be3f056', '7e3c4d'),
    0x8cd271fd: ('Pink · #7D0046 · 8cd271fd', '7d0046'),
    0x8da79009: ('Blue · Shade varies · 8da79009', ''),
    0x8f2c8924: ('Red · #822300 · 8f2c8924', '822300'),
    0x8f9bf509: ('Green · #A7B580 · 8f9bf509', 'a7b580'),
    0x8faa9ffe: ('Green · Shade varies · 8faa9ffe', ''),
    0x9219c78f: ('Light Blue · Shade varies · 9219c78f', ''),
    0x92bf2b35: ('Dark Grey · #474747 · 92bf2b35', '474747'),
    0x9591c634: ('Blue · Shade varies · 9591c634', ''),
    0x962f5753: ('Pink · #99695A · 962f5753', '99695a'),
    0x96557fd6: ('Red · #800120 · 96557fd6', '800120'),
    0x978abefd: ('Purple · Shade varies · 978abefd', ''),
    0x97a0ea15: ('Brown · #524541 · 97a0ea15', '524541'),
    0x97e4e675: ('Pink · #8C627C · 97e4e675', '8c627c'),
    0x99e743c5: ('Brown · #7A6B58 · 99e743c5', '7a6b58'),
    0x9a86cedf: ('Blue · Shade varies · 9a86cedf', ''),
    0x9ae11450: ('Green · #585C39 · 9ae11450', '585c39'),
    0x9bbf6fba: ('Blue · Shade varies · 9bbf6fba', ''),
    0x9bdc4c33: ('Brown · #A1896C · 9bdc4c33', 'a1896c'),
    0x9cf9145b: ('Dark Grey · Shade varies · 9cf9145b', ''),
    0x9ee65372: ('Dark Red · #781616 · 9ee65372', '781616'),
    0x9fc659f0: ('Bright Green · #4BC415 · 9fc659f0', '4bc415'),
    0xa114e81d: ('Green · #4F5C3F · a114e81d', '4f5c3f'),
    0xa48f3f25: ('Gold · Shade varies · a48f3f25', ''),
    0xa5f3ab0e: ('Green · #418503 · a5f3ab0e', '418503'),
    0xa73a3ceb: ('Brown · #363029 · a73a3ceb', '363029'),
    0xa89164f7: ('Bright Yellow · Shade varies · a89164f7', ''),
    0xaa877ca7: ('Bright Orange · Shade varies · aa877ca7', ''),
    0xab3dde14: ('Light Blue · #A2CFED · ab3dde14', 'a2cfed'),
    0xabb0af1b: ('Bright Green · #4EC553 · abb0af1b', '4ec553'),
    0xabbd8fed: ('Brown · Shade varies · abbd8fed', ''),
    0xac07f380: ('Dark Blue · #000D14 · ac07f380', '000d14'),
    0xac3fc586: ('Dark Blue · Shade varies · ac3fc586', ''),
    0xb04e4a2c: ('Red · #AB2503 · b04e4a2c', 'ab2503'),
    0xb185d500: ('Dark Grey · #4F4B49 · b185d500', '4f4b49'),
    0xb26efb13: ('Dark Blue · Shade varies · b26efb13', ''),
    0xb27fc5be: ('Brown · #5F554B · b27fc5be', '5f554b'),
    0xb2ce9ac2: ('Beige · Shade varies · b2ce9ac2', ''),
    0xb363b412: ('Green · Shade varies · b363b412', ''),
    0xb3c82c10: ('White · #B3B9C9 · b3c82c10', 'b3b9c9'),
    0xb52f2206: ('Pink · #B31B37 · b52f2206', 'b31b37'),
    0xb635b0a1: ('Blue · Shade varies · b635b0a1', ''),
    0xb763a16e: ('Brown · #543713 · b763a16e', '543713'),
    0xb8151887: ('Purple · Shade varies · b8151887', ''),
    0xb8539b74: ('Beige · #DECFB8 · b8539b74', 'decfb8'),
    0xb9429bfe: ('Green · #294228 · b9429bfe', '294228'),
    0xb9b93ff4: ('Dark Blue · #10214A · b9b93ff4', '10214a'),
    0xb9d98bc1: ('Dark Silver · Shade varies · b9d98bc1', ''),
    0xbb53b3e4: ('Dark Grey · #282828 · bb53b3e4', '282828'),
    0xbd0597c8: ('Silver · #B4B4B4 · bd0597c8', 'b4b4b4'),
    0xbe6db418: ('Green · #3A4D39 · be6db418', '3a4d39'),
    0xc01dcea4: ('Dark Red · #730922 · c01dcea4', '730922'),
    0xc065587b: ('Red · #8A0B00 · c065587b', '8a0b00'),
    0xc1560af4: ('Pink · #BD5246 · c1560af4', 'bd5246'),
    0xc24a69f3: ('Yellow · #85612C · c24a69f3', '85612c'),
    0xc31f472a: ('Brown · #784D18 · c31f472a', '784d18'),
    0xc3b049e4: ('Blue · #8E9BA3 · c3b049e4', '8e9ba3'),
    0xc4820427: ('Grey · #82828A · c4820427', '82828a'),
    0xc4941daf: ('Black · Shade varies · c4941daf', ''),
    0xc4a006fc: ('Dark Blue · Shade varies · c4a006fc', ''),
    0xc73f0ca8: ('Red · Shade varies · c73f0ca8', ''),
    0xc74204be: ('Dark Blue · Shade varies · c74204be', ''),
    0xc866f049: ('Blue · Shade varies · c866f049', ''),
    0xc982b15c: ('Dark Blue · Shade varies · c982b15c', ''),
    0xca1b1673: ('Green · #95A86D · ca1b1673', '95a86d'),
    0xcb04f165: ('Beige · #BFAA7E · cb04f165', 'bfaa7e'),
    0xcbe5d60d: ('Green · Shade varies · cbe5d60d', ''),
    0xcca64167: ('Dark Blue · Shade varies · cca64167', ''),
    0xcf12e420: ('Purple · Shade varies · cf12e420', ''),
    0xcf4d5426: ('Dark Blue · #3A4F5E · cf4d5426', '3a4f5e'),
    0xd121d7d3: ('Grey · #B2B2B7 · d121d7d3', 'b2b2b7'),
    0xd285cfa6: ('Blue · #2058C5 · d285cfa6', '2058c5'),
    0xd48e78b0: ('Yellow · Shade varies · d48e78b0', ''),
    0xd535a38f: ('Pink · #AB505F · d535a38f', 'ab505f'),
    0xd5d3b291: ('Dark Blue · #3E627A · d5d3b291', '3e627a'),
    0xd9597359: ('Green · Shade varies · d9597359', ''),
    0xd987199f: ('Bright Orange · Shade varies · d987199f', ''),
    0xdaa14cdd: ('Purple · Shade varies · daa14cdd', ''),
    0xdd2bb845: ('Dark Blue · #004266 · dd2bb845', '004266'),
    0xdee058f9: ('Grey · Shade varies · dee058f9', ''),
    0xdf59d3fb: ('Dark Grey · #6A6A6A · df59d3fb', '6a6a6a'),
    0xe069449d: ('Gold · #8C601D · e069449d', '8c601d'),
    0xe112cfbd: ('Bright Green · #56963B · e112cfbd', '56963b'),
    0xe378a276: ('White · Shade varies · e378a276', ''),
    0xe3b88121: ('Pink · Shade varies · e3b88121', ''),
    0xe71a9011: ('Green · #47783C · e71a9011', '47783c'),
    0xea0c6683: ('Dark Blue · #2B537C · ea0c6683', '2b537c'),
    0xea34ad23: ('Dark Orange · #5C2504 · ea34ad23', '5c2504'),
    0xeaf0a2c7: ('Light Blue · #9ABAC5 · eaf0a2c7', '9abac5'),
    0xed0344ed: ('Brown · Shade varies · ed0344ed', ''),
    0xed4eeb8a: ('Beige · #7A7262 · ed4eeb8a', '7a7262'),
    0xedd7e510: ('Orange · #7F3715 · edd7e510', '7f3715'),
    0xedf059b9: ('Red · #923B41 · edf059b9', '923b41'),
    0xeeae7d1b: ('Grey · #858585 · eeae7d1b', '858585'),
    0xf04fd419: ('Dark Silver · Shade varies · f04fd419', ''),
    0xf3c47292: ('Beige · #85785F · f3c47292', '85785f'),
    0xf5457224: ('Beige · #877868 · f5457224', '877868'),
    0xf638e03f: ('White · #FFFFFF · f638e03f', 'ffffff'),
    0xf7e8c0fe: ('Dark Blue · Shade varies · f7e8c0fe', ''),
    0xf82dc890: ('Gold · #9E7242 · f82dc890', '9e7242'),
    0xf8328173: ('Beige · #918264 · f8328173', '918264'),
    0xfbb5ffcb: ('Green · Shade varies · fbb5ffcb', ''),
    0xfbce69c4: ('Dark Blue · Shade varies · fbce69c4', ''),
    0xfe4b3ebc: ('Pink · #802D45 · fe4b3ebc', '802d45'),
    0xfe56652b: ('Dark Red · #661313 · fe56652b', '661313'),
    0xfe814391: ('Red · Shade varies · fe814391', ''),
    0xff280c11: ('Dark Red · #55301F · ff280c11', '55301f'),
}

# Model, base specification and excluded kit words.
MODELS = {
    0x05071b2d: (0x945f421f, ()),  # duster2
    0x0535315e: (0xc37c2860, ()),  # pulsebike
    0x0a90ed5c: (0xac7440a2, ()),  # phantom3
    0x1517d4d9: (0x0f10e079, ()),  # polmav
    0x17df5ec2: (0xc60abead, ()),  # squalo
    0x2189d250: (0xcf29880c, ()),  # apc
    0x2954a08a: (0xb9befc06, ()),  # iota
    0x2a54c47d: (0x96dec03f, ()),  # supervolito
    0x2f03547b: (0x1e1731d8, ()),  # buzzard
    0x35ed670b: (0xead13a83, ()),  # mule
    0x39d6779e: (0xef8a85cf, ()),  # duster
    0x3c7261b2: (0xa7181c8f, ()),  # blade500
    0x45990315: (0xe1e5b6cf, ()),  # ridgway
    0x45d56ada: (0xdcf24943, ()),  # ambulance
    0x4c80eb0e: (0x5a9a0d44, ()),  # airbus
    0x50f2d941: (0xb3b0865a, ()),  # dibnah
    0x58e49664: (0x3478b0c8, ()),  # forklift
    0x59b35f0c: (0x3bc85b48, (0x232af6c4, 0x2cbc99fe, 0x321f77dd, 0x4cfe5484, 0x87a55fe5, 0xf82dc890,)),  # transgressor
    0x5a82f9ae: (0xd05ceb56, ()),  # hauler
    0x5a9ec131: (0x96948428, ()),  # brigade
    0x5d0aac8f: (0x1c765f87, ()),  # airtug
    0x5f677ec0: (0xc7373323, ()),  # shasa
    0x6827cf72: (0xde7b4163, ()),  # stockade
    0x69f61675: (0xb1b1f166, ()),  # clarion
    0x70cb15b3: (0x019b0403, ()),  # guardiantx2
    0x744ca80d: (0x9f7edb61, ()),  # taco
    0x77f52591: (0xcd08ccee, ()),  # golfcarthotrod
    0x7a61b330: (0x52bd63a8, ()),  # benson
    0x7c0d5fbd: (0x9a7bbcdf, ()),  # speeder700gt
    0x8316534f: (0x6aac2796, ()),  # 216cstreamer
    0x843b73de: (0x7a8d79eb, ()),  # tractor2
    0x84718d34: (0x7018b2c7, ()),  # coach
    0x8c0b8052: (0x1b9c3588, ()),  # mallard
    0x8c308d16: (0x3aa11345, ()),  # nepa
    0x920016f1: (0x016159c9, ()),  # volatus
    0x97e55d11: (0x9fbf7ba4, ()),  # mammatus
    0x9a5b1dcc: (0x2f0cab8f, ()),  # rubble
    0x9c46d824: (0xe63a8533, ()),  # mb210
    0x9d0450ca: (0xa02cf032, ()),  # maverick
    0xa09e15fd: (0x5d157ebd, ()),  # valkyrie
    0xa5be6c3c: (0xe8690b0a, ()),  # bison4
    0xaa8e730d: (0x52233aa7, ()),  # torlan
    0xaae49679: (0xaa075cf9, ()),  # crake
    0xb2cf7250: (0x3c78c80f, ()),  # nimbus
    0xb79c1bf5: (0x57c265a6, ()),  # shamal
    0xb822a1aa: (0xdf4cd0f8, ()),  # riot
    0xbe819c63: (0x7ad0649c, ()),  # rentalbus
    0xc2974024: (0xb80caac0, ()),  # seashark
    0xc50e1fdc: (0xc8bf48a5, ()),  # yakuruna
    0xca495705: (0x3e7a0633, ()),  # dodo
    0xd4ae63d9: (0xe40f7042, ()),  # seasparrow
    0xe36b87a2: (0xbca08d5a, ()),  # sedna
    0xe5ba6858: (0x03127ce8, (0x232af6c4, 0x2cbc99fe, 0x87a55fe5,)),  # blazer4
    0xebc24df2: (0xce9f7ac0, ()),  # swift
    0xf0e46aee: (0xbfddb0a5, ()),  # coastguard
    0xf57463bb: (0xa5f3f945, ()),  # bus2
}


# These seven base lists have no existing shop slot. The empty state
# has no part or inventory row. Keep this pool separate from extra().
BASE_SPECS = {
    0x44623884: 0x01e9ad4f,  # caddy
    0x65bca221: 0xe61037dc,  # firetruk2
    0x928c8bbc: 0x0a923438,  # skivvy
    0xac0ebe9c: 0x0515cd38,  # bus2_frag (no observed interior default)
    0xd09e6bcd: 0xb24c4aa7,  # ambulance2 (no observed interior default)
    0xd7855a4d: 0xbdee6695,  # bus2_dmg (no observed interior default)
    0xfcfcb68b: 0x183a6592,  # cargobob
}
BASE_OPTIONS = {
    **CHOICES,
    0x00a559fa: ('Yellow · #D9A600 · 00a559fa', 'd9a600'),
    0x04f91026: ('Beige · #BAB4A4 · 04f91026', 'bab4a4'),
    0x0c0f3762: ('Lime · #568F00 · 0c0f3762', '568f00'),
    0x1c31dec8: ('Taupe · #9E8C77 · 1c31dec8', '9e8c77'),
    0x2bf322f9: ('Brown · #826D58 · 2bf322f9', '826d58'),
    0x415e8319: ('Black · #464646 · 415e8319', '464646'),
    0x416805ab: ('Primary paint link · 416805ab', ''),
    0x5aa1257d: ('Red · #BF0606 · 5aa1257d', 'bf0606'),
    0x6cf662bd: ('Violet · #862ECC · 6cf662bd', '862ecc'),
    0x6e62bfcb: ('Pink · #DB2C7B · 6e62bfcb', 'db2c7b'),
    0x79af9353: ('White · Shade varies · 79af9353', ''),
    0x8350773d: ('Gray · #646464 · 8350773d', '646464'),
    0xc9e2003b: ('Orange · #B6561E · c9e2003b', 'b6561e'),
    0xe9187c1d: ('Blue · #006CAB · e9187c1d', '006cab'),
    0xf3630c04: ('Green · #0D5713 · f3630c04', '0d5713'),
}

# Related records outside the shop inventory. A match blocks edits.
OTHER_WORDS = frozenset((0x78240f42, 0x915e7c11, 0xfd852edb))
OTHER_ITEMS = frozenset((0x1d7773fe, 0x313088a4, 0xa4f2c8d6))


def extra(model, spec, original):
    entry = MODELS.get(model)
    if not entry or entry[0] != spec:
        return ()
    excluded = set(original).union(entry[1])
    return tuple(word for word in CHOICES if word not in excluded)
