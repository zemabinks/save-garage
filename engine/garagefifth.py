"""Standard Studio highlights for existing fifth paint layers.

Every observed fifth highlight belongs to a complete colour, highlight
and finish. Keep the matching base colour and its original recovery ID.
A parent colour item or kit can own the pair. Leave those records alone.
"""

SLOT = '69d2023b'
BASE = 'ca4430c4'
FINISH = 'fd5446d9'

# Model, exact specification, base colours with their matching
# highlights and compatible factory finish IDs.
MODELS = {
    0x02e19879: (0x1f1fc479, {  # tiptruck
        0x13c8760c: 0xb45adf91,
        0x3fcbcca7: 0xdcdfb838,
        0x883832a0: 0x017df1d2,
        0xcc2ea89b: 0x914665f9,
    }, (0x0428811b, 0x2fd9ca46,)),
    0x2ea68690: (0x44a336bf, {  # rhino
        0xdb966df9: 0xc1320e5e,
        0xf416f80c: 0x34b6726d,
    }, (0x239355e0, 0xd4dc001a,)),
    0x3c8e7b9d: (0x9c6d8c2d, {  # train
        0xc3d1c875: 0x5ee1737a,
    }, (0xf7f8672e,)),
    0x7a61b330: (0x52bd63a8, {  # benson
        0xcc2ea89b: 0x914665f9,
    }, (0x0428811b,)),
    0x9c46d824: (0xe63a8533, {  # mb210
        0xa642682c: 0x60904864,
        0xcc2ea89b: 0x914665f9,
    }, (0x0428811b, 0x2fd9ca46,)),
}

PARENTS = frozenset((
    0x010a605a, 0x01377e52, 0x01a8c8a8, 0x026996f1, 0x02df1b60, 0x041659b5, 0x04c6a6c9, 0x04ef0e47,
    0x04f21df6, 0x09600a16, 0x09d51f06, 0x0a1b44fe, 0x0b86b4c5, 0x0bdb6117, 0x0d420529, 0x0ee67e93,
    0x0f2be68b, 0x122060ee, 0x13173b43, 0x136ab744, 0x13e48317, 0x168f2b00, 0x16e22190, 0x17239a2a,
    0x18564908, 0x19d0ffbc, 0x1a8553c3, 0x1c51ac01, 0x1c6802f2, 0x1e550446, 0x20461585, 0x20546fa7,
    0x20c9fda9, 0x22331217, 0x22893a8b, 0x233b855e, 0x23e19406, 0x264042d8, 0x268feac4, 0x2975f09e,
    0x2b1a5023, 0x2c75488c, 0x2e44aab0, 0x31379053, 0x31e22e0e, 0x31f30127, 0x3316128e, 0x33fdcd7b,
    0x34810ecc, 0x3572f1c7, 0x359e4d06, 0x36ffc5a6, 0x37c951a4, 0x380ba7d3, 0x3878dc07, 0x39f7a44d,
    0x3a5bad87, 0x3badf512, 0x3baf12ee, 0x3c82ef4b, 0x3cc30473, 0x3d235af3, 0x3e7faee7, 0x3ee65f76,
    0x3fad4b53, 0x41983bb6, 0x43906eb8, 0x45ea88b9, 0x468aa931, 0x46e6cfcb, 0x4760fb64, 0x47eba610,
    0x4896b4c3, 0x4a39c9ab, 0x4a637d8b, 0x4bcd5f99, 0x4c11becb, 0x4cc1b8dc, 0x4d6b9ee9, 0x4e67e4cc,
    0x4e94dec2, 0x4f25d36a, 0x50b63586, 0x524bbd85, 0x53d177d8, 0x552b3234, 0x5754c32c, 0x57d7f9ea,
    0x581076e9, 0x5919ce0a, 0x59d6e173, 0x59ec79f0, 0x5a2452d8, 0x5a7cd9b8, 0x5a7d3ebe, 0x5ae118a8,
    0x5c703895, 0x5d1b529c, 0x5f163a3c, 0x608ec8ed, 0x63111a52, 0x6431a6a4, 0x659a7a22, 0x66ad092b,
    0x673be6af, 0x676518b4, 0x67aaec1a, 0x67d3ba6c, 0x69ce6634, 0x6abfb01a, 0x6b63a866, 0x6d284cd5,
    0x6e18cb31, 0x6ee8977c, 0x7041d2bb, 0x705072e4, 0x706af5b8, 0x736c19c9, 0x73f165d7, 0x73f3884f,
    0x753a689f, 0x756bb77e, 0x76150efc, 0x77224bda, 0x78736488, 0x7964c601, 0x7973ea77, 0x7a80f7ed,
    0x7be17d9e, 0x7d80a836, 0x7e972b00, 0x7f901d1c, 0x7fad818f, 0x827650c6, 0x858d54b9, 0x862c06e6,
    0x86cb2744, 0x88136d40, 0x88b60198, 0x8a1d6d76, 0x8b8cecaa, 0x8daf6364, 0x8ec424e1, 0x8efebeac,
    0x9127246a, 0x915fc075, 0x921fa3ee, 0x93c737ce, 0x93ebad1d, 0x94388dad, 0x9675e34e, 0x98b63921,
    0x99d12c68, 0x9b40358b, 0x9b6b3e83, 0x9b9039d8, 0x9c64c06e, 0x9c7d8e75, 0x9d422f90, 0x9d4df8d7,
    0x9e175b22, 0x9f5c340c, 0xa0d0761f, 0xa183f2d4, 0xa1d84bc7, 0xa1e9b502, 0xa2a1f28f, 0xa38dc9bf,
    0xa3e07639, 0xa401ec54, 0xa42350e0, 0xa57feca0, 0xa5d12e75, 0xa6cd8117, 0xa8f28e01, 0xac919247,
    0xae1568c2, 0xaee54406, 0xafd494e4, 0xb1f2511d, 0xb2805faa, 0xb300c6c4, 0xb4580cb4, 0xb5e2b192,
    0xb63a3015, 0xb6d369d0, 0xb7a7813e, 0xb8977e8e, 0xb94b0309, 0xba153613, 0xbae1c853, 0xbae80eeb,
    0xbbae5b21, 0xbbae9bf5, 0xbc25876a, 0xbc87992d, 0xbc8eba83, 0xbe1c2150, 0xbf15f016, 0xc21e9cd8,
    0xc3b67501, 0xc5f0a01b, 0xc6c1db1c, 0xc769a3f3, 0xccb0016d, 0xccf5c755, 0xcfb23285, 0xd2fde609,
    0xd3058dc4, 0xd5201242, 0xd56ca7f3, 0xd7392100, 0xd7918264, 0xd8e938a4, 0xd94595db, 0xda0ea9e5,
    0xdacef081, 0xdb61dcc7, 0xdcb4f592, 0xdd77b8ee, 0xddb0d84a, 0xe066e495, 0xe1face3e, 0xe27a2938,
    0xe5516697, 0xe5f221ef, 0xe5f560bb, 0xe6cf6761, 0xe793b21d, 0xe8392236, 0xe918f511, 0xe9deb87e,
    0xeb40b225, 0xeb66eb7b, 0xeb946a94, 0xecc3c597, 0xed9a1cc4, 0xee7488b2, 0xf04e0942, 0xf44c071f,
    0xf584a0c4, 0xf613d7c1, 0xf843b2e3, 0xf8c2b425, 0xf8d1135a, 0xfb8b22cd, 0xfc72909e, 0xfcb912d5,
    0xfea14886, 0xffe9576f,
))

PAIR_ITEMS = frozenset((
    0x0024bc1e, 0x020f01c0, 0x02ef7166, 0x03645b28, 0x04728b75, 0x072d3206, 0x0757c26d, 0x07775b14,
    0x08120f61, 0x08a2e106, 0x0a3dcf47, 0x0c384fd4, 0x0c8ac35e, 0x0d3d611c, 0x0e0b9958, 0x0e24aa9d,
    0x0e9d1876, 0x0f7baaaf, 0x1143aff1, 0x12015396, 0x13117cbe, 0x13a4cd95, 0x14776fda, 0x14cf9874,
    0x16b151e0, 0x16b279c8, 0x170708f4, 0x181d49c7, 0x1862a133, 0x1b48ee64, 0x1ce4c3b1, 0x1f46abbb,
    0x1f6c44f7, 0x1ff1d4b1, 0x20628afe, 0x21019951, 0x2145dce4, 0x21576efc, 0x21b93642, 0x25b1197f,
    0x25b4ac86, 0x262ba7a6, 0x28b6ec0f, 0x299e8950, 0x2b41add3, 0x2bcc96b1, 0x2c360413, 0x2d740883,
    0x2dd3d473, 0x303b448b, 0x31e3aaec, 0x3278a0a0, 0x35451db8, 0x35520dbd, 0x3721b5b0, 0x37e65955,
    0x37ee8171, 0x3a5393f7, 0x3bcb0086, 0x3c55687b, 0x3e5f3308, 0x3e61a40d, 0x3f533767, 0x40d4d401,
    0x416c1776, 0x44d151f5, 0x4531f9ff, 0x4695d23d, 0x49b69b2f, 0x4a99f1a1, 0x4abe6180, 0x4b3ad030,
    0x4baf90af, 0x4c87bcd6, 0x4df299e2, 0x4e54cb41, 0x50b79d99, 0x55743d36, 0x58a57e5e, 0x58e309fc,
    0x5a9009c3, 0x5b189beb, 0x5b5d469f, 0x5cebdc8e, 0x5cf81df9, 0x5d349670, 0x5e1f5516, 0x5f2364a4,
    0x5fa99cbc, 0x606c40e7, 0x60cefbb6, 0x61a0eb26, 0x61c7ef82, 0x620e942c, 0x63e0deb0, 0x6414dc08,
    0x65d99080, 0x67b64bee, 0x68b4e1f5, 0x68bcb9ef, 0x696f2550, 0x6a25ca4f, 0x6a48d2b5, 0x6ab27669,
    0x6bc1c7a7, 0x6cc1fdd3, 0x6d5c0c1b, 0x6e806ab0, 0x6e94c70f, 0x6ec7cd0f, 0x6fb8e9c4, 0x70401157,
    0x71fac057, 0x7369446f, 0x73cfc05c, 0x7665aed2, 0x7716dbea, 0x7727fbc7, 0x77884979, 0x77f1e1c4,
    0x783b1674, 0x79702559, 0x799a927b, 0x79b4aff1, 0x7a60b7e6, 0x7b2474db, 0x7d724b32, 0x7e836709,
    0x7ec7e1cf, 0x7ee40cc4, 0x7f1d0c02, 0x80918588, 0x8109cd8c, 0x823efed3, 0x8256147e, 0x845ed0ae,
    0x8469b4a5, 0x867b50de, 0x87d1c7c0, 0x89f67274, 0x8a16f1da, 0x8aa747fc, 0x8ab82a21, 0x8c07335b,
    0x8ca2af48, 0x8d4b3589, 0x8de9332a, 0x8e63f223, 0x8e657530, 0x8f04fdbd, 0x9295b184, 0x931e2ecb,
    0x933efb3a, 0x93fe1c13, 0x96127d71, 0x96bd56e7, 0x97cbadbb, 0x9985a40f, 0x9ac1b138, 0x9ad20707,
    0x9bf0f728, 0x9c330ab9, 0x9c437ba8, 0x9d5dcec7, 0x9dd22b2e, 0x9de4899b, 0x9dfab6e4, 0x9f37a745,
    0x9ff503c3, 0xa187ef09, 0xa42b6bca, 0xa5306c98, 0xa53cbd3d, 0xa72064ac, 0xa7bb0fcb, 0xa7fc1948,
    0xa84ee83d, 0xa943c447, 0xa97d356a, 0xac43a3f8, 0xad19b747, 0xaf53d5ad, 0xaf73cd44, 0xafcb42d1,
    0xb198f907, 0xb574e153, 0xb6d4eb3e, 0xb84b086c, 0xb939e83f, 0xb9c7a20c, 0xba64e0ef, 0xbd267d4f,
    0xbd80b677, 0xbfe9ae22, 0xc05debef, 0xc0f172e7, 0xc216c7ee, 0xc32b4e51, 0xc3ae0b83, 0xc571ed05,
    0xc72a541c, 0xc84aa2b1, 0xc8fbff6b, 0xc9969a50, 0xcb6b0a8b, 0xce51755c, 0xcf0d006e, 0xcffde889,
    0xd334ad6b, 0xd489c652, 0xd7dc388e, 0xd8b9881a, 0xda5d649c, 0xdcd6a353, 0xdd948b83, 0xde92d32f,
    0xdfcc671a, 0xdfeeb9a2, 0xe08634f1, 0xe0dd363a, 0xe18f3b99, 0xe2523d3f, 0xe285d660, 0xe4485a30,
    0xe5862a8e, 0xe5ef61b7, 0xe739be44, 0xe77c519c, 0xe77f70d6, 0xe9823d48, 0xeb2ec87e, 0xec983a6a,
    0xece5a3af, 0xed5e0752, 0xef8ead17, 0xf0a5ae48, 0xf1b40b23, 0xf1c8dfc6, 0xf222f0b0, 0xf270e9be,
    0xf77b32ae, 0xf7f115fc, 0xf90d6ed9, 0xfb76b972, 0xfc250d3a, 0xfc86d4c0, 0xfc938bce, 0xfd0a5136,
    0xfdb3af55, 0xffdee0d9,
))

# The common references for each of the four highlight fields agree.
# RGB values are menu chips. They cannot establish the in-game colour.
CHOICES = {
    0x02fc157b: ('#7F00AA', '7f00aa'),
    0x041fe3ed: ('#005A00', '005a00'),
    0x04f78deb: ('#3F0050', '3f0050'),
    0x08ffad22: ('#8C69B4', '8c69b4'),
    0x09350748: ('#9B8750', '9b8750'),
    0x093f0452: ('#785400', '785400'),
    0x0a71146a: ('#644A4A', '644a4a'),
    0x0aa4ed35: ('#555555', '555555'),
    0x0c7b8e19: ('#69551E', '69551e'),
    0x0cbfbcb0: ('#8C8C8C', '8c8c8c'),
    0x0dd5005f: ('#9C277E', '9c277e'),
    0x0e6fbfc3: ('#80A080', '80a080'),
    0x0e927570: ('#969100', '969100'),
    0x10134ee4: ('#546578', '546578'),
    0x136d4a0b: ('#AAAAAA', 'aaaaaa'),
    0x13c93103: ('#0057AA', '0057aa'),
    0x17a3a425: ('#A5915A', 'a5915a'),
    0x17ca52d1: ('#B4B4B4', 'b4b4b4'),
    0x17f9b3ef: ('#690082', '690082'),
    0x18f71d3d: ('Default Black', '000000'),
    0x1a23b3cf: ('#AA6767', 'aa6767'),
    0x1ab80c5b: ('#006C6E', '006c6e'),
    0x1eb020e1: ('#CC5CA3', 'cc5ca3'),
    0x1ee0996e: ('#007800', '007800'),
    0x1fdc5bd3: ('#564A64', '564a64'),
    0x201c4434: ('#540064', '540064'),
    0x218c6649: ('#A0A0A0', 'a0a0a0'),
    0x219da7f0: ('#A63289', 'a63289'),
    0x27f24506: ('#7D6932', '7d6932'),
    0x29d0f68d: ('#586E58', '586e58'),
    0x2a0a76f8: ('#708C70', '708c70'),
    0x2c1598b3: ('#6E0000', '6e0000'),
    0x2e6dcd8f: ('#C85E00', 'c85e00'),
    0x2f4afab0: ('#4E445A', '4e445a'),
    0x2f543a55: ('#009600', '009600'),
    0x2ff0df69: ('#A06464', 'a06464'),
    0x3337952c: ('#6686AA', '6686aa'),
    0x333c8964: ('#455A45', '455a45'),
    0x334b0979: ('#607860', '607860'),
    0x38708cfb: ('#655478', '655478'),
    0x38f5cb7e: ('#A5A000', 'a5a000'),
    0x3a645075: ('#006400', '006400'),
    0x3db67af4: ('#966161', '966161'),
    0x3e5b3d3e: ('#780000', '780000'),
    0x3e7753d9: ('#007678', '007678'),
    0x42920e98: ('#004F82', '004f82'),
    0x42fe973a: ('#5A4C44', '5a4c44'),
    0x43ae5f27: ('#00A7AA', '00a7aa'),
    0x440b6ccb: ('#911D74', '911d74'),
    0x45122d0f: ('#506450', '506450'),
    0x4570adc4: ('#688268', '688268'),
    0x45ebfdab: ('#645000', '645000'),
    0x47a9e79e: ('#6E6900', '6e6900'),
    0x4a1c2e35: ('#698CB4', '698cb4'),
    0x4b58bb33: ('#B48769', 'b48769'),
    0x4c4d5916: ('#960000', '960000'),
    0x4cfeb617: ('#5D4E6E', '5d4e6e'),
    0x4f4df586: ('#00585A', '00585a'),
    0x4f90dfa9: ('#5A0000', '5a0000'),
    0x5048aa05: ('#00558C', '00558c'),
    0x50f30947: ('#4D6962', '4d6962'),
    0x511f7deb: ('#008200', '008200'),
    0x51db27b1: ('#46005A', '46005a'),
    0x52fca580: ('#8C5D5D', '8c5d5d'),
    0x54bcbab6: ('#64544A', '64544a'),
    0x55580186: ('#009496', '009496'),
    0x5615c845: ('#725C8C', '725c8c'),
    0x565a9171: ('#730657', '730657'),
    0x56939efa: ('#965A00', '965a00'),
    0x57575d6b: ('#617996', '617996'),
    0x59cef425: ('#640000', '640000'),
    0x6092e410: ('#405040', '405040'),
    0x621c84b4: ('#A00000', 'a00000'),
    0x62b4acca: ('#52736D', '52736d'),
    0x646b3aa9: ('#A05C00', 'a05c00'),
    0x64acf816: ('#637FA0', '637fa0'),
    0x65725c21: ('#6E5A4E', '6e5a4e'),
    0x65a2a21b: ('#009EA0', '009ea0'),
    0x689935ee: ('#7D0C61', '7d0c61'),
    0x693963af: ('#786254', '786254'),
    0x69aa6f6e: ('#6C5982', '6c5982'),
    0x6c87c070: ('#5B7D74', '5b7d74'),
    0x70d0221b: ('#820000', '820000'),
    0x729a814e: ('#7F63A0', '7f63a0'),
    0x72e757a1: ('#825600', '825600'),
    0x75705fbd: ('#87733C', '87733c'),
    0x75bdd2e0: ('#6A9187', '6a9187'),
    0x78c3c85d: ('#008082', '008082'),
    0x7a3605ac: ('#826959', '826959'),
    0x7add5a76: ('#B03E93', 'b03e93'),
    0x7e2a05e3: ('#004F78', '004f78'),
    0x7ec664ed: ('#63877E', '63877e'),
    0x80a5f31e: ('#8C5800', '8c5800'),
    0x8321fb20: ('#917D46', '917d46'),
    0x846424e1: ('#796196', '796196'),
    0x84c1e527: ('#008C00', '008c00'),
    0x868a4d8f: ('#8C0000', '8c0000'),
    0x86ac7214: ('#69004E', '69004e'),
    0x87fc775d: ('#719B90', '719b90'),
    0x8b056ce0: ('#008A8C', '008a8c'),
    0x8bf02920: ('#8C6F5C', '8c6f5c'),
    0x8d490f72: ('#B9A56E', 'b9a56e'),
    0x8f9c1ec2: ('#5A4444', '5a4444'),
    0x8fadce0f: ('#444E5A', '444e5a'),
    0x95989299: ('#394B48', '394b48'),
    0x9623cf7a: ('#646464', '646464'),
    0x9d341251: ('#5A5A5A', '5a5a5a'),
    0x9def6a92: ('#4A5664', '4a5664'),
    0xa0e1dddc: ('#8666AA', '8666aa'),
    0xa2b31e1b: ('#8C8700', '8c8700'),
    0xa49c24e7: ('#004600', '004600'),
    0xa5773cc0: ('#AA5E00', 'aa5e00'),
    0xa764d83c: ('#005496', '005496'),
    0xa77d3662: ('#405551', '405551'),
    0xa7ebd3d1: ('#700096', '700096'),
    0xa88c5aa7: ('#003F5A', '003f5a'),
    0xad09b1fc: ('#5F5F5F', '5f5f5f'),
    0xad1fe3b2: ('#005AA0', '005aa0'),
    0xaef852d0: ('#AF9B64', 'af9b64'),
    0xb0b872b0: ('#967661', '967661'),
    0xb0de3a69: ('#555000', '555000'),
    0xb33ad847: ('#B46000', 'b46000'),
    0xb86413fa: ('#6E6E6E', '6e6e6e'),
    0xb9b1775c: ('#7700A0', '7700a0'),
    0xbad5ff3a: ('#004664', '004664'),
    0xbca151ef: ('#5A5500', '5a5500'),
    0xbf3bd72c: ('#A09600', 'a09600'),
    0xc13c69e0: ('#485F5A', '485f5a'),
    0xc1c6db76: ('#646464', '646464'),
    0xc1d0e85c: ('#87146A', '87146a'),
    0xc2731625: ('#A07B63', 'a07b63'),
    0xc92163c1: ('#00A000', '00a000'),
    0xce001ffd: ('#620078', '620078'),
    0xd0c3b2c6: ('#AA8166', 'aa8166'),
    0xd12821d9: ('#825959', '825959'),
    0xd3817eeb: ('#696969', '696969'),
    0xd5e0840d: ('#645F00', '645f00'),
    0xd6658879: ('#005000', '005000'),
    0xd8b954a4: ('#828282', '828282'),
    0xd9470966: ('#004550', '004550'),
    0xe1131912: ('#006264', '006264'),
    0xe22adf2a: ('#88AA88', '88aa88'),
    0xe52578fd: ('#596C82', '596c82'),
    0xe5523f83: ('#735F28', '735f28'),
    0xe65b4c3f: ('#785454', '785454'),
    0xe6a6f07f: ('#787878', '787878'),
    0xe82b4d9c: ('#005DB4', '005db4'),
    0xe97746ed: ('#C3AF78', 'c3af78'),
    0xe98ed71a: ('#70008C', '70008c'),
    0xeb14ae75: ('#827D00', '827d00'),
    0xec6e879b: ('#5C728C', '5c728c'),
    0xec9934e0: ('#006E00', '006e00'),
    0xedd73b25: ('#79A59A', '79a59a'),
    0xef4d81cc: ('#969696', '969696'),
    0xeff7a068: ('#500000', '500000'),
    0xf0b7e218: ('#B46969', 'b46969'),
    0xf29a6ea6: ('#00486E', '00486e'),
    0xf2a324af: ('#AA0000', 'aa0000'),
    0xf48ce8a2: ('#6E4F4F', '6e4f4f'),
    0xf8f649d8: ('#505050', '505050'),
    0xf9534af2: ('#787300', '787300'),
    0xfa492350: ('#4E5D6E', '4e5d6e'),
    0xfb85fb08: ('#5B006E', '5b006e'),
    0xfc3c1b5c: ('#789678', '789678'),
    0xfcafeb30: ('#6E5200', '6e5200'),
    0xfcc1de39: ('#B5489A', 'b5489a'),
}


# The short and extended finish lists both use companion flag 3.
# Each model keeps its original factory finishes as recovery choices.
STANDARD = (
    0x0aac493c, 0x15515e96, 0x1cdeeda1, 0x3e5931ed, 0x7dc6b333, 0x8814440a,
    0xb6cf217f, 0xd3d0db82, 0xe5a77f2f, 0xe6890106, 0xf8dba5ab,
)

EXTENDED = (
    0x0428811b, 0x0aac493c, 0x15515e96, 0x1cdeeda1, 0x3e5931ed, 0x4bff5a5c,
    0x774bbd5c, 0x7dc6b333, 0x8814440a, 0x9d82bbf2, 0xb6cf217f, 0xd3d0db82,
    0xe5a77f2f, 0xe6890106, 0xecf61d66, 0xf8dba5ab,
)

FINISH_EXTRAS = {
    0x02e19879: STANDARD,  # tiptruck
    0x2ea68690: EXTENDED,  # rhino
    0x3c8e7b9d: EXTENDED,  # train
    0x7a61b330: STANDARD,  # benson
    0x9c46d824: STANDARD,  # mb210
}

FINISH_NAMES = {
    0x0428811b: 'Gloss',
    0x0aac493c: 'Pearl shift 2.5',
    0x15515e96: 'Pearl shift 0.5',
    0x1cdeeda1: 'Pearl shift 2.25',
    0x239355e0: 'Coated metal, rough 2 · Factory finish · Source values differ',
    0x2fd9ca46: 'Metallic · Factory finish · Source values differ',
    0x3e5931ed: 'Default',
    0x4bff5a5c: 'Stainless Steel',
    0x774bbd5c: 'Steel',
    0x7dc6b333: 'Pearl shift 2.75',
    0x8814440a: 'Pearl shift 1.75',
    0x9d82bbf2: 'Chrome',
    0xb6cf217f: 'Pearl shift 2',
    0xd3d0db82: 'Pearl shift 1.5',
    0xd4dc001a: 'Coated metal, rough 3 · Factory finish · Source values differ',
    0xe5a77f2f: 'Pearl shift 1.25',
    0xe6890106: 'Pearl shift 0.75',
    0xecf61d66: 'Gloss 2',
    0xf7f8672e: 'Satin Solid · Factory finish · Source values differ',
    0xf8dba5ab: 'Pearl shift 1',
}


# Base to reflected highlight, approximate HQ swatch and source label.
# The two children are direct list members with identical ordered sets
# in both sources. These IDs never add the parent or an inventory item.
PAIRS = {
    0x003fd84a: (0xe7984382, '877868', 'Champagne · HQ #877868'),
    0x005578be: (0x19ce7936, 'f27e11', 'Taxi Yellow · HQ #F27E11 · Palette #C47E13'),
    0x01db8186: (0x8be04202, '99695a', 'HQ #99695A'),
    0x01e838a4: (0xafba7416, 'a08874', 'Dark Beige · HQ #A08874'),
    0x03dc3d6b: (0x7478e3ac, '6d6d6d', 'HQ #6D6D6D · Palette #838282'),
    0x06602fbf: (0xca98f664, '2058c5', 'Bold Blue · HQ #2058C5'),
    0x081b424b: (0xdb080099, '3e627a', 'Surf Blue · HQ #3E627A'),
    0x094fbfb1: (0xe1e97294, '85612c', 'Yellow Bronze · HQ #85612C'),
    0x09d09428: (0x5a75e1f7, '3dccc7', 'Light Turquoise · HQ #3DCCC7 · Palette #80B8CE'),
    0x0a3bf216: (0x48568c0f, '423825', 'Umber Brown · HQ #423825 · Palette #524630'),
    0x0b965392: (0xec5e162a, '001c32', 'Nightshade Blue · HQ #001C32 · Palette #525166'),
    0x0c7ca863: (0x3e7faa7f, '004266', 'HQ #004266'),
    0x0cb8c950: (0xba0d1f91, '37393a', 'Diamond Silver · HQ #37393A · Palette #505050'),
    0x0d475584: (0xf9247cbf, '320b38', 'Eggplant Purple · HQ #320B38 · Palette #561260'),
    0x0d4a2a86: (0xd373d85e, '923b41', 'Light Garnet Red · HQ #923B41'),
    0x0e2d0750: (0xd4e9f60f, '858585', 'Quartz Grey · HQ #858585'),
    0x121571e2: (0xc5f13a5e, '706c66', 'Oyster Beige · HQ #706C66'),
    0x1276c46f: (0x35ae28da, '6eb800', 'Lime · HQ #6EB800 · Palette #568F00'),
    0x12b511a3: (0x630f505f, 'd7d7d7', 'White · HQ #D7D7D7 · Palette #D8D8D8/#D9D9D9'),
    0x12cc1fdf: (0x5eafbfad, '3c4152', 'Worn Blue · HQ #3C4152 · Palette #4D5262'),
    0x13c8760c: (0xb45adf91, '7f3715', 'Rust Orange · HQ #7F3715'),
    0x14a5dbab: (0x516c904c, '82493e', 'Biston Brown · HQ #82493E'),
    0x1601f53d: (0xc10b811f, '9c000e', 'Torero Red · HQ #9C000E'),
    0x191ac52e: (0xcb44bbd8, '8c3b3b', 'Worn Red · HQ #8C3B3B'),
    0x1951de9c: (0x747c09ff, '7d7670', 'Pastel Beige · HQ #7D7670'),
    0x19b43708: (0x05fab5a0, 'aa250e', 'Blaze Red · HQ #AA250E'),
    0x19be9603: (0x0d5b8851, '57171e', 'Maroon · HQ #57171E · Palette #693037'),
    0x1cfa1558: (0x45f35e68, 'a65872', 'Charm Pink · HQ #A65872'),
    0x1dbac72b: (0x7f676e42, '828a5a', 'Pistachio Green · HQ #828A5A · Palette #848774'),
    0x21adf18d: (0xc3d7da38, 'b381a0', 'Baby Pink · HQ #B381A0'),
    0x245a2190: (0x7315700d, '50398b', 'Indigo · HQ #50398B'),
    0x24cd33e8: (0x60a92fd7, 'd9a600', 'Race Yellow · HQ #D9A600'),
    0x25ac90d1: (0xc243a805, '7a6b58', 'Faded Brown · HQ #7A6B58'),
    0x28540dbf: (0x7d92c9cf, '6b8f85', 'Sea Wash · HQ #6B8F85'),
    0x2948504c: (0x236f4c02, '0e316d', 'Ultra Blue · HQ #0E316D · Palette #28529B'),
    0x29f7a4de: (0x33ec4438, 'b31b37', 'HQ #B31B37'),
    0x2c3c5020: (0x8a2c3000, '4bc415', 'Parakeet Green · HQ #4BC415'),
    0x2c4ce954: (0xde920a71, '107df0', 'French Blue · HQ #107DF0'),
    0x2ce98446: (0x0494faf7, '1f1f1f', 'Pure Black · HQ #1F1F1F · Palette #464646'),
    0x2dcb0d28: (0xac4a27ce, '8c601d', 'Golden Brown · HQ #8C601D'),
    0x2e17e976: (0xef42349c, '822300', 'Desert Red · HQ #822300'),
    0x2e3d11ce: (0x32d55c81, '6f7278', 'Silver · HQ #6F7278 · Palette #999BA0'),
    0x2e8a7bb7: (0x56215841, '214537', 'Dark Sea Green · HQ #214537 · Palette #274D3E'),
    0x2fcc837d: (0x6a996ec4, 'f2df90', 'Ivory Beige · HQ #F2DF90 · Palette #C8B772'),
    0x30e21ed7: (0x49d1e7bc, '0e4b4f', 'Gasoline Blue Green · HQ #0E4B4F'),
    0x31b1644a: (0x6d321ae1, '4f4b49', 'Ash Grey · HQ #4F4B49'),
    0x331f467b: (0xaedddbe5, '8a0b00', 'Torino Red · HQ #8A0B00'),
    0x346b8e35: (0xa77c83a2, '23292e', 'Gunmetal · HQ #23292E · Palette #494C4E'),
    0x346d7e2a: (0xf1167258, '0f357d', 'HQ #0F357D · Palette #445893'),
    0x349bd42f: (0xdceda866, 'a63283', 'Light Deep Pink · HQ #A63283'),
    0x34c8663f: (0x7d9e34d3, '19b3b0', 'Bright Breakfast Blue · HQ #19B3B0 · Palette #4DC8C6'),
    0x356e33c5: (0xa10b7235, '074eb8', 'Admiral Blue · HQ #074EB8 · Palette #036FC5'),
    0x37f57c4c: (0x39198077, 'afafaf', 'Tanker Grey White · HQ #AFAFAF'),
    0x3964da56: (0x0ce874ed, '7da674', 'HQ #7DA674 · Palette #94C589'),
    0x39f355e0: (0xed81c3da, '359ba1', 'Turquoise · HQ #359BA1 · Palette #388A8E'),
    0x3b1632e6: (0x37db3b94, 'de6910', 'Bright Orange · HQ #DE6910 · Palette #BF5A0E'),
    0x3d5e4527: (0x25b2ebfa, '524541', 'Worn Dark Brown · HQ #524541'),
    0x3db4a934: (0x3a917f17, 'dbd172', 'Cream Gold · HQ #DBD172 · Palette #FFF382'),
    0x3e13dcd1: (0x6ee221f1, '5c2504', 'Choco Orange · HQ #5C2504'),
    0x3e8fe30a: (0x96379095, '093b1e', 'Racing Green · HQ #093B1E · Palette #0D532A'),
    0x3f77856e: (0xe1bcddee, '6a6a6a', 'Iron Grey · HQ #6A6A6A'),
    0x3fcbcca7: (0xdcdfb838, 'cdcdcd', 'Harbor Grey · HQ #CDCDCD · Palette #D8D6D0/#E6E5E2'),
    0x3fe440c7: (0x5da5c097, '6b5651', 'Beechwood Brown · HQ #6B5651'),
    0x40111be0: (0xe20bd076, 'bab4a4', 'HQ #BAB4A4'),
    0x4052443e: (0x34f2b4cd, '4a4d2e', 'Moss Brown · HQ #4A4D2E · Palette #515435'),
    0x41b725cc: (0xed5307ae, '54285e', 'HQ #54285E · Palette #63306E'),
    0x43727724: (0x55581b17, '4f5c3f', 'Olive Green · HQ #4F5C3F'),
    0x4430ff5c: (0x1222fc15, '10214a', 'Dark Blue · HQ #10214A'),
    0x443fe1b9: (0x35d5c235, '8f481f', 'Golden Red · HQ #8F481F'),
    0x44c902a0: (0x58d50550, '646469', 'Fossil Grey · HQ #646469'),
    0x45f461a9: (0xf52a0904, '7a7262', 'Worn Straw Beige · HQ #7A7262'),
    0x4657f902: (0xb1620e22, 'a7b580', 'Light Olive Green · HQ #A7B580'),
    0x48f94a63: (0x9d9976ea, '153951', 'Space Blue · HQ #153951 · Palette #225475'),
    0x498df5ff: (0xefddf9a8, '826d58', 'Light Brown · HQ #826D58'),
    0x4cd8cd05: (0x5727278e, '5ba3f0', 'Baby Blue · HQ #5BA3F0 · Palette #94ABC3'),
    0x4e584ecc: (0x1ed8329a, '98cc50', 'Chartreuse Green · HQ #98CC50 · Palette #A9E458'),
    0x4ebef1e1: (0x71ac9257, '918264', 'Dark Champagne · HQ #918264'),
    0x5164d6e4: (0x7a12c646, '293851', 'Prussian Blue · HQ #293851 · Palette #344561'),
    0x51ebce82: (0x43b091a8, '2e5444', 'HQ #2E5444 · Palette #048180'),
    0x526d6eef: (0xab263e7e, '0637c2', 'Brilliant Blue · HQ #0637C2 · Palette #5473C8'),
    0x52abfd9d: (0x45c74013, '3b4e78', 'Mariner Blue · HQ #3B4E78'),
    0x547d13f1: (0xc73b10a3, 'fdcb18', 'HQ #FDCB18 · Palette #C9A115'),
    0x54c77e61: (0x5805ab4b, '526c8d', 'London Grey · HQ #526C8D'),
    0x5552f5bb: (0x458a3697, 'ab3f00', 'Orange · HQ #AB3F00 · Palette #AB6800'),
    0x55c9efce: (0xff7a8d7d, 'b8b8b8', 'HQ #B8B8B8 · Palette #BAB8B8'),
    0x58aebf56: (0x373b086e, '474747', 'HQ #474747'),
    0x5ad72b05: (0x1d488e2e, '543713', 'Choco Brown · HQ #543713'),
    0x5b865db6: (0x57a46a9b, '252525', 'Onyx Black · HQ #252525 · Palette #494949'),
    0x5bb27917: (0xabc1bc3d, '736b5d', 'Pueblo Beige · HQ #736B5D'),
    0x5bf2ff82: (0xf6a8b934, '2b537c', 'Denim Blue · HQ #2B537C'),
    0x5c21e45a: (0xe24c4ce5, 'e05707', 'HQ #E05707 · Palette #B6561E'),
    0x5fb40724: (0xc60bbf4f, '5f6e7c', 'Steel Blue · HQ #5F6E7C'),
    0x61899942: (0x7cd1db5e, 'bfba17', 'Yellow Bird · HQ #BFBA17 · Palette #999529'),
    0x63828cf1: (0x227a13cd, '781616', 'Graceful Red · HQ #781616'),
    0x63af4913: (0x7bfbe1ea, '006f9d', 'Spinnaker Blue · HQ #006F9D'),
    0x660c430a: (0x817cb8ae, '3d2700', 'Brown · HQ #3D2700 · Palette #544935'),
    0x66e45a14: (0xe94c03bb, '180026', 'Black Purple · HQ #180026 · Palette #4D086E'),
    0x6710b619: (0x78db7dfc, '18a6c9', 'Maui Blue Poly · HQ #18A6C9 · Palette #1EAACD'),
    0x67325545: (0xd07a86a9, '8c627c', 'Pearl Pink · HQ #8C627C'),
    0x69481921: (0x8d4fe8be, '002622', 'Dark Green · HQ #002622 · Palette #344F38'),
    0x6a19e58b: (0xc7baadbd, '00999c', 'Breakfast Blue · HQ #00999C · Palette #377D7E'),
    0x6c9a9431: (0x18d52e6b, '5c4e42', 'Gray Brown · HQ #5C4E42'),
    0x6ff8e402: (0x3671e5eb, '363029', 'Tanker Brown · HQ #363029'),
    0x70ee634b: (0x85d7086e, 'ffda04', 'Canary Yellow · HQ #FFDA04 · Palette #D1B409'),
    0x71ef2882: (0xea9369a6, '515459', 'Steel Grey · HQ #515459'),
    0x728b812a: (0x2454a710, 'ab2503', 'Lava Red · HQ #AB2503'),
    0x77fa175f: (0x57090f9a, 'b35286', 'HQ #B35286 · Palette #775E6F'),
    0x79baf277: (0xc207147c, '8d9fb8', 'Diamond Blue · HQ #8D9FB8'),
    0x79bf27b5: (0x2141351f, '61815e', 'Sage Green · HQ #61815E'),
    0x79f6e8ae: (0x75c7dab8, 'b3364a', 'Paradise Pink · HQ #B3364A'),
    0x7a3edeb2: (0xc2e55c01, '55301f', 'HQ #55301F'),
    0x7a48528f: (0x04acb4ef, 'a1896c', 'Beach Sand · HQ #A1896C'),
    0x7d35fcc6: (0x90ac7e94, '2c567a', 'Tanker Blue · HQ #2C567A'),
    0x7d597ba5: (0xae69e6ed, '320642', 'Purple Met · HQ #320642 · Palette #55196E'),
    0x7d90138b: (0x52693c6e, '661313', 'Garnet Red · HQ #661313'),
    0x7edc5ec8: (0xee3b432a, 'c5613c', 'HQ #C5613C'),
    0x7f57aa77: (0xe04b7c19, '4ec553', 'HQ #4EC553'),
    0x80607e3c: (0xe4d4ab45, '9e0000', 'Red · HQ #9E0000'),
    0x80cbff3d: (0xf62feacb, 'cc8b4e', 'Worn Orange · HQ #CC8B4E'),
    0x80e233f6: (0x26a26f04, '384054', 'Harbor Blue · HQ #384054 · Palette #4B546B'),
    0x81ddc232: (0x5b0cee43, 'decfb8', 'Thunder Beige · HQ #DECFB8'),
    0x82b9d227: (0x35c133db, '12298c', 'Dark Brilliant Blue · HQ #12298C · Palette #33679D'),
    0x8393f677: (0x28ae1a34, '1b6bc7', 'Azure Blue · HQ #1B6BC7'),
    0x83af1306: (0x2bb7c878, '12331b', 'Hunter Green · HQ #12331B · Palette #1B4B28'),
    0x841584dd: (0xee070df5, '3a4f5e', 'Sea Foam Blue · HQ #3A4F5E'),
    0x841c9768: (0xcfcc4ba5, '9e8c77', 'Honey Beige · HQ #9E8C77'),
    0x84986817: (0x85a61faf, '466152', 'Jungle Green · HQ #466152'),
    0x852bfe1e: (0xfb00a38c, 'd6d300', 'Lemon Yellow · HQ #D6D300 · Palette #C6C309'),
    0x85905c8d: (0x7d345380, '330000', 'Black Red · HQ #330000 · Palette #670707'),
    0x87f4eea8: (0xadb74637, '730922', 'Cabernet Red · HQ #730922'),
    0x880ded69: (0x7c0c4138, '282828', 'Tanker Charcoal · HQ #282828'),
    0x883832a0: (0x017df1d2, '0d0d0d', 'Black · HQ #0D0D0D · Palette unknown'),
    0x8942522d: (0xfcbc950f, '56963b', 'Bright Green · HQ #56963B'),
    0x89689b29: (0x9f0c1bb6, '862ecc', 'Pure Violet · HQ #862ECC'),
    0x8c706cac: (0x28c0ca9c, '40a756', 'Emerald Green · HQ #40A756'),
    0x8ca22180: (0xb37847d9, '25282e', 'HQ #25282E · Palette #45474C'),
    0x8dbab119: (0x3c66bf31, '585654', 'Chalk Grey · HQ #585654'),
    0x8dfd9697: (0xa7773875, '6d7b8f', 'Cadet Grey · HQ #6D7B8F'),
    0x8e3e5eb5: (0x86873800, '7d0017', 'Candy Red · HQ #7D0017'),
    0x8e5089aa: (0xf42064ff, '34383b', 'Dark Silver · HQ #34383B · Palette #4B4F51'),
    0x8e657ad8: (0x853eba76, '8c785a', 'Straw Beige · HQ #8C785A'),
    0x8f3ff9de: (0x1939eee4, '0055c4', 'Bright Blue · HQ #0055C4'),
    0x8fafaf2c: (0x5b11d5bb, '4f4f4f', 'Tanker Pewter · HQ #4F4F4F'),
    0x905a215c: (0xef8066b4, '7f766c', 'Cotton Brown · HQ #7F766C'),
    0x9127c6e6: (0x331751d4, '6f533e', 'Cedar Brown · HQ #6F533E'),
    0x914ad223: (0xc30b33d8, '418503', 'Lime Green · HQ #418503'),
    0x92463f48: (0x9d00199b, '1c2f4f', 'Saxony Blue · HQ #1C2F4F · Palette #273C5E'),
    0x92c7b8eb: (0xcdb86dce, '333333', 'Stone Silver · HQ #333333 · Palette #4B4A4A'),
    0x95562aa9: (0xc76a773b, 'b2b2b7', 'Cloud Grey · HQ #B2B2B7'),
    0x9594f3a3: (0x9dac1d7b, '332f59', 'Purple Blue · HQ #332F59 · Palette #4D3F7A'),
    0x960b6221: (0xd7a64e90, '784d18', 'HQ #784D18'),
    0x965093b7: (0xe1f9a0e1, '85785f', 'Dark Ivory · HQ #85785F'),
    0x979132e7: (0x4e6582d9, 'ab505f', 'Rose Pink · HQ #AB505F'),
    0x9799676e: (0x1dfdaf1f, '294228', 'Tanker Green · HQ #294228'),
    0x98cc6299: (0x542ebf8b, 'ffffff', 'Pure White · HQ #FFFFFF'),
    0x99cf3901: (0x3b0e74ce, '47783c', 'Securicor Green · HQ #47783C'),
    0x9c216c43: (0xb79d5222, '2571db', 'HQ #2571DB · Palette #436ECF'),
    0x9c31e8d8: (0x99c622d4, '04451a', 'Util Green · HQ #04451A · Palette #3E5D44'),
    0x9d9dfcd3: (0xc32c977e, '272b30', 'Midnight Silver · HQ #272B30 · Palette #44494F'),
    0x9da8c90c: (0x4001d7b8, '8b8f63', 'Uniform Green · HQ #8B8F63 · Palette #8A8778'),
    0x9e570473: (0xc568554c, '453328', 'Dark Beechwood Brown · HQ #453328 · Palette #544135'),
    0x9e96c519: (0x63160113, '112d69', 'Blue · HQ #112D69 · Palette #0F1C69'),
    0x9f4d81a4: (0xa3b13f33, '383430', 'Anthracite Grey · HQ #383430 · Palette #4E4C4A'),
    0xa0156393: (0x3a429705, '442128', 'Plum Red · HQ #442128 · Palette #67333D'),
    0xa090f78f: (0x519c4e5e, '459f25', 'Slime Green · HQ #459F25'),
    0xa25fc444: (0x98562ee0, '95a86d', 'Crocodile Green · HQ #95A86D'),
    0xa279a287: (0xf7b7cce0, '7d8b7e', 'Ice Green · HQ #7D8B7E'),
    0xa3540067: (0xbb450cd5, 'feae1d', 'Gold Orange · HQ #FEAE1D · Palette #D49D39'),
    0xa523ab48: (0x862c0740, '3a4d39', 'Worn Green · HQ #3A4D39'),
    0xa5f2211b: (0x6008cbab, 'bebebe', 'Rhino Grey · HQ #BEBEBE'),
    0xa642682c: (0x60904864, 'b3b9c9', 'Frost White · HQ #B3B9C9'),
    0xa6ce130d: (0x3c306592, '802d45', 'Dark Pink · HQ #802D45'),
    0xa7609546: (0x03193111, '7e3c4d', 'HQ #7E3C4D'),
    0xab6ac405: (0x5ea1d66c, '678900', 'Pear Green · HQ #678900'),
    0xab75ba5e: (0x9d3d67fc, '07143d', 'Galaxy Blue · HQ #07143D · Palette #10256B'),
    0xaca579a8: (0x54962f7d, 'bf0606', 'Bright Red · HQ #BF0606'),
    0xae14e137: (0x24a9dc10, '943d03', 'Sunrise Orange · HQ #943D03'),
    0xb280024d: (0xe300319f, '404243', 'Smoke Grey · HQ #404243 · Palette #4F4F4F'),
    0xb289f58a: (0x8213e2f7, '0d5713', 'Green · HQ #0D5713'),
    0xb34ed581: (0x1753132b, '808181', 'HQ #808181'),
    0xb3f195b0: (0xfd196877, '232323', 'Graphite Black · HQ #232323 · Palette #494949'),
    0xb449adf7: (0x70b59cf3, '690000', 'Wine Red · HQ #690000 · Palette #780000'),
    0xb44d535c: (0x08eac6e9, '9e7242', 'Classic Gold · HQ #9E7242'),
    0xb4e18638: (0x76e9c840, '26481f', 'HQ #26481F · Palette #305728'),
    0xb5e96fc2: (0x42b55088, '8e9ba3', 'Tanker Sky Blue · HQ #8E9BA3'),
    0xb6e21d60: (0x5277a199, '1e2042', 'Midnight Blue · HQ #1E2042 · Palette #30525E'),
    0xb6f20dc9: (0xd8970d07, 'ad9277', 'Camel Beige · HQ #AD9277'),
    0xb7c92ece: (0xf3ec20b9, 'f56a2a', 'Fire Orange · HQ #F56A2A · Palette #D27924'),
    0xb8220118: (0x3b62b035, '894b33', 'HQ #894B33'),
    0xbb60f051: (0x782b1130, '800120', 'Mahogany · HQ #800120'),
    0xbbad0dce: (0x40b20445, 'db2c7b', 'Hot Pink · HQ #DB2C7B'),
    0xbc18a35a: (0xa614a8cd, '998d73', 'Sun Bleached Sand · HQ #998D73 · Palette #89806C'),
    0xbd1afb65: (0x69d4954f, 'd6a97c', 'Worn Light Orange · HQ #D6A97C'),
    0xbde163f5: (0xdbac689f, '4d4427', 'Olive Drab · HQ #4D4427 · Palette #4C4D26'),
    0xbf364882: (0x56478b22, '585c39', 'Olive Army Green · HQ #585C39'),
    0xbf5dcba7: (0x15125ba8, '82828a', 'Storm Grey · HQ #82828A'),
    0xbf84c362: (0xd0c022ce, 'ca3dcc', 'Atomic Pink · HQ #CA3DCC'),
    0xc12fd058: (0x4f4c1743, '0ca7c3', 'Electric Blue · HQ #0CA7C3 · Palette #0FB1AE'),
    0xc1da63be: (0x590af6e8, 'be8b8f', 'Crepe Pink · HQ #BE8B8F'),
    0xc21cfa62: (0x9b55dd54, '996767', 'Pale Grey Pink · HQ #996767'),
    0xc3d1c875: (0x5ee1737a, '323b47', 'HQ #323B47 · Palette #4B5056'),
    0xc558fbad: (0x14d38592, '475c47', 'HQ #475C47'),
    0xc67d62ce: (0xe8ca4423, '4a4c4e', 'HQ #4A4C4E'),
    0xc8f57496: (0x9a834e2a, '733f49', 'HQ #733F49'),
    0xc94771eb: (0xe54b95f4, 'd68383', 'Salmon Pink · HQ #D68383'),
    0xcac359e0: (0x88ed9062, '284357', 'Nautical Blue · HQ #284357 · Palette #375871'),
    0xcc2ea89b: (0x914665f9, 'c3c3c3', 'Off White · HQ #C3C3C3 · Palette #D8D8D8/#E6E6E6'),
    0xce560f44: (0x00534bf3, 'b4b4b4', 'Brilliant Silver · HQ #B4B4B4'),
    0xced9dbf8: (0xef62275b, '5d4837', 'Mocha Brown · HQ #5D4837 · Palette #6D6157'),
    0xd06cd4e4: (0xa57a6db4, 'eb9617', 'Amber Orange · HQ #EB9617 · Palette #DA7A17'),
    0xd3c6098a: (0x9adbe114, '001029', 'Navy Blue · HQ #001029 · Palette #1A4E68'),
    0xd3e2f9ba: (0x2d2d3d79, 'b84f7b', 'Medium Pink · HQ #B84F7B'),
    0xd401c568: (0xb462579e, '565758', 'Cashmere Grey · HQ #565758'),
    0xd58982c0: (0x764d730f, '2f4233', 'Worn Dark Green · HQ #2F4233 · Palette #445047'),
    0xd7d082f7: (0x8eca1b8d, 'a2cfed', 'HQ #A2CFED'),
    0xd828f90f: (0xee697e3a, 'bd4800', 'HQ #BD4800 · Palette #BA7A27'),
    0xd93706a7: (0x26c44014, '113b00', 'Forest Green · HQ #113B00 · Palette #454E41'),
    0xd9a0c8f9: (0x86e7b632, '665b54', 'Worn Brown · HQ #665B54'),
    0xdb821758: (0xc38c8567, '142a3d', 'HQ #142A3D · Palette #46515B'),
    0xdb966df9: (0xc1320e5e, '363636', 'Raven Black · HQ #363636 · Palette #494949'),
    0xdd38e5c4: (0x8b777f52, '7f766c', 'Lava Grey · HQ #7F766C'),
    0xdeefa00a: (0x2d82386a, 'd40000', 'Formula Red · HQ #D40000 · Palette #B50202'),
    0xdf4c35a3: (0xa7f87fe6, '9e8868', 'Desert Brown · HQ #9E8868'),
    0xdffa1d01: (0xb3d3949d, '694832', 'Medium Brown · HQ #694832'),
    0xe11cfee2: (0x4ba8570b, '4a3a35', 'Hickory Brown · HQ #4A3A35 · Palette #544540'),
    0xe19fce61: (0x4f44d0a2, '00403a', 'Sea Green · HQ #00403A · Palette #034C45'),
    0xe24c2961: (0x1a8929d8, 'bfaa7e', 'Desert Tan · HQ #BFAA7E'),
    0xe27c2360: (0xc2814908, '4ecccf', 'Mist Blue · HQ #4ECCCF · Palette #55BCC5'),
    0xe4dab7b4: (0x372ab738, '1f3e73', 'Lightning Blue · HQ #1F3E73'),
    0xe6300c26: (0x844fa936, 'e6a216', 'Honey Yellow · HQ #E6A216'),
    0xe65fb3ce: (0x8120f55b, '001329', 'Black Blue · HQ #001329 · Palette #444F5E'),
    0xe7b59ac4: (0x26b30ee3, '570900', 'Dark Red · HQ #570900 · Palette #690000'),
    0xe7de3b78: (0xcc937a55, 'bfb7a0', 'Oat Beige · HQ #BFB7A0'),
    0xe9263860: (0x9ad93f81, '7d0046', 'Dark Magenta · HQ #7D0046'),
    0xe9a0a4f8: (0xa6df783a, '508dbf', 'Bright Sky Blue · HQ #508DBF'),
    0xe9d805a4: (0x1f63b6d5, '497987', 'Planet Blue · HQ #497987'),
    0xeb342777: (0x494a80c9, 'bd5246', 'Vermillion Pink · HQ #BD5246'),
    0xeb5fe1b3: (0x100d26c7, '26481f', 'HQ #26481F · Palette #2E5526'),
    0xec33cce3: (0x31e5393e, 'b8a582', 'Cream · HQ #B8A582'),
    0xeef6b398: (0x0ffacaac, '5f554b', 'Night Brown · HQ #5F554B'),
    0xf1d3809f: (0x79dc8463, 'd4b044', 'Mustard Yellow · HQ #D4B044 · Palette #BFA041'),
    0xf416f80c: (0x34b6726d, '262626', 'Ink Black · HQ #262626 · Palette #464444'),
    0xf5b6edfa: (0x1dd0288a, '9abac5', 'HQ #9ABAC5'),
    0xf6d42470: (0x8be5c345, '006cab', 'Util Bright Blue · HQ #006CAB'),
    0xf6ec90c6: (0x347dcc1b, '777c87', 'Blue Silver · HQ #777C87'),
    0xf95f0539: (0xc9d2fc7f, '001c59', 'Met Blue · HQ #001C59 · Palette #1A4673'),
    0xfb62517d: (0xa17a60bf, '801830', 'HQ #801830'),
    0xfc9dc9d1: (0x4ce1979d, '646464', 'Granite Grey · HQ #646464'),
    0xfe0115b5: (0x7d91ee7d, '000d14', 'Midnight Dark Blue · HQ #000D14'),
}


def finish_choices(model):
    return MODELS[model][2] + FINISH_EXTRAS[model]


def matching_pair(model, words):
    import garagefactory as gf
    if any(w in PARENTS for w in words):
        return None
    base, saved, coat = ([w for w in words if w in gf.GROUPS[group]] for group in (BASE, SLOT, FINISH))
    if len(base) != 1 or len(saved) != 1 or len(coat) != 1 or coat[0] not in finish_choices(model):
        return None
    original = PAIRS[base[0]][0] if base[0] in PAIRS else None
    if not original or (saved[0] != original and saved[0] not in CHOICES):
        return None
    return original


def available(model, spec, words, children, slots):
    if model not in MODELS or MODELS[model][0] != spec:
        return None
    import garagefactory as gf
    for row in children:
        if row['slot'] in slots or row['item'] in PAIR_ITEMS or row['item'] in PARENTS:
            return None
        if any(row['item'] in gf.ITEMS[k] or row['item'] in gf.GROUPS[k] for k in (BASE, SLOT, FINISH)):
            return None
    return matching_pair(model, words)


def describe(model, original, names, colors):
    for word in finish_choices(model):
        names['%08x' % word] = FINISH_NAMES[word]
    for base, (light, rgb, label) in PAIRS.items():
        names['%08x' % base] = label
        colors['%08x' % base] = rgb
        key = '%08x' % light
        names[key] = 'Matching highlight · Source references differ'
        colors.pop(key, None)
    for word, (label, rgb) in CHOICES.items():
        key = '%08x' % word
        names[key] = label
        colors[key] = rgb


def replace(state, words, swap):
    """Update an existing base and its reflection without moving either word.

    Follow the base only if the saved highlight was paired. A saved or
    explicitly chosen independent highlight stays until reset to 'match'.
    """
    import garagefactory as gf
    original = state.get('fifthPair')
    if not original or swap.get('rows'):
        return None
    touched = set(swap['put']) | set(swap['drop'])
    if any(not gf.GROUPS[s].isdisjoint(touched) for s in (BASE, SLOT)):
        return None
    if matching_pair(state['model'], words) != original:
        return None
    base = next(w for w in words if w in PAIRS)
    saved = next(w for w in words if w in gf.GROUPS[SLOT])
    choice = swap['fifthPaint']
    target = choice.get('base', base)
    if target not in PAIRS:
        return None
    light = choice.get('highlight', 'match' if saved == original else saved)
    if light == 'match':
        light = PAIRS[target][0]
    elif light not in CHOICES:
        return None
    result = list(words)
    result[result.index(base)] = target
    result[result.index(saved)] = light
    return result
