# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""Experimental "Missed events": re-offer a missed, time-limited social-media side activity by marking its
announcement post read in SocialMediaPostSaveData (Save Garage feature module, shown in the Completion tab). Story mode
only. GitHub issue #29, reported by eversi1ver, who read the method on a GTA forum post.

THE ONE EVENT (so far): the Chapter 3 "1010 x Grotti Collab". It starts from the Snapmatic post "NEW 1010xGROTTI
COLLAB" by @iamawake1010 (account ed8520c2): photograph five murals around Vice City, enter code 1010 at the keypad
garage behind Slator Towing, and win a one-off '95 Grotti Cheetah and its garage. It is a Chapter-3 activity that
normally can no longer be started once Chapter 4 begins.

WHERE IT LIVES (ScriptSaveBlock 24d043f2 / ScriptSocialMedia 557e6aef / 45a134ec)
  SocialMediaPostSaveData (480afae2) is a fixed table of 2,176 slots, each {PostId 08a36043, PostStateFlags 56350faf}.
  The collab post 0x5f5eeb7e sits in slot 89 (the forum method's "entry No. 89") from the first Chapter 3 save on, with
  flags 0, and stays there unchanged in every later save we have, Chapter 4 and the ending included (22 game-written
  saves checked; research dev_scratch/issue29_1010_research.md). Earlier saves hold an empty slot (PostId 0x00000000):
  the post is not registered yet, so there is nothing to re-offer.

WHAT IT WRITES (that one slot's PostStateFlags, nothing else)
  PostStateFlags is two 16-bit halves: Lucia in the low half, Jason in the high half (bit n and bit n+16 are the same
  thing for the other character). Bit 0/16 is "seen/read", bit 1/17 is "delivered to that character's feed".
    * mode 'read'      -> 1       (0x1): Lucia's "seen" bit, exactly the forum method (slot 89 flags 0 -> 1). Default.
    * mode 'delivered' -> 131075  (0x20003): delivered to both characters and read by Lucia, the state the game itself
                                   writes once a delivered post has been opened (seen 107 times across game-written
                                   saves, against 370 for value 1 and 1,069 for the delivered-only 0x20002).
  The mode's bits are added to what the slot holds (OR), so a bit the game wrote is never cleared: from 0, the value
  every unopened collab post in our saves has, that is exactly 1 or 131075; a post the game delivered but nobody
  opened (0x20002) becomes 0x20003. Only the chosen slot's PostStateFlags integer is replaced in place; the post ID,
  every other slot and every byte of the section outside that integer are left exactly as the game wrote them.
  Applying the same choice twice changes nothing (a slot that already has the mode's bits is left alone).

WHEN IT IS OFFERED (read()'s 'state' and 'canReoffer')
  * 'not_reached': the post isn't registered yet (before Chapter 3): nothing to re-offer.
  * 'missed': registered, never opened by either character (no bit 0/16), and the save has flowchapter3complete:
    the window is over. This is the PS5-tested case (#68). Re-offerable.
  * 'unopened': registered and never opened, but still in Chapter 3 (or the chapter can't be read): the post has not
    reached the feed yet. Re-offerable too: it is the forum method's original case (eversi1ver, Chapter 3).
  * 'opened': a character has seen the post (the game's own value, or ours): it is not offered again.
  * 'done': the closing post 7ee3eb93 "The 1010xGROTTI competition is now closed and a winner has been chosen!" is
    registered (slot 95). Seen in a Chapter 3 save from another player who played the collab: slot 89 flags 21, the
    five clue posts in slots 90-94 (162fd921, e44a767b, 60116e03, 3cfda7dc, 87cfbd83) and the closing post in 95.

THE OTHER MISSABLES (1.49.0, detect only; No Paws Clause re-offer since 1.50.0, experimental)
  read() also lists the other missable events whose state a save can show, so a player sees what this save missed.
  Bad Driver! can't be brought back: we don't know which record would re-arm it, so apply() refuses it
  ('not_reofferable'). Each is graded from game-written saves (owner's playthroughs A and B, and saves from five other
  players; research in the missables-149 and events-research notes):
    * No Paws Clause (the "furry" event; the game's own name, text 4e808b50 = joaat('ie_polcc')). A night-time random
      encounter from Chapter 3 on: police corner Chase, a man in a fox costume, on Miramar Drive in Crosstown; give
      him a ride, lose the cops and take him to the Furverts' hideout on Starfish Island. Reward: the Furry DW-9 or
      $12,500, and the hideout. It is lost when the police kill Chase. 'missed' is any of (the first that matches is the
      evidence):
        - the news article ed837404 "Vice City police release furry from its miserable life" (ScriptNewsApp
          94038a79, NewsArticleSaveData fd98f03c, ArticleId 4e58752b);
        - ScriptFlow's "killed" node ed699cde, or 5b2a230b (all three died);
        - the encounter's own cooldown that never ends (THE LOCK), in a save with no sign that Chase was rescued.
      'done' (Chase survived) is ScriptFlow's "rescued" node d263d73e, or, in a save with none of the first two signs, the
      post 43eb0f17 "AWOOO AWOOO! Isn't it funny cops hate furries..." (the furry account's slot 1707; slots 1703-1706
      hold its four earlier posts from the game's start): it is in saves that rescued him and in killed ones, and in none
      that never met him. Then 'open' from Chapter 3, 'not_reached' before. The Furry DW-9 (item and unlock 879291fc)
      decides nothing: the rescued save has it at unlock 15, but so does a never-met save another editor touched, and two
      killed saves own it.
      NOT SIGNS (1.70.0, magvlas, GitHub #862): GlobalPersistentIntData 222ce3c0 and the bools 170620f5, 2831d744,
      2cd19999 and aa20df6a of ScriptContentPersistent belong to other things in the story. Up to 1.69.1 222ce3c0 alone
      read 'done' and the four bools read 'missed'. In 114 different saves here, 222ce3c0 is in 14 that never met Chase
      (no cooldown, no node, no tag, no post, the waiting node still active) and the four bools are in one more of that
      kind, in 6 rescued saves and only in some of the killed ones.
      'done' too, before that aftermath is written, when ActiveContentTags holds both the "over" tag 289f15b1 and the
      rescue-only tag 0308b043 (see WHAT MARKS IT OVER): up to 1.59.x such a save read 'open', "can still turn up",
      though Chase was already rescued (GitHub #373, thanks almarar10 for the report and the shape). The "over" tag
      alone stays 'open': a kill writes it too, and a killed save without its aftermath shows no other sign yet.
      The article 91a0570c "Young people fear the future not the
      furries" is NOT a sign of anything: it was read as a success marker up to 1.49.0, but it is generic late-game
      news (a save where Chase was killed has it too), so 1.49.0 called that killed save "probably done". Missed is
      now checked first and 91a0570c is not read at all.
      WHAT MARKS IT OVER (dewrano's capture series, PS5, 6 Dec 2026: manual saves before the encounter, while it
      runs, rescued, and, from a reload of the "before" save, running again and killed). The moment it ends, both
      outcomes write the same three things, and nothing in ScriptContentPersistent:
        - ContentTags ActiveContentTags gets the tag 289f15b1 (the rescue adds 0308b043 too);
        - ScriptFlow (d9851844 / 45a134ec / b1c573d9) done list e528edb8 gets the node 7393ef18, plus ed699cde when
          Chase is killed (d263d73e when he is rescued);
        - ScriptFlow's active list aabfe8db loses the node a3cc9723 {fd24cf9c 1, 7c27f103 0}, there in every Chapter
          3+ save that never met Chase (it waits for the encounter), and gains short-lived nodes whose timers run in
          ScriptCachedTimer (f8a16809 both, f3ec076f and 4b5f36ad killed, c68c257c and 05d7f1a2 rescued). Those
          timers are gone in every later save: they are the delay before the aftermath.
      The article and post 43eb0f17 are that aftermath, written later (neither is in the captures). Checked on every save
      we have: the tag and 7393ef18 + ed699cde are in all 53 killed saves (4 players), 7393ef18 + d263d73e and both tags
      in the rescued one, none of them in any save that never met Chase. An owner save from Chapter 3 right after a kill
      has exactly the capture's killed shape, timers included. The noise baseline (the capture's two "running" saves,
      from one "before" save) differs in none of them. 1.50.0's re-offer left all three in place, which fits dewrano's PS5
      test where the encounter never came back.
      THE LOCK (1.70.0; magvlas, GitHub #862). The game knows the encounter as policechopperhunt (its joaat is 8833c1bc).
      When it ends, Cooldowns (749dffa7, see encounters.py) keeps records of that family: two or three rows in
      FamilyCooldowns, two of them with an ExpireTimes that never ends, and Attract 1, Engage 1, Exhaust 1 in
      FamilyEngagement. That is why clearing the markers alone never brought Chase back (dewrano; DeathyC1398, #862).
      magvlas took the rows out, set the counters to 1, 0, 0, cleared the tag and the two nodes, left the waiting node
      active, and played the whole encounter to the end. In 114 different saves here: all 34 killed and all 12 rescued
      ones have rows that never end, and so do 27 copies of one save with no other sign of what became of him; in the
      two saves made while the encounter runs they are on a running time with the counters 1, 0, 0; none in the saves
      that never met Chase (no counters, or n, 0, 0).
      RE-OFFER (experimental; 1.52.0, the lock since 1.70.0): only on a 'missed' save, put back what the save held before
      Chase was met, where it differs: take the family's rows out of FamilyCooldowns and set its counters to 1, 0, 0,
      take the tag 289f15b1 out of ActiveContentTags and the nodes 7393ef18 and ed699cde out of ScriptFlow's done list,
      and put a3cc9723 back in its active list (at its sorted place, written as the game writes it), nothing else (the
      article, the post, 222ce3c0, the bools, 0308b043, the timers and the inventory stay). A save re-offered by an older
      version still has the lock, so it can be re-offered once more. The change works when made by hand (magvlas);
      this module's own write hasn't been tested on a console, and nobody knows whether the reward is given again.
      See NP_FAMILY, NP_TAG, NP_FLOW_DONE, NP_FLOW_WAIT, _nopaws_plan() and _apply_nopaws().
    * Bad Driver! (completion record 0aabbf63). A Chapter 4 task: find Felipe at the bar in Millport before Power
      Play. Done = the record is in ScriptGameCompletion; missed = no record once flowchapter4complete is set (a 100%
      save from another player has every other side task and not this one). Re-offering it would mean re-opening a
      chapter-bound mission flow: not offered.
  The chapter comes from ContentTags 8496351d (ActiveContentTags 87fcfc4b, TagId 964561c1): flowchapterN while in
  chapter N, flowchapterNcomplete after it (named in the issue #29 research). A save without the tags reads as
  'chapter unknown', and every state that needs it is 'unknown' then.
    * Vanessa's Growler (1.70.0, GitHub #531): the keypad at the Del Rio Boulevard Garage, read and re-offered by
      growlerkeypad.py (experimental).
  Not covered, because nothing in our saves records them (no id, post or article found): Race Against Yago (Chapter
  3 hourglass race), "This Is a Free Call From..." (Chapter 4 hourglass pickup), Shirley's rum and scooter
  (Chapter 1), Vicki's private dance (Chapter 2) and the balcony meditation (Chapter 1, a "done" stat per spot only).

RISK: tested in game. A user confirmed the edit re-opens the activity on a save already past the story (Chapter 4 or
later), where it normally can no longer be started; the forum method was reported on a Chapter 3 save (eversi1ver's
play-through). sk666 then played the re-offered task to the end on a PS5 and got the car and the garage (issue #68). Card gta-main-11, issues #29 and #68. Credit: eversi1ver and the GTA forum post whose author described
the "entry 89, 0 -> 1" method, and Kumima who wrote the steps up in issue #68.
No Paws Clause's re-offer (1.50.0) was experimental and NOT tested on a PS5: it removed the five keys only.
WITHDRAWN in 1.52.0's first build: tested on a PS5 by dewrano (Discord, 6 Dec 2026): with the five keys removed, the
encounter didn't come back over about ten in-game nights.
BACK in 1.52.0 (experimental, NOT tested on a PS5 yet): dewrano's capture series found the markers the five keys
missed (WHAT MARKS IT OVER), and the re-offer now clears them too. Credit: dewrano, for the PS5 test and the captures.
That didn't bring him back either (DeathyC1398 on a PS5 with 1.67.0, #862).
1.70.0: the missing piece is the encounter's own cooldown (THE LOCK). Credit: magvlas, who found it and tested it.
"""
import featurelib as fl
import encounters
import growlerkeypad

FEATURE = 'missedEvents'
SEC = 0x557e6aef                                  # ScriptSocialMedia
SCRIPT = '$0x24d043f2'                            # ScriptSaveBlock wrapper
INNER = '$0x45a134ec'
K_POSTS = '$0x480afae2'                           # SocialMediaPostSaveData: the fixed post table
K_POSTID = '$0x08a36043'                          # PostId, written as {"$data":"0x........"}
K_PFLAGS = '$0x56350faf'                          # PostStateFlags, a plain integer

# mode -> the PostStateFlags value it writes (see the module docstring). 'read' is the forum method; 'delivered' is a
# game-written "delivered to both and read" value offered as a fallback.
MODES = {'read': 1, 'delivered': 131075}
DEFAULT_MODE = 'read'

# The missed events this can re-offer. Each: its announcement post, the fixed slot it sits in (the forum method's
# "entry N"), the social account that posts it, and text for the UI. Only the 1010 collab for now.
EVENTS = [
    {'key': 'collab1010', 'post': 0x5f5eeb7e, 'slot': 89, 'account': 0xed8520c2,
     'name': '1010 x Grotti Collab', 'chapter': 3, 'status': 'tested', 'donePost': 0x7ee3eb93},
]
BY_KEY = {e['key']: e for e in EVENTS}
SEEN = 0x10001                                    # bit 0 (Lucia) / 16 (Jason): the post has been opened

# The other missables (see THE OTHER MISSABLES). 'missed' / 'done': the evidence that marks it in a save, in the order
# it is checked (missed first), as (kind, id): 'article' = a ScriptNewsApp ArticleId, 'post' = a social PostId anywhere
# in the table, 'record' = a ScriptGameCompletion content id, 'cooldown' = an encounter family whose cooldown never ends,
# 'tags' = a set of ContentTags ids that must all be in ActiveContentTags. 'closed' = the
# chapter after which no record means missed.
# 'doneGrade' says how sure the 'done' reading is. 'reoffer': the event can be re-offered (_nopaws_plan).
NOPAWS_REOFFER = True                            # back in 1.52.0 (experimental): it now also clears the "over" markers
NP_FAMILY = 0x8833c1bc                            # Cooldowns: joaat('policechopperhunt'), the encounter's own records (#862)
# The encounter's own "over" markers (dewrano's capture series, 6 Dec 2026; see THE OTHER MISSABLES): written the moment
# it ends, rescued or killed, and the re-offer takes them back to what the save held before Chase was met.
NP_TAG = 0x289f15b1                               # ContentTags: the encounter is over (both outcomes)
NP_RESCUED_TAG = 0x0308b043                       # ContentTags: Chase was rescued (read only, never written)
NP_FLOW_DONE = [0x7393ef18, 0xed699cde]           # ScriptFlow done list: the encounter's node, its "killed" node
NP_FLOW_RESCUED = 0xd263d73e                      # ScriptFlow done list: its "rescued" node (read only, never written)
NP_FLOW_KILLED = 0xed699cde
NP_FLOW_TRIO = 0x5b2a230b                         # ... all three died on the way (StackTheFennec, GitHub #525; read only)
NP_FLOW_WAIT = 0xa3cc9723                         # ScriptFlow active list: the node waiting for the encounter
NP_FLOW_WAIT_ROW = b'{"$0xe30a73b2":%d,"$0xfd24cf9c":1,"$0x7c27f103":0}' % (NP_FLOW_WAIT - (1 << 32))   # as the game writes it
MISSABLES = [
    {'key': 'noPawsClause', 'name': 'No Paws Clause', 'chapter': 3, 'kind': 'encounter', 'label': 0x4e808b50,
     # 1.70.0: the rescued node first: a save re-offered and then finished keeps the article. The killed node stands in
     # the save before the article does
     'sure': [('flow', NP_FLOW_RESCUED)],
     'missed': [('article', 0xed837404), ('flow', NP_FLOW_KILLED), ('flow', NP_FLOW_TRIO)],
     'done': [('post', 0x43eb0f17),                                                     # met Chase, not killed
              ('tags', (NP_TAG, NP_RESCUED_TAG))], 'doneGrade': 'confirmed',             # rescued, no aftermath yet (#373)
     'over': [('cooldown', NP_FAMILY)],               # its cooldown never ends and nothing says he was rescued
     'reoffer': 'experimental'},
    {'key': 'badDriver', 'name': 'Bad Driver!', 'chapter': 4, 'kind': 'task',
     'done': [('record', 0x0aabbf63)], 'closed': 4, 'doneGrade': 'confirmed'},
]
MISSABLE_KEYS = {m['key'] for m in MISSABLES}
REOFFER_MISSABLES = {m['key'] for m in MISSABLES if m.get('reoffer')}

# ---------------------------------------------------------------- other stores read for the states (read only)
SEC_TAGS = 0x8496351d                             # ContentTags (code block)
CODE = '$0x7a47cb05'
K_ACTIVE_TAGS, K_TAG_ID = '$0x87fcfc4b', '$0x964561c1'
SEC_NEWS = 0x94038a79                             # ScriptNewsApp (script block)
K_ARTICLES, K_ARTICLE_ID = '$0xfd98f03c', '$0x4e58752b'
SEC_COMPLETION = 0x5299e475                       # ScriptGameCompletion (script block)
K_RECORDS, K_RECORD_ID = '$0x7ed0c5af', '$0xea0ddfb4'
# flowchapterN / flowchapterNcomplete, by joaat (issue #29 research: present exactly during / after each chapter)
CHAPTER_TAGS = {0x01612dbb: 1, 0x63f7f2eb: 2, 0x35c1167e: 3, 0x47b03a5c: 4, 0x98175b29: 5}
CHAPTER_DONE_TAGS = {0xb09393b7: 1, 0xb3156907: 2, 0xcc9b51b9: 3, 0x009dfbed: 4}
SEC_FLOW = 0xd9851844                             # ScriptFlow (script block)
K_FLOW = '$0xb1c573d9'
K_FLOW_ACTIVE, K_FLOW_DONE = '$0xaabfe8db', '$0xe528edb8'   # active nodes {id, fd24cf9c, 7c27f103}; done nodes {id}
K_FLOW_ID = '$0xe30a73b2'                         # a signed 32-bit int; both lists are sorted by it


# ---------------------------------------------------------------- reading the post table
def _posts(t):
    """(posts-array start, [(slot start, slot end)]) of SocialMediaPostSaveData."""
    inner_s, _ = fl.walk(t, SCRIPT, fl.key(SEC), INNER)
    posts_s, _ = fl.member(t, inner_s, K_POSTS)
    return posts_s, fl.elements(t, posts_s)


def _fields(t, span):
    """{key: (value start, value end)} of one post slot object."""
    return {k: (vs, ve) for k, vs, ve in fl.members(t, span[0])}


def _post_id(t, span):
    """The PostId of a slot (an int), from {"$data":"0x........"}."""
    vs, ve = _fields(t, span)[K_POSTID]
    ds, de = {k: (a, z) for k, a, z in fl.members(t, vs)}['$data']
    return int(t[ds + 1:de - 1], 16) & fl.M32          # strip the quotes around the hex string


def _flags_span(t, span):
    return _fields(t, span)[K_PFLAGS]


def _find(t, els, post):
    """Index of the slot holding this post id, or None. The fixed slot is checked first (the forum method's entry
    number), then the whole table as a fallback, so it still works if a future save ever reorders the slots."""
    needle = b'"$data":"0x%08x"' % post
    for i, span in enumerate(els):
        if t.find(needle, span[0], span[1]) != -1:
            return i
    return None


def _state(t, els, ev):
    """(index, (flags start, flags end), current flags int) for an event's post, or (None, None, None) when the
    post is not in this save yet."""
    idx = ev['slot']
    if not (0 <= idx < len(els)) or _post_id(t, els[idx]) != ev['post']:
        idx = _find(t, els, ev['post'])
        if idx is None:
            return None, None, None
    fs, fe = _flags_span(t, els[idx])
    return idx, (fs, fe), int(t[fs:fe])


def _id(v):
    """An id written as {"$data":"0x........"} (or a plain int) -> unsigned int, else None."""
    if isinstance(v, dict):
        v = v.get('$data')
        try:
            return int(v, 16) & fl.M32
        except (TypeError, ValueError):
            return None
    return v & fl.M32 if isinstance(v, int) and not isinstance(v, bool) else None


def _section_doc(save, sec, wrapper):
    """Parsed payload of a section, or None when the save has no such section or another layout."""
    import json
    try:
        d = json.loads(save.text(sec))
        if wrapper == 'code':
            return d[CODE][fl.key(sec)]
        return d[SCRIPT][fl.key(sec)][INNER]
    except (fl.money.SaveError, ValueError, KeyError, TypeError, IndexError, AttributeError):
        return None       # no such section (money.SaveError covers FeatureError too) or another layout


def chapter(save):
    """(chapter in progress or None, highest chapter completed) from the save's content tags, or None when the save
    has no readable ContentTags (then every chapter-bound state is 'unknown')."""
    d = _section_doc(save, SEC_TAGS, 'code')
    if not isinstance(d, dict) or not isinstance(d.get(K_ACTIVE_TAGS), list):
        return None
    tags = {_id(e.get(K_TAG_ID)) for e in d[K_ACTIVE_TAGS] if isinstance(e, dict)}
    cur = [n for h, n in CHAPTER_TAGS.items() if h in tags]
    done = [n for h, n in CHAPTER_DONE_TAGS.items() if h in tags]
    if not cur and not done:
        return None
    if not cur and max(done) == max(CHAPTER_TAGS.values()) - 1:
        cur = [max(CHAPTER_TAGS.values())]      # chapter 4 complete and no chapter tag: Jason's house was brought back
    return (max(cur) if cur else None, max(done) if done else 0)   # (safehouse.py takes the chapter 5 tag out)


def _articles(save):
    d = _section_doc(save, SEC_NEWS, 'script')
    if not isinstance(d, dict) or not isinstance(d.get(K_ARTICLES), list):
        return None
    return {_id(e.get(K_ARTICLE_ID)) for e in d[K_ARTICLES] if isinstance(e, dict)}


def _records(save):
    d = _section_doc(save, SEC_COMPLETION, 'script')
    if not isinstance(d, dict) or not isinstance(d.get(K_RECORDS), list):
        return None
    return {_id(e.get(K_RECORD_ID)) for e in d[K_RECORDS] if isinstance(e, dict)}


def _reached(ch, n):
    """True / False / None (unknown): has the save reached chapter n?"""
    if ch is None:
        return None
    cur, done = ch
    return done >= n or (cur or 0) >= n


def _post_state(ch, present, flags, done=False):
    """The collab post's state (see WHEN IT IS OFFERED)."""
    if not present:
        return 'not_reached'
    if done:
        return 'done'
    if flags & SEEN:
        return 'opened'
    return 'missed' if ch is not None and ch[1] >= 3 else 'unopened'


def _locked(save):
    """The encounter families with a cooldown that never ends (Cooldowns' FamilyCooldowns), or None when unknown."""
    try:
        _, names, expires, _, _, _ = encounters._table(save.text(encounters.SEC))
    except (fl.FeatureError, fl.money.SaveError, ValueError, KeyError, IndexError):
        return None
    return {n for n, x in zip(names, expires) if x == encounters.NEVER}


def _missable_state(m, ch, articles, post_ids, records, tags=None, flow=None, locked=None):
    """(state, evidence) of a missable: 'missed', 'done' ('done_likely' for a done sign graded likely), 'open' (in or
    past its window, no sign either way), 'not_reached' or 'unknown'. evidence: the (kind, hex id) that decided it, or
    None ('tags' gives its ids joined with '/'). Missed is checked before 'done': a sign of the miss outranks
    them (1.49.0 checked 'done' first and read a killed No Paws Clause save as probably done). Only 'sure', a sign no
    missed save has, comes before it. tags: [tag id] of ActiveContentTags (_tag_ids), flow: the ids of ScriptFlow's done
    list, locked: the encounter families whose cooldown never ends (_locked), or None when unknown. 'over': signs that only
    count when nothing says done."""
    stores = {'article': articles, 'post': post_ids, 'record': records, 'tags': tags, 'flow': flow, 'cooldown': locked}
    for kind, x in m.get('sure', ()):
        if stores[kind] is not None and x in stores[kind]:
            return 'done', (kind, fl.hexid(x))
    for kind, x in m.get('missed', ()):
        if stores[kind] is not None and x in stores[kind]:
            return 'missed', (kind, fl.hexid(x))
    done = 'done' if m.get('doneGrade') == 'confirmed' else 'done_likely'
    for kind, x in m.get('done', ()):
        if kind == 'tags':                            # every one of them in the save (No Paws Clause rescued, #373)
            if tags is not None and all(h in tags for h in x):
                return done, ('tags', '/'.join(fl.hexid(h) for h in x))
        elif stores[kind] is not None and x in stores[kind]:
            return done, (kind, fl.hexid(x))
    for kind, x in m.get('over', ()):
        if stores[kind] is not None and x in stores[kind]:
            return 'missed', (kind, fl.hexid(x))
    reached = _reached(ch, m['chapter'])
    if 'closed' in m and ch is not None and ch[1] >= m['closed']:
        need = [k for k, _ in m['done']]
        if all(stores[k] is not None for k in need):
            return 'missed', ('chapter', '%d' % m['closed'])
        return 'unknown', None
    if reached is None:
        return 'unknown', None
    if not reached:
        return 'not_reached', None
    return ('unknown' if 'closed' in m else 'open'), None


# ---------------------------------------------------------------- No Paws Clause re-offer (experimental)
NP_EMPTY = {'cooldown': False, 'tags': [], 'flowDone': [], 'flowWait': False}


def _signed(h):
    """An unsigned 32-bit id as the signed int ScriptFlow writes."""
    return h - (1 << 32) if h & 0x80000000 else h


def _flow(save):
    """(active ids, done ids, {id: active entry}) of ScriptFlow, ids unsigned, or None when the save has no such
    section or another layout."""
    d = _section_doc(save, SEC_FLOW, 'script')
    try:
        f = d[K_FLOW]
        act, done = f[K_FLOW_ACTIVE], f[K_FLOW_DONE]
        rows = {}
        for e in act:
            rows.setdefault(e[K_FLOW_ID] & fl.M32, []).append(e)
        return [e[K_FLOW_ID] & fl.M32 for e in act], [e[K_FLOW_ID] & fl.M32 for e in done], rows
    except (KeyError, TypeError, AttributeError):
        return None


def _tag_ids(save):
    """[tag id] of ActiveContentTags as the save lists them (a tag twice shows twice), or None."""
    d = _section_doc(save, SEC_TAGS, 'code')
    if not isinstance(d, dict) or not isinstance(d.get(K_ACTIVE_TAGS), list):
        return None
    return [_id(e.get(K_TAG_ID)) if isinstance(e, dict) else None for e in d[K_ACTIVE_TAGS]]


def _nopaws_plan(s):
    """What the No Paws Clause re-offer changes in this parsed save, only what is there to change: {'cooldown': True when
    Cooldowns still holds the encounter's records or counters (encounters.kept), 'tags': [NP_TAG if the save has it],
    'flowDone': [the NP_FLOW_DONE ids in ScriptFlow's done list], 'flowWait': True when the waiting node NP_FLOW_WAIT is
    missing from ScriptFlow's active list}. Raises FeatureError event_layout when any of it isn't as the game writes it
    (an id twice, the waiting node with other values, a list or section that can't be read): a state no save of ours has,
    so it is refused rather than guessed at."""
    try:
        cooldown = encounters.kept(s.text(encounters.SEC), NP_FAMILY)
    except (fl.FeatureError, fl.money.SaveError, ValueError, KeyError, IndexError):
        raise fl.FeatureError('event_layout')
    tags, flow = _tag_ids(s), _flow(s)
    if tags is None or None in tags or flow is None or tags.count(NP_TAG) > 1:
        raise fl.FeatureError('event_layout')
    act, done, rows = flow
    if any(done.count(h) > 1 for h in NP_FLOW_DONE) or len(rows.get(NP_FLOW_WAIT, ())) > 1:
        raise fl.FeatureError('event_layout')
    wait = rows.get(NP_FLOW_WAIT)
    if wait and wait[0] != {K_FLOW_ID: _signed(NP_FLOW_WAIT), '$0xfd24cf9c': 1, '$0x7c27f103': 0}:
        raise fl.FeatureError('event_layout')                # the node is there with other values: not save 2's state
    return {'cooldown': cooldown, 'tags': [NP_TAG] if NP_TAG in tags else [],
            'flowDone': [h for h in NP_FLOW_DONE if h in done], 'flowWait': not wait}


def _plan_keys(plan):
    """(ids the re-offer removes, ids it puts back) as hex strings, in the order the log gives them."""
    return ([fl.hexid(k) for k in [NP_FAMILY] * plan['cooldown'] + plan['tags'] + plan['flowDone']],
            [fl.hexid(NP_FLOW_WAIT)] if plan['flowWait'] else [])


def _flow_done(save):
    f = _flow(save)
    return None if f is None else f[1]


def _nopaws_early(evidence):
    """Missed by a ScriptFlow node alone: the game hasn't written what follows yet (killed), or never does (all three
    died). Neither is a state the re-offer was made for, and the pending aftermath would write over it."""
    return bool(evidence) and evidence[0] == 'flow'


def _nopaws_info(s, state, evidence=None):
    """read()'s re-offer fields for No Paws Clause: canReoffer (missed, and something left to change), alreadyOn
    (missed, and nothing left to change: re-offered, or a save that never had the markers), and what would change:
    'remove' (the encounter's cooldown, the tag and the done nodes that are there) and 'restore' (the waiting node, if missing)."""
    if state != 'missed':
        return {'canReoffer': False, 'alreadyOn': False, 'reason': 'not_missed', 'remove': [], 'restore': []}
    if _nopaws_early(evidence):
        return {'canReoffer': False, 'alreadyOn': False, 'remove': [], 'restore': [],
                'reason': 'early' if evidence[1] == fl.hexid(NP_FLOW_KILLED) else 'not_working'}
    try:
        keys, back = _plan_keys(_nopaws_plan(s))
    except fl.FeatureError:
        return {'canReoffer': False, 'alreadyOn': False, 'reason': 'layout', 'remove': [], 'restore': []}
    todo = bool(keys or back)
    if not NOPAWS_REOFFER:
        return {'canReoffer': False, 'alreadyOn': not todo, 'reason': 'not_working', 'remove': keys, 'restore': back}
    return {'canReoffer': todo, 'alreadyOn': not todo, 'reason': None if todo else 'nothing_to_remove',
            'remove': keys, 'restore': back}


def read(b):
    """The missed events of this save (GET /api/completion's 'missedEvents'). Post events (EVENTS): whether the post is
    in the save ('present'), its slot, its PostStateFlags, whether it already has one of our values ('alreadyOn'), its
    'state' and whether it can be re-offered ('canReoffer'). The other missables (MISSABLES): their 'state' and the
    evidence; No Paws Clause also says whether it can be re-offered ('canReoffer', status 'experimental'), whether it
    is re-offered already ('alreadyOn') and which keys the re-offer would remove ('remove'). 'chapter' is [chapter in
    progress, highest completed] or None."""
    s = fl.Save(b)
    t = s.text(SEC)
    try:
        _, els = _posts(t)
    except (fl.FeatureError, ValueError, KeyError, IndexError):
        return {'feature': FEATURE, 'events': [], 'problem': 'layout_changed', 'risk': 'tested'}
    ch = chapter(s)
    try:
        post_ids = {_post_id(t, span) for span in els}
    except (fl.FeatureError, ValueError, KeyError, IndexError):
        post_ids = None
    events = []
    for ev in EVENTS:
        idx, _, flags = _state(t, els, ev)
        present = idx is not None
        state = _post_state(ch, present, flags or 0, done=bool(post_ids and ev.get('donePost') in post_ids))
        events.append({'key': ev['key'], 'name': ev['name'], 'kind': 'post', 'post': fl.hexid(ev['post']),
                       'account': fl.hexid(ev['account']), 'slot': idx if present else ev['slot'], 'present': present,
                       'flags': flags if present else None, 'alreadyOn': bool(present and flags in MODES.values()),
                       'state': state, 'canReoffer': state in ('missed', 'unopened'), 'status': ev['status'],
                       'chapterWindow': ev['chapter']})
    articles, records, tags, flow, locked = _articles(s), _records(s), _tag_ids(s), _flow_done(s), _locked(s)
    for m in MISSABLES:
        state, evidence = _missable_state(m, ch, articles, post_ids, records, tags, flow, locked)
        ev = {'key': m['key'], 'name': m['name'], 'kind': m['kind'], 'state': state,
              'evidence': list(evidence) if evidence else None, 'canReoffer': False, 'status': None,
              'reason': 'edit_unknown', 'chapterWindow': m['chapter']}
        if m.get('label') is not None:
            ev['label'] = fl.hexid(m['label'])                # the game's text key for its name
        if m.get('reoffer'):
            ev.update(_nopaws_info(s, state, evidence), status=m['reoffer'])
        events.append(ev)
    events.append(growlerkeypad.read_event(s, b))
    return {'feature': FEATURE, 'events': events, 'values': dict(MODES), 'default': DEFAULT_MODE, 'risk': 'tested',
            'chapter': list(ch) if ch else None}


# ---------------------------------------------------------------- writing
def _pairs(t):
    """[(post id, flags)] of every slot: used to prove an edit changed only the slots it meant to."""
    _, els = _posts(t)
    return [(_post_id(t, s), int(t[slice(*_flags_span(t, s))])) for s in els]


def apply(b, choice):
    """choice: {event key: True | 'read' | 'delivered'} for each missed post event to re-offer; True means the default
    mode ('read'); for 'noPawsClause': True (or 'remove'); for 'growlerKeypad': True (growlerkeypad.apply). -> (new bytes, log). A post event adds the mode's bits to
    exactly its post's PostStateFlags, nothing else; a slot that already has them is left as it is, so applying the same
    choice twice changes nothing. No Paws Clause: see _apply_nopaws. A detect-only missable is refused with
    'not_reofferable', an unknown key with 'unknown_event'."""
    choice = choice or {}
    if not isinstance(choice, dict):
        raise fl.FeatureError('bad_request')
    wanted, nopaws, growler = {}, False, False
    for key, val in choice.items():
        if not val:
            continue
        if key == growlerkeypad.KEY:
            if val is not True:
                raise fl.FeatureError('bad_request')
            growler = True
            continue
        if key in REOFFER_MISSABLES:
            if val is not True and val != 'remove':
                raise fl.FeatureError('bad_request')
            nopaws = True
            continue
        if key in MISSABLE_KEYS:
            raise fl.FeatureError('not_reofferable')      # detected only: no known edit brings it back
        if key not in BY_KEY:
            raise fl.FeatureError('unknown_event')
        mode = DEFAULT_MODE if val is True else val
        if mode not in MODES:
            raise fl.FeatureError('bad_request')
        wanted[key] = mode
    log = []
    if wanted:
        b, log = _apply_posts(b, wanted)
    if nopaws:
        b, more = _apply_nopaws(b)
        log += more
    if growler:
        b, more = growlerkeypad.apply(b)
        log += more
    return b, log


def _apply_posts(b, wanted):
    """{event key: mode} -> (new bytes, log): the post events' bits (see apply)."""
    s = fl.Save(b)
    t = s.text(SEC)
    posts_s, els = _posts(t)
    plans = []                                               # (event, index, (flags start, flags end), old, new)
    for key, mode in wanted.items():
        ev = BY_KEY[key]
        idx, span, old = _state(t, els, ev)
        if idx is None:
            raise fl.FeatureError('post_missing')            # the save predates the post: nothing to re-offer
        new = old | MODES[mode]                              # add the mode's bits, never clear the game's
        if old != new:
            plans.append((ev, idx, span, old, new))
    if not plans:
        return b, []
    before = t
    posts_end = fl.value_end(before, posts_s)
    # replace the chosen flags in place, from the end of the text back so the earlier spans stay valid
    for ev, idx, (fs, fe), old, new in sorted(plans, key=lambda p: -p[2][0]):
        if int(t[fs:fe]) != old:
            raise fl.FeatureError('verify_failed')
        t = fl.splice(t, fs, fe, b'%d' % new)
    # read back: the same table size, only the planned slots changed and by exactly the planned value, and every byte
    # of the section outside the post table left alone
    new_posts_s, new_els = _posts(t)
    if new_posts_s != posts_s or len(new_els) != len(els):
        raise fl.FeatureError('verify_failed')
    if before[:posts_s] != t[:posts_s] or before[posts_end:] != t[fl.value_end(t, posts_s):]:
        raise fl.FeatureError('verify_failed')
    want = {idx: new for _, idx, _, _, new in plans}
    before_pairs, after_pairs = _pairs(before), _pairs(t)
    for i, (bp, ap) in enumerate(zip(before_pairs, after_pairs)):
        if ap != ((bp[0], want[i]) if i in want else bp):
            raise fl.FeatureError('verify_failed')
    s.set_text(SEC, t)
    log = [{'what': 'missed_event', 'event': ev['key'], 'label': 'Re-offer: ' + ev['name'], 'name': ev['name'],
            'mode': mode, 'slot': idx, 'post': fl.hexid(ev['post']), 'from': old, 'to': new}
           for (ev, idx, _, old, new), mode in zip(plans, (wanted[p[0]['key']] for p in plans))]
    return s.build(), log


def _nopaws_state(s):
    """(state, evidence) of No Paws Clause in a parsed save, read exactly as read() reads it."""
    m = next(x for x in MISSABLES if x['key'] == 'noPawsClause')
    try:
        t = s.text(SEC)
        post_ids = {_post_id(t, span) for span in _posts(t)[1]}
    except (fl.FeatureError, fl.money.SaveError, ValueError, KeyError, IndexError):
        post_ids = None
    return _missable_state(m, chapter(s), _articles(s), post_ids, _records(s), _tag_ids(s), _flow_done(s), _locked(s))


def _compact(t, span, els):
    """True when the array at span is written compactly, element after element, as the game writes it."""
    return t[span[0]:span[1]] == b'[' + b','.join(t[x:y] for x, y in els) + b']'


def _rewrite(before, edits):
    """Section text with each list span replaced by '[' + its chunks + ']'. edits: [((start, end), [chunk])], spans
    not overlapping. Checks afterwards that every byte outside the lists is unchanged; raises verify_failed if not."""
    t = before
    for (ls, le), chunks in sorted(edits, key=lambda e: -e[0][0]):   # the later list first, so the earlier span holds
        t = fl.splice(t, ls, le, b'[' + b','.join(chunks) + b']')
    pos_b = pos_a = 0
    for (ls, le), chunks in sorted(edits, key=lambda e: e[0][0]):
        n = len(b'[' + b','.join(chunks) + b']')
        if before[pos_b:ls] != t[pos_a:pos_a + ls - pos_b]:
            raise fl.FeatureError('verify_failed')
        pos_a += ls - pos_b + n
        pos_b = le
    if before[pos_b:] != t[pos_a:]:
        raise fl.FeatureError('verify_failed')
    return t


def _np_tags(before):
    """ContentTags text without the NP_TAG entry of ActiveContentTags (every other tag byte for byte and in order).
    Read back: the parsed section equals the old one minus exactly that entry."""
    import json
    try:
        ls, le = fl.walk(before, CODE, fl.key(SEC_TAGS), K_ACTIVE_TAGS)
        els = fl.elements(before, ls)
        ids = [_id(json.loads(before[x:y]).get(K_TAG_ID)) for x, y in els]
    except (fl.FeatureError, ValueError, IndexError, AttributeError):
        raise fl.FeatureError('event_layout')
    hit = [i for i, h in enumerate(ids) if h == NP_TAG]
    if not _compact(before, (ls, le), els) or len(hit) != 1 or len(els) < 2:
        raise fl.FeatureError('event_layout')
    t = _rewrite(before, [((ls, le), [before[x:y] for i, (x, y) in enumerate(els) if i != hit[0]])])
    exp = json.loads(before)
    lst = exp[CODE][fl.key(SEC_TAGS)][K_ACTIVE_TAGS]
    exp[CODE][fl.key(SEC_TAGS)][K_ACTIVE_TAGS] = [e for e in lst if _id(e[K_TAG_ID]) != NP_TAG]
    if json.loads(t) != exp:
        raise fl.FeatureError('verify_failed')
    return t


def _np_flow(before, plan):
    """ScriptFlow text with the planned NP_FLOW_DONE ids out of the done list and, when planned, the waiting node
    NP_FLOW_WAIT put back in the active list at its sorted place, written as the game writes it. Every other node is
    kept byte for byte and in order. Both lists must be sorted by id, as the game writes them. Read back: the parsed
    section equals the old one with exactly those changes."""
    import json
    try:
        obj, _ = fl.walk(before, SCRIPT, fl.key(SEC_FLOW), INNER, K_FLOW)
        lists = {}
        for k in (K_FLOW_ACTIVE, K_FLOW_DONE):
            span = fl.member(before, obj, k)
            els = fl.elements(before, span[0])
            ids = [json.loads(before[x:y])[K_FLOW_ID] for x, y in els]
            if not _compact(before, span, els) or any(not isinstance(i, int) or isinstance(i, bool) for i in ids) \
                    or ids != sorted(set(ids)):
                raise fl.FeatureError('event_layout')
            lists[k] = (span, els, ids)
    except (fl.FeatureError, ValueError, IndexError, KeyError, TypeError):
        raise fl.FeatureError('event_layout')
    edits = []
    rm = {_signed(h) for h in plan['flowDone']}
    if rm:
        span, els, ids = lists[K_FLOW_DONE]
        keep = [before[x:y] for (x, y), i in zip(els, ids) if i not in rm]
        if len(keep) != len(els) - len(rm) or not keep:
            raise fl.FeatureError('event_layout')
        edits.append((span, keep))
    wait = _signed(NP_FLOW_WAIT)
    if plan['flowWait']:
        span, els, ids = lists[K_FLOW_ACTIVE]
        if wait in ids:
            raise fl.FeatureError('event_layout')
        at = sum(1 for i in ids if i < wait)
        chunks = [before[x:y] for x, y in els]
        edits.append((span, chunks[:at] + [NP_FLOW_WAIT_ROW] + chunks[at:]))
    t = _rewrite(before, edits)
    exp = json.loads(before)
    f = exp[SCRIPT][fl.key(SEC_FLOW)][INNER][K_FLOW]
    f[K_FLOW_DONE] = [e for e in f[K_FLOW_DONE] if e[K_FLOW_ID] not in rm]
    if plan['flowWait']:
        act = f[K_FLOW_ACTIVE]
        at = sum(1 for e in act if e[K_FLOW_ID] < wait)
        f[K_FLOW_ACTIVE] = act[:at] + [{K_FLOW_ID: wait, '$0xfd24cf9c': 1, '$0x7c27f103': 0}] + act[at:]
    if json.loads(t) != exp:
        raise fl.FeatureError('verify_failed')
    return t


def _apply_nopaws(b):
    """Re-offer No Paws Clause (experimental, see THE OTHER MISSABLES): on a save that reads 'missed', put back what
    the save held before Chase was met (dewrano's save 2, magvlas's test), only where it differs: take the encounter's
    records out of Cooldowns and set its counters back (encounters.forget), the tag 289f15b1 out of ActiveContentTags and
    the done nodes 7393ef18 and ed699cde out of ScriptFlow's done list, and put
    the waiting node a3cc9723 back in ScriptFlow's active list. -> (new bytes, log). Refused with event_not_missed on
    any other state, event_layout when something isn't as the game writes it (or a list would be left empty). Nothing
    left to change (re-offered already) changes nothing. Read back: every other section byte-identical, each edited
    section identical outside its edited lists, every other entry kept byte for byte and in order, each parsed section
    equal to the old one with exactly the planned changes, and the plan empty on the result."""
    s = fl.Save(b)
    state, evidence = _nopaws_state(s)
    if state != 'missed' or not NOPAWS_REOFFER or _nopaws_early(evidence):
        raise fl.FeatureError('event_not_missed')
    plan = _nopaws_plan(s)
    if plan == NP_EMPTY:
        return b, []
    new = {}
    if plan['cooldown']:
        new[encounters.SEC] = encounters.forget(s.text(encounters.SEC), NP_FAMILY)
    if plan['tags']:
        new[SEC_TAGS] = _np_tags(s.text(SEC_TAGS))
    if plan['flowDone'] or plan['flowWait']:
        new[SEC_FLOW] = _np_flow(s.text(SEC_FLOW), plan)
    for sec, t in new.items():
        s.set_text(sec, t)
    out = s.build()
    s2, s0 = fl.Save(out), fl.Save(b)
    if [e[0] for e in s2.ents] != [e[0] for e in s0.ents] or \
            any(x != (new[e[0]] if e[0] in new else y) for e, x, y in zip(s2.ents, s2.secs, s0.secs)):
        raise fl.FeatureError('verify_failed')                # a section we didn't plan to touch changed
    try:
        if _nopaws_plan(s2) != NP_EMPTY:
            raise fl.FeatureError('verify_failed')            # something planned is still there, or no longer readable
    except fl.FeatureError:
        raise fl.FeatureError('verify_failed')
    keys, back = _plan_keys(plan)
    return out, [{'what': 'missed_event', 'event': 'noPawsClause', 'label': 'Re-offer: No Paws Clause',
                  'name': 'No Paws Clause', 'mode': 'remove', 'sections': [fl.hexid(x) for x in new],
                  'removed': keys, 'restored': back, 'experimental': True}]
