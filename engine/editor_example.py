# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Isolated preview models for the real editor.

Normally generated in memory. An authenticated local Mac window can instead
use one private snapshot, never a live slot or a path from a request.
"""
import os
import stat
import copy
import functools
import json
import struct
import types
import zlib
import featurelib as fl
import garage
import guns
import items
import money
import money as M
import compendium
import charlooks
import outfitdata as D
import outfits as O
import savedit
import teleport
import world

GROUP_KEYS = {'int32': '$0x085ee24c', 'float': '$0x0d49085d', 'bool': '$0x77096582', 'u8': '$0x456ae73c', 'int16': '$0xa17a2c2b', 'u32': '$0x40ee3695', 'int64': '$0x97232209'}
J = M.joaat
M32 = 0xffffffff
HIGH = 0x5eed0002
SP = (HIGH << 32) | 1
PREFIX = 0x1122334400000000
WEAR = '$0x9dac6294'
EMPTY_REST = {'$0x6a7e136d': {'$data': '0x9d26590d'}, '$0x8272bc03': {'$data': '0x9d26590d'}, '$0x5e8a4ee1': [], '$0x65be54f8': True, '$0x80f2b967': [], '$0xcabbe057': [], '$0x86a96822': {}, '$0xfb82c1d0': 1, '$0x3d5b2169': {}}
FILE = '__editor_example__SARC0001'

def container(sections):
    """JSAV bytes from [(section hash, section text)], in that order, padded to 16 bytes."""
    head = bytearray(b'JSAV' + struct.pack('<III', 3, len(sections), 0) + b'\0' * (20 * len(sections)))
    entries = []
    for h, text in sections:
        entries.append([h, 1, 0, len(head), len(text)])
        head += text
    out = bytearray(head)
    for i, e in enumerate(entries):
        struct.pack_into('<IIIII', out, 16 + 20 * i, *e)
    out += b'\0' * ((-len(out)) % 16)
    return bytes(out)

def code_section(sec_hash, payload):
    """A code-block section {"$0x7a47cb05": {"$0x<hash>": payload}} as compact JSON bytes."""
    return json.dumps({fl.CODE: {fl.key(sec_hash): payload}}, separators=(',', ':')).encode()

def _tok(kind, v):
    if kind == 'bool':
        return 'true' if v else 'false'
    if kind == 'float':
        return '%.6f' % v
    return '%d' % v

def stats_section(rows):
    """Stats section 0635cbd9 from [(kind, base, qualifier or 0, owner, value)]; names or hashes as in featurelib."""
    bases, quals, owners = [], [0], []
    idx = {}

    def index(table, x):
        h = fl.h(x) if x else 0
        if (id(table), h) not in idx:
            idx[(id(table), h)] = len(table)
            table.append(h)
        return idx[(id(table), h)]
    idx[(id(quals), 0)] = 0
    groups = {}
    for kind, base, qual, owner, value in rows:
        g = groups.setdefault(kind, ([], [], [], []))
        g[0].append(index(bases, base))
        g[1].append(index(quals, qual))
        g[2].append(index(owners, owner))
        g[3].append(_tok(kind, value))
    parts = []
    for kind, (b, q, o, v) in groups.items():
        parts.append('"%s":{"$0x92f37a48":[%s],"$0x4d20ff5b":[%s],"$0x46be9d78":[%s],"$0x450ce2f0":[%s]}' % (
            GROUP_KEYS[kind], ','.join(map(str, b)), ','.join(map(str, q)), ','.join(map(str, o)), ','.join(v)))
    parts.append('"$0x50983a95":[%s]' % ','.join(map(str, bases)))
    parts.append('"$0x592f1d24":[%s]' % ','.join(map(str, quals)))
    parts.append('"$0xe93457ea":[%s]' % ','.join(map(str, owners)))
    return ('{"%s":{"$0x0635cbd9":{%s}}}' % (fl.CODE, ','.join(parts))).encode()

def sections(b):
    """{section hash: text} of a container."""
    s = fl.Save(b)
    return {e[0]: t for e, t in zip(s.ents, s.secs)}

synth = types.SimpleNamespace(container=container, code_section=code_section, stats_section=stats_section, sections=sections)

def record(plate=b'EN4  76T', street=False, words=(0x11111111, 0x22222222), end=0x00a10000, spec='chavosxs'):
    """A vehicle record in the game's layout: header, the parts words, the plate TLV alone (the garage form) or tags 2-9
    (the street form, tags 3, 4 and 5 flagged as the game writes them), and the end marker."""
    body = bytearray(42 + 4 * len(words))
    struct.pack_into('<IIII', body, 4, 0, 10, 1, garage.J(spec + '_base_spec'))
    struct.pack_into('<I', body, 20, garage.J(spec))
    struct.pack_into('<HHHH', body, 24, 0x1234, 1, 0, 4 * len(words) + 4)
    struct.pack_into('<H', body, 38, len(words))
    for i, w in enumerate(words):
        struct.pack_into('<I', body, 42 + 4 * i, w)
    tags = [(7, plate)] if not street else [(t, plate if t == 7 else bytes(4 * t)) for t in range(2, 10)]
    for t, data in tags:
        body += struct.pack('<III', t, len(data), int(t in (3, 4, 5))) + data
    body += struct.pack('<III', M32, end, 0)
    struct.pack_into('<I', body, 0, len(body))
    return bytes(body)

def section(recs):
    """A Vehicles section (7e56d644) holding these records, compact as the game writes it."""
    rows = [{garage.K_REC_ID: rid, garage.K_REC_VER: 1, garage.K_REC_CRC: crc, garage.K_REC_BYTES: {'$content': 'char_array', '$data': list(raw)}}
            for rid, crc, raw in recs]
    return synth.code_section(garage.SEC_VEH, {garage.K_RECORDS: rows})

gp = types.SimpleNamespace(record=record, section=section)

def _col(content, vals):
    return {'$content': content, '$data': list(vals)}

def _make_garage_save(cars_spec):
    """Build a minimal synthetic JSAV save with one 3-spot garage holding cars_spec.

    Each entry in cars_spec is a dict:
      model: str (e.g. 'chavosxs')
      spot: int (0..2)
      key: int (SaveKey / record id)
      plate: bytes (8 bytes, default b'EN4  76T')
      street: bool (default False)
      words: tuple of u32 (default (0x11111111, 0x22222222))
      kids: list of (slot_hash, item_hash) direct children under the vehicle
      signed_crc: bool (write CRC as signed int32)
    """
    # Pick one 2-spot garage and one 1-spot garage from garagedata.PROPERTIES (3 spots total)
    prop2 = next(p for p in garage.PROPERTIES.values()
                 if p['kind'] == 'garage' and len(p['containers']) == 1 and p['containers'][0][3] == garage.J('garage_02'))
    prop1 = next(p for p in garage.PROPERTIES.values()
                 if p['kind'] == 'garage' and len(p['containers']) == 1 and p['containers'][0][3] == garage.J('garage_01'))

    main_rows = []
    veh_rows = []
    parents = []
    items = []

    def p_idx(pg):
        if pg not in parents:
            parents.append(pg)
        return parents.index(pg)

    def add_main(guid, pg, item, slot, qty=1, eq=False):
        idx = len(main_rows)
        main_rows.append((guid, p_idx(pg), item & M32, slot & M32, qty, eq))
        items.append((idx << 4) | 1)

    def add_veh(guid, pg, item, slot, park, serial, key, bits, pid):
        idx = len(veh_rows)
        veh_rows.append((guid, p_idx(pg), item & M32, slot & M32, 1, False,
                         0, garage._s32(park), garage._s32(serial), 0, 0, garage._s32(key),
                         bits, 0, garage._s32(pid), 0, 0, True, 0))
        items.append((idx << 4) | 2)

    g_root = PREFIX | 1
    g_prop_store = PREFIX | 2
    g_impound = PREFIX | 3
    g_excl = PREFIX | 4

    add_main(g_root, g_root, garage.J('character'), garage.J('slotid_root'))
    add_main(g_prop_store, g_root, garage.PROPERTY_STORAGE, garage.J('slotid_storage'))
    add_main(g_impound, g_root, garage.IMPOUND_STORAGE, garage.J('slotid_storage'))
    add_main(g_excl, g_root, garage.EXCLUSIVE, garage.J('slotid_storage'))

    def mount_prop(p, base):
        ci, cs, co, gi, go = p['containers'][0]
        gp_id, gc_id, gg_id = PREFIX | base, PREFIX | (base + co), PREFIX | (base + go)
        add_main(gp_id, g_prop_store, p['id'], garage.S_PROPERTY)
        add_main(gc_id, gp_id, ci, cs)
        add_main(gg_id, gc_id, gi, garage.S_GARAGE)
        return gg_id, p['id']

    g_gar2, pid2 = mount_prop(prop2, 10)
    g_gar1, pid1 = mount_prop(prop1, 20)
    spot_map = {0: (g_gar2, pid2, 0), 1: (g_gar2, pid2, 1), 2: (g_gar1, pid1, 0)}

    recs = []
    next_g = 100
    for i, c in enumerate(cars_spec):
        m = next(x for x in garage.MODELS.values() if x['name'] == c['model'])
        vg = PREFIX | next_g
        next_g += 1
        gar_guid, pid, k_spot = spot_map[c['spot']]
        spot_h = garage.SPOT[k_spot]
        key = c['key']
        add_veh(vg, gar_guid, m['item'], spot_h, spot_h, 0x5000 + i, key, garage.PARKED_BITS if key else 0, pid)
        for sl, it in c.get('kids', ()):
            kg = PREFIX | next_g
            next_g += 1
            add_main(kg, vg, it, sl, qty=1, eq=False)
        if key:
            raw = gp.record(plate=c.get('plate', b'EN4  76T'), street=c.get('street', False),
                            words=c.get('words', (0x11111111, 0x22222222)), spec=c['model'])
            crc = zlib.crc32(raw) & M32
            if c.get('signed_crc'):
                crc = garage._s32(crc)
            recs.append((key, crc, raw))

    main_obj = {
        garage.G: _col('int64_array', [r[0] for r in main_rows]),
        garage.P: _col('int_array', [r[1] for r in main_rows]),
        garage.I: _col('uint_array', [r[2] for r in main_rows]),
        garage.S: _col('uint_array', [r[3] for r in main_rows]),
        garage.Q: _col('int_array', [r[4] for r in main_rows]),
        garage.F: [r[5] for r in main_rows],
    }
    veh_types = ('int64_array', 'int_array', 'uint_array', 'uint_array', 'int_array', None,
                 'int_array', 'int_array', 'int_array', 'int_array', 'int_array', 'int_array',
                 'uint_array', 'int_array', 'int_array', 'int_array', 'int_array', None, 'int_array')
    veh_obj = {}
    for ci, col_key in enumerate(garage.VEH_COLUMNS):
        vals = [r[ci] for r in veh_rows]
        veh_obj[col_key] = vals if veh_types[ci] is None else _col(veh_types[ci], vals)

    empty_sub = {k: ([] if k == garage.F else _col('int_array', [])) for k in garage.MAIN_COLUMNS}
    inv0 = {
        garage.K_INV_ID: garage.LUCIA,
        money.K_MAIN: main_obj,
        garage.K_VEH: veh_obj,
        money.K_SUBLISTS[1]: dict(empty_sub),
        money.K_SUBLISTS[2]: dict(empty_sub),
        money.K_SUBLISTS[3]: dict(empty_sub),
        money.K_ITEMS: _col('int_array', items),
        money.K_PARENTS: _col('int64_array', parents),
    }
    sec_inv = synth.code_section(money.SEC_INV, {garage.K_INVS: [inv0]})
    sec_veh = gp.section(recs)
    sec_stats = synth.stats_section([('int32', 'propertiesowned', 0, fl.STORY, 1)])
    return synth.container([(money.SEC_INV, sec_inv), (garage.SEC_VEH, sec_veh), (fl.STATS, sec_stats)])

def col(kind, vals):
    return {'$content': kind, '$data': vals} if vals else {'$content': kind}

def signed(g):
    return g - (1 << 64) if g >= 1 << 63 else g

def inventory(who, owned=()):
    """One character's inventory: sp_player, the character's row (list 5), its weapon container, the wardrobe container
    and one wardrobe-list row under it per owned garment (8 hex digits, catalogue items)."""
    n = 0 if who == 'lucia' else 1
    root, base = (HIGH << 32) | (10 + n), 100 + 50 * n
    wardrobe = (HIGH << 32) | (base + 2)
    parents = [SP, root] + ([wardrobe] if owned else [])
    main = [(SP, 0, J('sp_player'), J('slotid_none'), 1), ((HIGH << 32) | base, 1, J('weapon_container'), J('slotid_weapon_container'), 1),
            (wardrobe, 1, J('wardrobe'), J('slotid_wardrobe'), 1)]
    wear = [((HIGH << 32) | (base + 10 + k), 2, int(g, 16), int(items.ITEMS[int(g, 16)]['s'], 16), 1) for k, g in enumerate(owned)]
    chars = [(root, 0, J('character'), J('slotid_character_%d' % n), 1)]

    def lst(rows, extra=()):
        out = {M.K_GUID: col('int64_array', [signed(r[0]) for r in rows]), M.K_PARENT: col('int_array', [r[1] for r in rows]),
               M.K_ITEM: col('int_array', [r[2] for r in rows]), M.K_SLOT: col('int_array', [r[3] for r in rows]),
               M.K_QTY: col('int64_array', [r[4] for r in rows]), M.K_FLAG: [False] * len(rows)}
        for k in extra:
            out[k] = col('int_array', [0] * len(rows)) if k not in guns.BOOL_COLUMNS else [False] * len(rows)
        return out
    entries = [(k << 4) | 1 for k in range(len(main))] + [(k << 4) | 4 for k in range(len(wear))] + [5]
    return {guns.K_INV_ID: guns.INVENTORY_ID[who] - (1 << 32), M.K_MAIN: lst(main), M.K_SUBLISTS[0]: lst([]),
            M.K_SUBLISTS[1]: lst([], guns.WEAPON_COLUMNS[6:]), M.K_SUBLISTS[2]: lst(wear, (WEAR,)), M.K_SUBLISTS[3]: lst(chars),
            M.K_ITEMS: col('int_array', entries), M.K_PARENTS: col('int64_array', [signed(p) for p in parents]), guns.K_HISTORY: []}

def outfit_record(slot, kits=(), label=0, flag=0):
    return {'$key': '0x%08x' % slot, '$0xfb5bb20d': [{'$0x65121749': {'$data': '0x%08x' % g}, '$0x3eaddcd7': {'$data': '0x%08x' % s}}
                                                    for g, s in kits],
            '$0x890aca98': [], '$0xce95106e': {'$data': '0x%08x' % label}, '$0xd690d968': flag}

def appearance(lucia=None, jason=None, entries=None):
    """PlayerAppearance: both characters' 31 records, their own base looks and optional outfit overrides."""
    def entry(h, over):
        recs = []
        who = 'jason' if h == 0x072b3ff4 else 'lucia'
        own = tuple((int(k, 16), 0x44e21c90) for group in ('face', 'hair', 'body')
                    for k in charlooks.OWN_LOOK[who][group])
        for slot in O.SLOTS:
            defaults = own if slot == 0x3db5f65a else (((0x239be3cc, 0x44e21c90),) if slot == 0x1116fccb else ())
            kits, label, flag = (over or {}).get(slot, (defaults, 0, 0))
            recs.append(outfit_record(slot, kits, label, flag))
        return {'$key': '0x%08x' % h, '$0x05d6ce7c': recs, **EMPTY_REST}
    ents = entries if entries is not None else [entry(0x072b3ff4, jason), entry(0xd058819f, lucia)]
    return synth.code_section(O.SEC, {'$0x32fe6867': ents})

def _outfit_save(lucia=None, jason=None, lucia_owned=(), jason_owned=(), app=None):
    """The container: the inventories, stats (an int64 row too, as copy-edits' money.scan reads that group), the compendium
    (its weapons list, empty: items.apply looks there for the guns it adds) and PlayerAppearance."""
    invs = [inventory('lucia', lucia_owned), inventory('jason', jason_owned)]
    inv_txt = synth.code_section(M.SEC_INV, {guns.K_INVS: invs, '$0x3521b964': 1})
    stats = synth.stats_section([('int32', 'numused', 'adrenaline', 'story000', 4), ('int64', 'spent', 'clothes', 'story000', 5)])
    comp = synth.code_section(compendium.SEC, {compendium.K_LIST: [{compendium.K_TYPE: compendium.T_WEAPONS,
                                                                    compendium.K_NAMES: {'$content': 'int_array'},
                                                                    compendium.K_FLAGS: {'$content': 'int_array'}}]})
    return synth.container([(M.SEC_INV, inv_txt), (M.SEC_STAT, stats), (compendium.SEC, comp),
                            (O.SEC, app if app is not None else appearance(lucia, jason))])


@functools.lru_cache(maxsize=1)
def example_bytes():
    """A deterministic representative example with both characters, outfits, cars, free spots, money and stats."""
    owned = {who: [e['id'] for e in items.SHOWN_ITEMS if e['cat'] in ('tops', 'bottoms', 'shoes') and ('L' if who == 'lucia' else 'J') in e['c']][:6]
             for who in ('lucia', 'jason')}
    base = sections(_outfit_save(lucia_owned=owned['lucia'], jason_owned=owned['jason']))
    cars = sections(_make_garage_save([{'model': 'chavosxs', 'spot': 0, 'key': 0x1001},
                                     {'model': 'comet7', 'spot': 2, 'key': 0x1002}]))
    payload = fl.payload(base[M.SEC_INV], M.SEC_INV)
    inv = payload[guns.K_INVS][0]
    extra = fl.payload(cars[M.SEC_INV], M.SEC_INV)[garage.K_INVS][0]
    vals = lambda c: c.get('$data', []) if isinstance(c, dict) else c
    parents = vals(inv[M.K_PARENTS])
    old_parents = vals(extra[M.K_PARENTS])
    root = vals(inv[M.K_SUBLISTS[3]][M.K_GUID])[0]
    source_root = vals(extra[M.K_MAIN][M.K_GUID])[0]
    def parent_index(guid):
        guid = root if guid == source_root else guid
        if guid not in parents: parents.append(guid)
        return parents.index(guid)
    offset = len(vals(inv[M.K_MAIN][M.K_GUID]))
    for key in garage.MAIN_COLUMNS:
        data = vals(extra[M.K_MAIN][key])[1:]
        if key == M.K_PARENT: data = [parent_index(old_parents[i]) for i in data]
        target = inv[M.K_MAIN][key]
        if isinstance(target, dict): target.setdefault('$data', []).extend(data)
        else: target.extend(data)
    inv[garage.K_VEH] = copy.deepcopy(extra[garage.K_VEH])
    for i, index in enumerate(vals(inv[garage.K_VEH][M.K_PARENT])):
        inv[garage.K_VEH][M.K_PARENT]['$data'][i] = parent_index(old_parents[index])
    main_count = len(vals(inv[M.K_MAIN][M.K_GUID]))
    vehicle_count = len(vals(inv[garage.K_VEH][M.K_GUID]))
    entries = [e for e in vals(inv[M.K_ITEMS]) if e & 15 != 1]
    entries += [(i << 4) | 1 for i in range(main_count)] + [(i << 4) | 2 for i in range(vehicle_count)]
    inv[M.K_ITEMS]['$data'] = entries
    # Synthetic bank boxes and cash. The normal money reader supplies the page's ordinary money controls.
    next_guid = (HIGH << 32) | 3000
    def add(parent, item, slot, quantity=1):
        nonlocal next_guid
        guid = next_guid; next_guid += 1
        row = {M.K_GUID: guid, M.K_PARENT: parent_index(parent), M.K_ITEM: item, M.K_SLOT: slot, M.K_QTY: quantity, M.K_FLAG: False}
        pos = len(vals(inv[M.K_MAIN][M.K_GUID]))
        for key, value in row.items():
            target = inv[M.K_MAIN][key]
            (target.setdefault('$data', []) if isinstance(target, dict) else target).append(value)
        inv[M.K_ITEMS]['$data'].append((pos << 4) | 1)
        return guid
    bank = add(SP, J('bank_checking'), J('slotid_banks'))
    box = add(bank, M.CHECKING_BOXES[0][0], M.BOX_SLOT)
    add(box, M.MONEY_CAT, M.CHECKING_BOXES[0][1], 12000)
    add(SP, M.MONEY_CAT, M.CASH_SLOT, 500)
    # Make the real stat categories visible, using obviously illustrative values rather than player progress.
    rows = [('int64', 'spent', 'clothes', fl.STORY, 0), ('int32', 'propertiesowned', 0, fl.STORY, 2)]
    seen = set()
    for spec in savedit.FEATURED:
        for owner in spec.owners:
            ident = (str(spec.base), str(spec.qual), owner)
            if ident in seen: continue
            seen.add(ident)
            rows.append(('float' if spec.unit == 'percent' else 'int32', spec.base, spec.qual,
                         [fl.STORY, 'lucia', 'jason'][owner] if isinstance(owner, int) and owner < 3 else owner, 0))
    _reference_context(base)
    import gangs
    for name, *_ in gangs.LOCATIONS:
        owner = gangs._owner(name)
        rows.extend([('bool', 'ganglocationdiscovered', 0, owner, False), ('bool', 'ganglocationcleared', 0, owner, False),
                     ('int32', 'successfulhits', 0, owner, 0), ('int32', 'uniqueitemsfound', 0, owner, 0)])
    base[M.SEC_INV] = code_section(M.SEC_INV, payload)
    base[garage.SEC_VEH] = cars[garage.SEC_VEH]
    stats = fl.payload(stats_section(rows), fl.STATS)
    for key, values in list(stats[GROUP_KEYS['int64']].items()):
        stats[GROUP_KEYS['int64']][key] = {'$content': 'int64_array' if key == '$0x450ce2f0' else 'int_array', '$data': values}
    base[fl.STATS] = code_section(fl.STATS, stats)
    # Keep the new World sections in the synthetic save only. Private previews
    # read their own rows and must show the normal warning if one is missing.
    import newsapp, placed, season
    clock = {v: (2026 if k == 'year' else 12 if k == 'hour' else 1) for k, v in world.K.items()}
    clock[season.K_SEASON], clock[season.K_CYCLE] = season.SEASONS['ch1']
    base[world.SIMPLE] = code_section(world.SIMPLE, clock)
    article = {newsapp.K_ID: {'$data': '0x00000001'}, newsapp.K_FLAGS: 0}
    for sec, fields in ((newsapp.SEC, {newsapp.K_ARTICLES: [article]}),
                        (placed.SEC, {'$0xd18d6ae9': [], placed.LIST[-1]: [json.loads(placed.ZERO)]})):
        script = {world.SCRIPT: {fl.key(sec): {'$0x45a134ec': fields}}}
        base[sec] = json.dumps(script, separators=(',', ':')).encode()
    model = fl.joaat('player_lucia')
    pos = {'$x': -3170.608154, '$y': -6655.684082, '$z': 3.280289}
    base[teleport.PED] = code_section(teleport.PED, {'$0x4e97df33': model, '$0x0c928991': pos, world.HEALTH: 100.0, '$0x2b1468f0': True, '$0x0834e1d0': 155.0})
    base[teleport.SPAWN] = json.dumps({world.SCRIPT: {fl.key(teleport.SPAWN): {'$0x45a134ec': {'$0xdee94c27': {'$0xebeb1c7f': 1795601973, '$0x2118c848': pos, '$0x72f469e2': model, '$0xf9c3b122': 0, '$0x353ff1e9': 0, '$0xebc4f380': 0.0, '$0x98775f68': 1568021826, '$0x6bc7b5af': False, '$0x5e5ae6ce': 1795510198}, '$0x9e1e8a1b': [{'$0x5f0b1a1e': 0, '$0x0d9b8d5c': 0}]}}}}, separators=(',', ':')).encode()
    base[0x5399d3f4] = code_section(0x5399d3f4, {})
    base[M.SEC_LEDGER] = json.dumps({world.SCRIPT: {fl.key(M.SEC_LEDGER): {'$0x45a134ec': {}}}}, separators=(',', ':')).encode()
    built = container(list(base.items()))
    end = max(start + size for _, _, _, start, size in struct.iter_unpack('<IIIII', built[16:16 + 20 * len(base)]))
    built = built[:end] + b']\r\n}'
    return built + bytes((-len(built)) % 16)

@functools.lru_cache(maxsize=1)
def example_slot():
    return _slot(example_bytes(), FILE, 'SARC0001', 'Example save')


def _slot(b, file, inner, subtitle):
    info = money.scan(b)
    return {'file': file, 'inner': inner, 'subtitle': subtitle, 'revision': '',
            'items': [{k: v for k, v in i.items() if k != 'type'} for i in info['items']],
            'ledger': info['ledger'], 'ammo': savedit.ammo(savedit.section(b, money.SEC_INV)),
            'size': len(b), 'sizeLimit': None, 'savedAt': None, 'modified': False, 'changes': [],
            'applied': None, '_example_bytes': b}


@functools.lru_cache(maxsize=1)
def _private_slot(app, root):
    """Pin one validated copy for the engine lifetime, separate from the example cache."""
    try:
        folder = os.open(root / 'private-preview.noindex', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            fd = os.open('SARC0002', os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder)
        finally:
            os.close(folder)
        with os.fdopen(fd, 'rb') as f:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > app.MAX_RECOVERY:
                return None
            b = f.read(app.MAX_RECOVERY + 1)
        app.validate_recovery(b)
        return _slot(b, '__editor_example__SARC0002', 'SARC0002', 'Dev Test Save')
    except Exception:
        # Optional local data is absent or unreadable. Never expose a private path or parsing details.
        return None


def response(app, path, query, *, private_root=None):
    private = _private_slot(app, private_root) if private_root is not None else None
    slot = private or example_slot()
    b = slot['_example_bytes']
    if path == 'state':
        # Match the app.js cache key in packaged builds. The example has no persistent reload guard.
        version = app.UPDATER.version
        return {'version': version, 'hasSession': True, 'session': 'editor-example', 'draftSession': 'editor-example',
                'localEdit': True, 'selectionId': 'editor-example', 'console': None, 'paired': False,
                'slots': [{k: v for k, v in slot.items() if not k.startswith('_')}], 'skipped': [], 'users': [],
                'readyToUpload': False, 'platform': {'source': 'ps5'}, 'job': {'id': 0, 'kind': None, 'status': 'idle', 'progress': None},
                'xboxCloud': {'supported': False}, 'update': {'state': 'idle', 'current': version}, 'editorExample': True, 'privatePreview': private is not None}
    if path == 'slot': return app.slot_detail(slot)
    if path == 'items': return app.slot_items(slot)
    if path == 'garage': return json.loads(app.slot_garage(slot))
    if path == 'stats': return json.loads(app.slot_stats(slot))
    if path == 'world':
        import player, levels, growth, fog, radio, phonecontacts, newsapp, season, placed
        out = world.read(b)
        out['errors'] = {}
        mods = (('player', player), ('levels', levels), ('growth', growth), ('fog', fog), ('radio', radio), ('contacts', phonecontacts),
                ('news', newsapp), ('season', season), ('builder', placed))
        if savedit.TELEPORT: mods += (('teleport', teleport),)
        for key, module in mods:
            try: out[key] = module.read(b)
            except Exception as e: out[key], out['errors'][key] = None, repr(e)[:200]
        return out
    if path == 'completion':
        out, errors = {}, {}
        for key, reader in app.completion_readers(b, out, ps5=True):
            try: out[key] = reader()
            except Exception as e: out[key], errors[key] = None, repr(e)[:200]
        out['errors'] = errors
        return out
    if path == 'completion/reapply': return {'lines': {}}
    if path == 'missions':
        import missions
        return missions.read(b)
    if path == 'trophies':
        import trophydata
        return trophydata.read(b)
    if path == 'outfit-editor':
        import outfiteditor
        return outfiteditor.read(b)
    if path == 'mymods/char':
        import mmchar
        out = mmchar.read(b)
        if (query.get('cat') or [''])[0]:
            out['catalogue'] = mmchar.catalogue()
        return out
    if path == 'story-hair':
        import storyhair
        return storyhair.read(b)
    if path == 'tattoos':
        import tattoos
        return tattoos.read(b)
    if path == 'savedata':
        import savebrowse
        if not query.get('section'): return {'sections': savebrowse.sections(b)}
        return savebrowse.node(b, int(query['section'][0], 16), json.loads(query.get('path', ['[]'])[0]),
                               max(0, int(query.get('offset', ['0'])[0])), 200)
    if path == 'outfit-art':
        # Bundled images only: never inspect the user's screenshots or data directory.
        return app.outfit_art_manifest(bundled_only=True)
    if path == 'drafts': return {'drafts': {}}
    raise KeyError(path)


import collectibles2 as K
def _collectible_tables(unique=None, infinite=None):
    """The two tables with every key the module reads; unique/infinite: {key: entry tuple} to set."""
    u = (K.HOOPS + list(K.FLAMINGOS.values()) + K.AHOL + list(K.MAGAZINES.values()) + list(K.MAGAZINE_UNNAMED.values()) +
         list(K.BOOKSWAPS.values()) + list(K.WATCHES.values()) + list(K.MAGSTYLES.values()) + list(K.WYMAN.values()) +
         K.SCAN146 + list(K.KENTON_TREASURES) + list(K.WYMAN_SHELLS_ALL))
    u += [0x10000000 + i for i in range(K.N_ENTRIES['U'] - len(u))]
    i = K.CARDS + K.DOUBLOONS_OCIO + K.GOLD_DOUBLOONS + K.INF303
    i += [K.INF303[268]] * (K.N_ENTRIES['I'] - len(i))           # the game lists one key twice
    ue = [(unique or {}).get(k, (0, 0)) for k in u]
    ie = [(infinite or {}).get(k, (0, 0, 0, 0)) for k in i]

    def col(kind, vals):
        return {'$content': kind, '$data': vals}
    return {K.K_U: {K.K_KEYS: col('int_array', u), K.K_TIME: col('int64_array', [e[0] for e in ue]),
                    K.K_FLAGS: col('char_array', [e[1] for e in ue])},
            K.K_I: {K.K_KEYS: col('int_array', i), K.K_TIME: col('int64_array', [e[0] for e in ie]),
                    K.K_FLAGS: col('char_array', [e[1] for e in ie]), K.K_COUNT: col('int_array', [e[2] for e in ie]),
                    K.K_TURNED: col('int_array', [e[3] for e in ie])}}


def _reference_context(base):
    import discovery, challenges, tasks, gangs, socialposts, sidemissions
    base[challenges.SEC] = code_section(challenges.SEC, {challenges.K_SETS: []})
    disc = {discovery.K_DISCOVERED: [], discovery.K_RECORDS: [], gangs.K_FLAGSTATE: []}
    base[discovery.SEC] = code_section(discovery.SEC, disc)
    base[gangs.SEC_ENTERPRISES] = code_section(gangs.SEC_ENTERPRISES, {gangs.K_DATA: [], gangs.K_GANGS: []})
    script = lambda sec, payload: json.dumps({world.SCRIPT: {fl.key(sec): {'$0x45a134ec': payload}}}, separators=(',', ':')).encode()
    base[tasks.SEC_COMPLETION] = script(tasks.SEC_COMPLETION, {tasks.K_RECORDS: []})
    base[tasks.SEC_AMBIENT] = script(tasks.SEC_AMBIENT, {tasks.K_AO: []})
    base[socialposts.SEC] = script(socialposts.SEC, {'$0x480afae2': [], '$0x009680f7': {'$0xbd63ec24': 0}})
    base[K.SEC] = code_section(K.SEC, _collectible_tables())
    import fog
    base[fog.SEC] = code_section(fog.SEC, {fog.K_VERSION: fog.VERSION, fog.K_LIST: []})
    from editor_example_context import CONTEXT
    def merge(a, z):
        if isinstance(a, dict) and isinstance(z, dict):
            return {k: merge(a[k], z[k]) if k in a and k in z else (z[k] if k in z else a[k]) for k in dict.fromkeys([*a, *z])}
        return z
    for sec, payload in CONTEXT.items():
        h = int(sec, 16)
        if h == M.SEC_INV: continue
        base[h] = json.dumps(merge(json.loads(base[h]), payload) if h in base else payload, separators=(',', ':')).encode()
