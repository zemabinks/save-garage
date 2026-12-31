// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
'use strict';
// Where the game's people are from (1.70.0, npcplaces). The lists of looks (NPC swap, Character looks, the new
// Wardrobe's Play as another character) had two groups for 1,500 people: story characters and "Other people", so a
// strip club dancer had to be guessed from her model name. Each look now has one place, from the words of its name and
// of the game's model name, with the club, gang and shop names the game uses. The places are the lists' headings and
// their filter, and a place's own words find its people in a search ("stripper", "cop").
// Runs in the page (window.SGNpcPlaces, read by ui/app.js and ui/wardrobe/index.js) and in Node
// (tests/test_npcplaces_170.py).
(() => {
  // [key, label, words a search finds the whole place by (whole words only: "bar" is a part of too many names)], in the
  // lists' order
  const PLACES = [
    ['story', 'Story characters', 'story'],
    ['strip', 'Strip clubs', 'strip stripper strippers dancer dancers stripclub'],
    ['night', 'Nightclubs and bars', 'club nightclub party nightlife'],
    ['gangs', 'Gangs and criminals', 'gang gangs gangster criminal criminals cartel'],
    ['police', 'Police, security and rescue', 'police cop cops sheriff army soldier medic'],
    ['beach', 'Beach and swimwear', 'beach bikini swimwear naked nude'],
    ['tourist', 'Tourists', 'tourists'],
    ['city', 'City locals', 'city locals'],
    ['rural', 'Countryside and trailer parks', 'countryside farm farmer redneck'],
    ['sport', 'Sport and outdoors', 'sport sports outdoors'],
    ['ink', 'Tattoo studios and salons', 'tattooist parlour hairdresser salon salons'],
    ['food', 'Restaurants and cafés', 'restaurant cafe waiter waitress food'],
    ['shops', 'Shops and banks', 'shop shops store cashier'],
    ['leisure', 'Hotels, yachts and attractions', 'hotel hotels yacht attractions'],
    ['work', 'Drivers and other jobs', 'job jobs driver drivers worker workers'],
  ];
  const KEYS = new Set(PLACES.map(p => p[0]));
  // the first rule that fits wins: a place of work before what its people wear ("Restaurant Staff Beach Club" is a
  // restaurant), a gang before its guards, a club before its bar
  const RULES = [
    ['strip', /\bstrip ?club|\bstripper|dancer ?nine1nine|\bnine1nine\b|bartendernine1nine|\bjoh\b|^delights (bartender|bouncer|dj)\b|^(lance|lucky|mario|chip) the dancer\b|08b175ef516db719/],
    ['night', /\bbar dancer\b/],
    ['story', /\bcs [a-z]|\bplayer story/],
    ['police', /\bpolice|\btactical|\bswat\b|\bcoast ?guard|\bnavy\b|\bsecurity\b|\bprison guard|\bguard prison|\bdirty ?cops?\b|\branger\b|\bemt\b|\bfire ?fighter|\bmutandis agents|\bmedical staff/],
    ['gangs', /\bg [fm] [my] |\bsan4san|\bm7 ?mara|\bkingfishers|\bguardia\b|\bpolillanegra|\bkoltandassoc|\bfinalchapter|\bcmp\b|\bcartel\b|\bmafia\b|\bptt young|\bcriminal\b|\bprisoner\b|\bfap\b|\bcashcity\b|\bfro (barbw|cigar|exotc|gasme)/],
    ['ink', /\btattoo|\bbarber\b|\bsalon|unisex ?salon|\bcrosstown ?cutz|\bclip ?fade|\boomph\b|\bgabriel ?wexler|\bspa ?staff/],
    ['food', /\bburgershot|\bbarista|\bdeli (cafe|staff)|\bfast food|\bwaffles|\bkitchen ?staff|\bwait(ing )?staff|\bwaiting|\brestaurant|\btaco|\bpollodiablo|\bhome slice|\bfood truck|\bmilk king|\bconcession|\bwinery|\bpeewees|\bchaceys|\balderney joes/],
    ['shops', /\bshopkeeper|\bshop (liquor|electronic)|\bgen ?shopkeeper|\bpawnshop|\bclothing ?sho|\bjewelry|\bammu ?nation|\bbank ?teller|\bgas station|\bcarr? ?(r?ental)|\bart buyer/],
    ['leisure', /\bhotel|\bcountry club staff|\bhousekeeper|\byacht (staff|crew|captain)|\bmarina|\battractions? ?staff|\boceanarium|\bgym staff|\bart museum|\bgolfer caddy|\bequestrian|\bspeedway staff|\bshooting (lodge staff|range)|\bvalet\b|\bbarnacle beauties|\bflight school/],
    ['night', /nightlife|\bparty guest\b|\bnight ?club|\bclub (dj|gay)|\bdj\b|\bbouncer|\bbar ?(staff|hipster)|\bbartender|\braver\b|\bpromoter|\bdisco/],
    ['rural', /\bmud ?park/],
    ['beach', /\bbeach|\bswim|\bnud(e|ist)\b|\bscuba|\bwatersports|\bsurf\b|\bboat ?(pop|owner)|\byachtwear/],
    ['tourist', /\btourist|\bsnowbird/],
    ['sport', /\bactivewear|\bbasketball|\bcyclist|\bgolfer|\bhiker|\bmotocross|\bmotorcycle|\bbiker|\bskatewear|\bfitness|\bhunters?\b|\bspeedway crowd|\braceway|\bsports?\b|\bfishing|\bpilot hobby/],
    ['rural', /\brural|redneck|\btrailer ?park|\bswamp|\bgladesmen|\btowners|\branch(er)?\b|\bcamper|\bfarm ?worker|\bpatriots/],
    ['work', /\bs [fmx] [a-z] |\bdriver|\bworker|\buniform\b|\bstaff\b|\bcorporate formal/],
  ];
  const text = p => ` ${p?.name || ''} ${/^(0x)?[0-9a-f]{8}$/i.test(p?.model || '') ? '' : p?.model || ''}`.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ');
  const seen = new Map();
  // a look's place: its key in PLACES. The cast is "Story characters", but for the clubs' own staff and dancers
  function of(p) {
    const k = `${p?.kind || 'cast'}|${p?.fullBody ? 1 : 0}|${p?.name}|${p?.model}`;
    let r = seen.get(k);
    if (r) return r;
    const t = text(p), cast = (p?.kind || 'cast') !== 'people' && !p?.fullBody;
    r = RULES.find(([key, re]) => (!cast || key === 'strip') && re.test(t.trim()))?.[0] || (cast ? 'story' : 'city');
    if (seen.size < 5000) seen.set(k, r);
    return r;
  }
  const label = k => PLACES.find(p => p[0] === k)?.[1] || '';
  const WORDS = new Map(PLACES.map(p => [p[0], new Set(p[2].split(' '))]));
  // the game's older people (its model names mark the age: "a_m_o_", shown as "(M, old)"), a filter of their own and
  // words a search finds them by (Discord, jankam, 28 December 2026: "any old man npc models?")
  const old = p => /, old\)/.test(p?.name || '');
  const OLD_WORDS = new Set('older elderly senior seniors retired grandpa grandma grandfather grandmother granny'.split(' '));
  // whether a typed word (lowercase, no accents) means this look's place, or its age
  const hit = (p, w) => !!WORDS.get(of(p))?.has(w) || (OLD_WORDS.has(w) && old(p));
  const rank = k => { const i = PLACES.findIndex(p => p[0] === k); return i < 0 ? PLACES.length : i; };
  // the places a list of looks has, in order: [key, label, how many]
  function counts(list) {
    const n = new Map();
    for (const p of list) n.set(of(p), (n.get(of(p)) || 0) + 1);
    return PLACES.filter(([k]) => n.has(k)).map(([k, l]) => [k, l, n.get(k)]);
  }
  const api = {PLACES, KEYS, of, label, hit, old, rank, counts};
  if (typeof window !== 'undefined') window.SGNpcPlaces = api;
  else globalThis.SGNpcPlaces = api;
})();
