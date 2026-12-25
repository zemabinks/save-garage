"""Additional inventory-backed choices for verified parked base records.

Keep model/spec membership separate from the shared shop catalog. Visible
labels describe recorded links and ratios, not tested in-game appearance.
"""

import garagemods
import garagestitch


CHOICES = {
    0x0dacc1f7: ('Tertiary paint link · 0dacc1f7', ''),
    0x1605b65b: ('Tertiary paint link · 1605b65b', ''),
    0x2276eb8b: ('Secondary paint link · 2276eb8b', ''),
    0x263d836e: ('Rim scale · 0.56× · Both axles · 263d836e', ''),
    0x2d7d91fa: ('Rim scale · 0.52× · Both axles · 2d7d91fa', ''),
    0x38482783: ('Rim scale · 0.54× · Both axles · 38482783', ''),
    0x3ecc3497: ('Rim scale · 0.50× · Both axles · 3ecc3497', ''),
    0x49914a15: ('Rim scale · 0.60× · Both axles · 49914a15', ''),
    0x53f75b3d: ('Rim scale · 0.62× · Both axles · 53f75b3d', ''),
    0x5be2eeb8: ('Rim scale · 0.58× · Both axles · 5be2eeb8', ''),
    0x60b74bbd: ('Secondary paint link · 60b74bbd', ''),
    0x665e9ee9: ('Tertiary paint link · 665e9ee9', ''),
    0x789fc36b: ('Secondary paint link · 789fc36b', ''),
    0x8284384a: ('Rim scale · 0.61× · Both axles · 8284384a', ''),
    0x9dcccb73: ('Secondary paint link · 9dcccb73', ''),
    0xa2d740c5: ('Tertiary paint link · a2d740c5', ''),
    0xc1227d5b: ('Secondary paint link · c1227d5b', ''),
    0xce130ac0: ('Tertiary paint link · ce130ac0', ''),
    0xeca347e0: ('Secondary paint link · eca347e0', ''),
    0xf8d7a4fb: ('Rim scale · 0.63× · Both axles · f8d7a4fb', ''),
}

# Model, base specification, slot and additional part words.
MODELS = {
    0x02e19879: (0x1f1fc479, {  # tiptruck
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_mirrors': (
            0xce130ac0, 0xeca347e0,
        ),
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0x08a1e122: (0xd494a6d8, {  # traileruld1
        'wheel_rim_size': (
            0x263d836e, 0x2d7d91fa, 0x38482783, 0x3ecc3497, 0x49914a15, 0x53f75b3d,
            0x5be2eeb8, 0x8284384a, 0xf8d7a4fb,
        ),
    }),
    0x0a90ed5c: (0xac7440a2, {  # phantom3
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_bumper_r': (
            0x1605b65b, 0x60b74bbd,
        ),
        'respray_ext_mirrors': (
            0xce130ac0, 0xeca347e0,
        ),
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0x0bee388d: (0x2fd6b71d, {  # digger
        'respray_ext_bumper_r': (
            0x1605b65b,
        ),
    }),
    0x1644d1b5: (0x2ee05e8a, {  # trailerboats1
        'wheel_rim_size': (
            0x263d836e, 0x2d7d91fa, 0x38482783, 0x3ecc3497, 0x49914a15, 0x53f75b3d,
            0x5be2eeb8, 0x8284384a, 0xf8d7a4fb,
        ),
    }),
    0x2189d250: (0xcf29880c, {  # apc
        'respray_ext_mirrors': (
            0xce130ac0, 0xeca347e0,
        ),
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0x21eee87d: (0x975cd01f, {  # packer
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_bumper_r': (
            0x1605b65b, 0x60b74bbd,
        ),
        'respray_ext_mirrors': (
            0xce130ac0, 0xeca347e0,
        ),
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0x2954a08a: (0xb9befc06, {  # iota
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_mirrors': (
            0xce130ac0, 0xeca347e0,
        ),
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0x2a72beab: (0xf2ca45bb, {  # trailersmall
        'wheel_rim_size': (
            0x263d836e, 0x2d7d91fa, 0x38482783, 0x3ecc3497, 0x49914a15, 0x53f75b3d,
            0x5be2eeb8, 0x8284384a, 0xf8d7a4fb,
        ),
    }),
    0x32b91ae8: (0x133b5da6, {  # biff
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_bumper_r': (
            0x1605b65b, 0x60b74bbd,
        ),
        'respray_ext_mirrors': (
            0xce130ac0, 0xeca347e0,
        ),
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0x35ed670b: (0xead13a83, {  # mule
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_bumper_f': (
            0x0dacc1f7,
        ),
        'respray_ext_mirrors': (
            0xce130ac0, 0xeca347e0,
        ),
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0x36e13b7a: (0xa64ecffe, {  # trailerwyman
        'wheel_rim_size': (
            0x263d836e, 0x2d7d91fa, 0x38482783, 0x3ecc3497, 0x49914a15, 0x53f75b3d,
            0x5be2eeb8, 0x8284384a, 0xf8d7a4fb,
        ),
    }),
    0x375e35b9: (0xebfd24d5, {  # furrowtc2350
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0x3d8bfbdc: (0x7112730e, {  # trailerbox
        'wheel_rim_size': (
            0x263d836e, 0x2d7d91fa, 0x38482783, 0x3ecc3497, 0x49914a15, 0x53f75b3d,
            0x5be2eeb8, 0x8284384a, 0xf8d7a4fb,
        ),
    }),
    0x443aefb6: (0xa3b70ce1, {  # voyager
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_bumper_r': (
            0x1605b65b, 0x60b74bbd,
        ),
        'wheel_rim_size': (
            0x263d836e, 0x2d7d91fa, 0x38482783, 0x3ecc3497, 0x49914a15, 0x53f75b3d,
            0x5be2eeb8, 0x8284384a, 0xf8d7a4fb,
        ),
    }),
    0x44623884: (0x01e9ad4f, {  # caddy
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0x45d56ada: (0xdcf24943, {  # ambulance
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_bumper_r': (
            0x1605b65b, 0x60b74bbd,
        ),
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0x4c80eb0e: (0x5a9a0d44, {  # airbus
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_bumper_r': (
            0x1605b65b, 0x60b74bbd,
        ),
        'respray_ext_mirrors': (
            0xce130ac0, 0xeca347e0,
        ),
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0x59b35f0c: (0x3bc85b48, {  # transgressor
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_bumper_r': (
            0x1605b65b, 0x60b74bbd,
        ),
        'respray_ext_mirrors': (
            0xce130ac0, 0xeca347e0,
        ),
    }),
    0x5a82f9ae: (0xd05ceb56, {  # hauler
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_bumper_r': (
            0x1605b65b, 0x60b74bbd,
        ),
        'respray_ext_mirrors': (
            0xce130ac0, 0xeca347e0,
        ),
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0x5a9ec131: (0x96948428, {  # brigade
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_bumper_r': (
            0x1605b65b, 0x60b74bbd,
        ),
        'respray_ext_mirrors': (
            0xce130ac0, 0xeca347e0,
        ),
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0x5d0aac8f: (0x1c765f87, {  # airtug
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
    }),
    0x64c2dcaf: (0x59541a6b, {  # trailerbaggage2
        'wheel_rim_size': (
            0x263d836e, 0x2d7d91fa, 0x38482783, 0x3ecc3497, 0x49914a15, 0x53f75b3d,
            0x5be2eeb8, 0x8284384a, 0xf8d7a4fb,
        ),
    }),
    0x65770e12: (0x73539166, {  # trailerjetfuel
        'wheel_rim_size': (
            0x263d836e, 0x2d7d91fa, 0x38482783, 0x3ecc3497, 0x49914a15, 0x53f75b3d,
            0x5be2eeb8, 0x8284384a, 0xf8d7a4fb,
        ),
    }),
    0x65bca221: (0xe61037dc, {  # firetruk2
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_bumper_r': (
            0x1605b65b, 0x60b74bbd,
        ),
        'respray_ext_mirrors': (
            0xce130ac0, 0xeca347e0,
        ),
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0x6827cf72: (0xde7b4163, {  # stockade
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_bumper_r': (
            0x1605b65b, 0x60b74bbd,
        ),
        'respray_ext_mirrors': (
            0xce130ac0, 0xeca347e0,
        ),
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0x7074f39d: (0x94ba1172, {  # bulldozer
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0x70cb15b3: (0x019b0403, {  # guardiantx2
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_bumper_r': (
            0x1605b65b, 0x60b74bbd,
        ),
        'respray_ext_mirrors': (
            0xce130ac0, 0xeca347e0,
        ),
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0x744ca80d: (0x9f7edb61, {  # taco
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_bumper_r': (
            0x1605b65b, 0x60b74bbd,
        ),
        'respray_ext_mirrors': (
            0xce130ac0, 0xeca347e0,
        ),
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0x77f52591: (0xcd08ccee, {  # golfcarthotrod
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_mirrors': (
            0xce130ac0, 0xeca347e0,
        ),
    }),
    0x7a61b330: (0x52bd63a8, {  # benson
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_mirrors': (
            0xce130ac0,
        ),
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0x7e84a23f: (0x04656996, {  # trailerboats5
        'wheel_rim_size': (
            0x263d836e, 0x2d7d91fa, 0x38482783, 0x3ecc3497, 0x49914a15, 0x53f75b3d,
            0x5be2eeb8, 0x8284384a, 0xf8d7a4fb,
        ),
    }),
    0x809683a6: (0x440812c4, {  # trailerfood
        'wheel_rim_size': (
            0x263d836e, 0x2d7d91fa, 0x38482783, 0x3ecc3497, 0x49914a15, 0x53f75b3d,
            0x5be2eeb8, 0x8284384a, 0xf8d7a4fb,
        ),
    }),
    0x812a4f6f: (0x199d21e6, {  # traileradvert
        'wheel_rim_size': (
            0x263d836e, 0x2d7d91fa, 0x38482783, 0x3ecc3497, 0x49914a15, 0x53f75b3d,
            0x5be2eeb8, 0x8284384a, 0xf8d7a4fb,
        ),
    }),
    0x84718d34: (0x7018b2c7, {  # coach
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_bumper_r': (
            0x1605b65b, 0x60b74bbd,
        ),
        'respray_ext_mirrors': (
            0xce130ac0, 0xeca347e0,
        ),
    }),
    0x8ba251f2: (0xb5416015, {  # quadtrailer
        'wheel_rim_size': (
            0x263d836e, 0x2d7d91fa, 0x38482783, 0x3ecc3497, 0x49914a15, 0x53f75b3d,
            0x5be2eeb8, 0x8284384a, 0xf8d7a4fb,
        ),
    }),
    0x9a5b1dcc: (0x2f0cab8f, {  # rubble
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_mirrors': (
            0xce130ac0, 0xeca347e0,
        ),
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0x9c46d824: (0xe63a8533, {  # mb210
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_mirrors': (
            0xce130ac0, 0xeca347e0,
        ),
    }),
    0xa5be6c3c: (0xe8690b0a, {  # bison4
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_bumper_r': (
            0x1605b65b, 0x60b74bbd,
        ),
        'respray_ext_mirrors': (
            0xce130ac0, 0xeca347e0,
        ),
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0xa85f3a53: (0xfb299d0f, {  # trailergenerator
        'wheel_rim_size': (
            0xf8d7a4fb,
        ),
    }),
    0xac0ebe9c: (0x0515cd38, {  # bus2_frag
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_bumper_r': (
            0x1605b65b, 0x60b74bbd,
        ),
    }),
    0xb12314e0: (0xfc6a76cb, {  # towtruck
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_mirrors': (
            0xce130ac0, 0xeca347e0,
        ),
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0xb44e0dd1: (0x07c071f3, {  # trailerboats2
        'wheel_rim_size': (
            0x263d836e, 0x2d7d91fa, 0x38482783, 0x3ecc3497, 0x49914a15, 0x53f75b3d,
            0x5be2eeb8, 0x8284384a, 0xf8d7a4fb,
        ),
    }),
    0xb822a1aa: (0xdf4cd0f8, {  # riot
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_bumper_r': (
            0x1605b65b, 0x60b74bbd,
        ),
        'respray_ext_mirrors': (
            0xce130ac0,
        ),
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0xbe819c63: (0x7ad0649c, {  # rentalbus
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_bumper_r': (
            0x1605b65b, 0x60b74bbd,
        ),
        'respray_ext_mirrors': (
            0xce130ac0, 0xeca347e0,
        ),
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0xc05db7e1: (0x8bda8d6e, {  # trailertip
        'wheel_rim_size': (
            0x263d836e, 0x2d7d91fa, 0x38482783, 0x3ecc3497, 0x49914a15, 0x53f75b3d,
            0x5be2eeb8, 0x8284384a, 0xf8d7a4fb,
        ),
    }),
    0xc4a0e84a: (0xbd8d7d0c, {  # trailersmoker
        'wheel_rim_size': (
            0x263d836e, 0x2d7d91fa, 0x38482783, 0x3ecc3497, 0x49914a15, 0x53f75b3d,
            0x5be2eeb8, 0x8284384a, 0xf8d7a4fb,
        ),
    }),
    0xc69dd688: (0x18c04aef, {  # trailercar
        'wheel_rim_size': (
            0x263d836e, 0x2d7d91fa, 0x38482783, 0x3ecc3497, 0x49914a15, 0x53f75b3d,
            0x5be2eeb8, 0x8284384a, 0xf8d7a4fb,
        ),
    }),
    0xcaeaccef: (0x1b9137c9, {  # trailerfuel
        'wheel_rim_size': (
            0x263d836e, 0x2d7d91fa, 0x38482783, 0x3ecc3497, 0x49914a15, 0x53f75b3d,
            0x5be2eeb8, 0x8284384a, 0xf8d7a4fb,
        ),
    }),
    0xcbb2be0e: (0xb426a35f, {  # trailers
        'respray_ext_bumper_r': (
            0x1605b65b, 0x60b74bbd,
        ),
        'wheel_rim_size': (
            0xf8d7a4fb,
        ),
    }),
    0xcd935ef9: (0x22a64c84, {  # ripley
        'respray_ext_bonnet': (
            0xa2d740c5,
        ),
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_bumper_r': (
            0x1605b65b, 0x60b74bbd,
        ),
        'respray_ext_mirrors': (
            0xce130ac0, 0xeca347e0,
        ),
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0xd09e6bcd: (0xb24c4aa7, {  # ambulance2
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_mirrors': (
            0xce130ac0, 0xeca347e0,
        ),
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0xd0cac6ca: (0x5ba8ed10, {  # trailerboats4
        'wheel_rim_size': (
            0x263d836e, 0x2d7d91fa, 0x38482783, 0x3ecc3497, 0x49914a15, 0x53f75b3d,
            0x5be2eeb8, 0x8284384a, 0xf8d7a4fb,
        ),
    }),
    0xd1abb666: (0x96ebb49b, {  # freighttrailer
        'wheel_rim_size': (
            0x263d836e, 0x2d7d91fa, 0x38482783, 0x3ecc3497, 0x49914a15, 0x53f75b3d,
            0x5be2eeb8, 0x8284384a, 0xf8d7a4fb,
        ),
    }),
    0xd7855a4d: (0xbdee6695, {  # bus2_dmg
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_bumper_r': (
            0x1605b65b, 0x60b74bbd,
        ),
    }),
    0xd80f4a44: (0xd62c3613, {  # patriot3
        'respray_ext_bedliner': (
            0x665e9ee9, 0x789fc36b,
        ),
        'respray_ext_bonnet': (
            0xa2d740c5, 0xc1227d5b,
        ),
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_bumper_r': (
            0x1605b65b, 0x60b74bbd,
        ),
        'respray_ext_mirrors': (
            0xce130ac0, 0xeca347e0,
        ),
        'respray_ext_roof': (
            0x9dcccb73,
        ),
    }),
    0xd9484c05: (0x063c948d, {  # trailermotorbike
        'wheel_rim_size': (
            0x263d836e, 0x2d7d91fa, 0x38482783, 0x3ecc3497, 0x49914a15, 0x53f75b3d,
            0x5be2eeb8, 0x8284384a, 0xf8d7a4fb,
        ),
    }),
    0xe1ffe934: (0xc9e8bfc7, {  # trailerboats3
        'wheel_rim_size': (
            0x263d836e, 0x2d7d91fa, 0x38482783, 0x3ecc3497, 0x49914a15, 0x53f75b3d,
            0x5be2eeb8, 0x8284384a, 0xf8d7a4fb,
        ),
    }),
    0xe82ae656: (0xf820bb4e, {  # baletrailer
        'wheel_rim_size': (
            0x263d836e, 0x2d7d91fa, 0x38482783, 0x3ecc3497, 0x49914a15, 0x53f75b3d,
            0x5be2eeb8, 0x8284384a, 0xf8d7a4fb,
        ),
    }),
    0xea794ba2: (0x92037f3c, {  # trailerlivestock
        'wheel_rim_size': (
            0x263d836e, 0x2d7d91fa, 0x38482783, 0x3ecc3497, 0x49914a15, 0x53f75b3d,
            0x5be2eeb8, 0x8284384a, 0xf8d7a4fb,
        ),
    }),
    0xf4ad296a: (0xd9b0387d, {  # trailergooseneck
        'wheel_rim_size': (
            0x263d836e, 0x2d7d91fa, 0x38482783, 0x3ecc3497, 0x49914a15, 0x53f75b3d,
            0x5be2eeb8, 0x8284384a, 0xf8d7a4fb,
        ),
    }),
    0xf57463bb: (0xa5f3f945, {  # bus2
        'respray_ext_bumper_f': (
            0x0dacc1f7, 0x2276eb8b,
        ),
        'respray_ext_bumper_r': (
            0x1605b65b, 0x60b74bbd,
        ),
    }),
}

# A both-axle ratio must not override an existing front/rear split.
SPLIT_RIMS = frozenset((
    0x06221560, 0x06973798, 0x09940288, 0x0e411a02, 0x0fb69cf1, 0x1076392c,
    0x107838b8, 0x13ec2558, 0x18095a7c, 0x1bdaa715, 0x2074e7ef, 0x21493eee,
    0x26324684, 0x2981dc1f, 0x2a0cfe83, 0x2b860175, 0x3474e309, 0x3d797876,
    0x4080fe81, 0x46767c4c, 0x47c698a8, 0x48db8f3a, 0x4df242e5, 0x51791d0d,
    0x5342a408, 0x59863c27, 0x59c14b49, 0x5fb2b980, 0x65adf260, 0x6bf6556f,
    0x6c06efd4, 0x725a556f, 0x744c71b3, 0x752c0dfc, 0x777e1604, 0x8466b33d,
    0x8697b437, 0x8a408e9b, 0x8c0088bf, 0x94cd50a2, 0x950e333a, 0x97b7d9df,
    0x987e2b16, 0x9a6c2436, 0xa682d623, 0xab118092, 0xacd180aa, 0xad145442,
    0xb6195b90, 0xb66175e0, 0xbb5af0cf, 0xbb7fe7bd, 0xc692fc83, 0xcbddbec2,
    0xd0d51107, 0xd5061ac9, 0xd69dd7aa, 0xd716a84e, 0xda285b57, 0xdd693853,
    0xe0f0ec50, 0xe325b5a8, 0xe3c9b850, 0xe611c63c, 0xe8d74f2f, 0xeb54fdb0,
    0xf29eee5a, 0xf470934b, 0xf5bb5c33, 0xfe1e1404, 0xfe3814b0, 0xff7eee5a,
))


def options(model, spec, slots, catalog, words):
    result = {}
    entry = MODELS.get(model)
    if entry and entry[0] == spec:
        result.update(entry[1])
    if garagestitch.SLOT in catalog and garagestitch.SLOT in slots:
        extra = garagestitch.extra(model, spec, catalog[garagestitch.SLOT]['options'])
        if extra:
            result[garagestitch.SLOT] = extra
    if 'wheel_rim_size' in result and not SPLIT_RIMS.isdisjoint(words):
        del result['wheel_rim_size']
    return result


# Headlight list a9bcd4c6 uses ordinary shop items, including No Tint.
# The existing shop catalog already supplies all fourteen item IDs.
HEADLIGHT = 'light_tint_front'
HEADLIGHT_SPECS = {
    0x02e19879: 0x1f1fc479,  # tiptruck
    0x0535315e: 0xc37c2860,  # pulsebike
    0x0a90ed5c: 0xac7440a2,  # phantom3
    0x21eee87d: 0x975cd01f,  # packer
    0x2954a08a: 0xb9befc06,  # iota
    0x32b91ae8: 0x133b5da6,  # biff
    0x3d6aaa9b: 0x59b4e6e4,  # freight
    0x44623884: 0x01e9ad4f,  # caddy
    0x45d56ada: 0xdcf24943,  # ambulance
    0x4c80eb0e: 0x5a9a0d44,  # airbus
    0x5a82f9ae: 0xd05ceb56,  # hauler
    0x5a9ec131: 0x96948428,  # brigade
    0x5dbbf4ba: 0xce786f19,  # telehandler
    0x65bca221: 0xe61037dc,  # firetruk2
    0x6827cf72: 0xde7b4163,  # stockade
    0x7074f39d: 0x94ba1172,  # bulldozer
    0x744ca80d: 0x9f7edb61,  # taco
    0x77f52591: 0xcd08ccee,  # golfcarthotrod
    0x7a61b330: 0x52bd63a8,  # benson
    0x9a5b1dcc: 0x2f0cab8f,  # rubble
    0x9c46d824: 0xe63a8533,  # mb210
    0xa5be6c3c: 0xe8690b0a,  # bison4
    0xb12314e0: 0xfc6a76cb,  # towtruck
    0xb822a1aa: 0xdf4cd0f8,  # riot
    0xbe819c63: 0x7ad0649c,  # rentalbus
    0xc2974024: 0xb80caac0,  # seashark
    0xcd935ef9: 0x22a64c84,  # ripley
    0xd09e6bcd: 0xb24c4aa7,  # ambulance2
    0xdff0594c: 0x2df9b0aa,  # caddy2
    0xe36b87a2: 0xbca08d5a,  # sedna
}
HEADLIGHT_OPTIONS = {
    0x23ec9125: ('No Tint · 23ec9125', 'ffffff'),
    0x60c13f50: ('10% Black Tint · 60c13f50', 'f0f0f0'),
    0x808b0177: ('30% Black Tint · 808b0177', 'bdbdbd'),
    0x4c177b88: ('50% Black Tint · 4c177b88', '808080'),
    0xb576d0dd: ('70% Black Tint · b576d0dd', '424242'),
    0x094b7189: ('90% Black Tint · 094b7189', '0f0f0f'),
    0x7cbe8f76: ('Blue Tint · 7cbe8f76', '8fc4ff'),
    0x1696f267: ('Cyan Tint · 1696f267', 'bdffff'),
    0xcdd1ee8d: ('Green Tint · cdd1ee8d', 'a6ff9c'),
    0xbc710f8a: ('Orange Tint · bc710f8a', 'ffcc78'),
    0x8019a39f: ('Pink Tint · 8019a39f', 'ff78cf'),
    0x701cdf46: ('Red Tint · 701cdf46', 'ff9478'),
    0x87781935: ('Yellow Tint · 87781935', 'ffff00'),
    0xf1a7326b: ('Purple Tint · f1a7326b', 'e378ff'),
}


# A partial pair, a duplicate or an item in the wrong slot is never empty.
_STITCH_WORDS = frozenset(w for w, slot in garagemods.LOOSE_SLOT.items() if slot == garagestitch.SLOT)
BASE_LISTS = {
    HEADLIGHT: (HEADLIGHT_SPECS, HEADLIGHT_OPTIONS,
                frozenset(w for w, s in garagemods.LOOSE_SLOT.items() if s == HEADLIGHT),
                frozenset(garagemods.ITEM[w] for w in HEADLIGHT_OPTIONS)),
    garagestitch.SLOT: (garagestitch.BASE_SPECS, garagestitch.BASE_OPTIONS,
                        _STITCH_WORDS | garagestitch.OTHER_WORDS,
                        frozenset(garagemods.ITEM[w] for w in _STITCH_WORDS) | garagestitch.OTHER_ITEMS),
}


def display(slot, word):
    if slot in BASE_LISTS:
        return BASE_LISTS[slot][1][word]
    return CHOICES[word]
