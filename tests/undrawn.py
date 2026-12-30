# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""For the tests that compare a look's write with and without other edits: the save without the entries outfitdrawing.py
(1.70.0) adds for the clothes worn and in saved outfits, which depend on those outfits and not on the look."""
import charlooks as L
import featurelib as fl
import outfitdrawing


def undrawn(b):
    for who in L.WHO:
        s = fl.Save(b)
        t = s.text(L.LOOKS)
        st = L.worn_state(t, who)
        if not st['cache']:
            continue
        span, got = st['cache']
        out = [L.EMPTY_ENTRY if i < L.CACHE_N and outfitdrawing.garment(k) and e == L.CUSTOM_CACHE[k] else e
               for i, e in enumerate(got) for k in [L._kitid(e)]]
        if out != got:
            s.set_text(L.LOOKS, bytes(t[:span[0]]) + b'[' + b','.join(out) + b']' + bytes(t[span[1]:]))
            b = s.build()
    return b
