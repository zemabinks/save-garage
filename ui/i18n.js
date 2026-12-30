// Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
'use strict';
// Save Garage translations. The page is written in English; this swaps the text people read for the chosen language,
// as it appears (the page re-renders often), sentence by sentence where a whole text has no translation. Game names
// (missions, vehicles, places, stats) stay as the game writes them. Translations live in i18n/<code>.json as
// {"English text": "translation"}; numbers in a text are {0}, {1}, ... in both.
(() => {
  const LANGS = [['en', 'English'], ['de', 'Deutsch'], ['nl', 'Nederlands'], ['fr', 'Français'], ['es', 'Español'],
    ['pt-BR', 'Português (Brasil)'], ['it', 'Italiano'], ['pl', 'Polski'], ['ru', 'Русский'], ['ar', 'العربية'],
    ['ja', '日本語'], ['ko', '한국어'], ['zh-CN', '中文（简体）'], ['zh-TW', '繁體中文'], ['tr', 'Türkçe'], ['vi', 'Tiếng Việt'], ['hu', 'Magyar']];
  const RTL = new Set(['ar']);
  const NO_SPACE = new Set(['ja', 'zh-CN', 'zh-TW']);  // sentences are joined without a space
  const KEY = 'save-garage-language';
  // parts of the page that hold names from the game or the save, never translated
  const SKIP = 'script, style, input, textarea, select, option, [data-no-i18n], .weapons, #allrows, .crumbs, .review, .ck td.key small, .means, #version';
  // the same for attributes, except that a text box's placeholder and aria-label are the page's own words (its value never is)
  const SKIP_ATTRS = SKIP.replace('input, textarea, ', '');
  const ATTRS = ['placeholder', 'aria-label', 'title', 'alt'];
  // No lookbehind here (nor in any script the page loads at start): Safari, and the macOS app's window, before WebKit
  // 16.4 (macOS 11 and 12 without the Safari updates) refuse a whole file over one regular expression with it, and the
  // page stays empty (1.56.0 Mac app, Discord, 10 Dec 2026). These two check the character before by hand instead.
  // numbers, not the 5 in PS5: a number right after a letter, a digit or a dot isn't one
  const NUM = /[-+]?\$?\d(?:[\d,]*\d)?(?:\.\d+)?%?(?![A-Za-z0-9])/g;
  const NUM_AFTER = /[A-Za-z0-9.]/;
  function numbersOut(t) {                             // each number in t as \u0000
    let out = '', at = 0, m;
    NUM.lastIndex = 0;
    while ((m = NUM.exec(t))) {
      if (m.index > 0 && NUM_AFTER.test(t[m.index - 1])) { NUM.lastIndex = m.index + 1; continue; }   // try from the next character
      out += t.slice(at, m.index) + '\u0000';
      at = NUM.lastIndex;
    }
    return out + t.slice(at);
  }
  // sentences: t split at the spaces after . ! ? … or : where a capital, a digit, a quote, $, ( or ¡ ¿ follows
  const SPLIT = /\s+(?=[A-Z0-9"“'‘$(¡¿])/g;
  function sentences(t) {
    const out = [];
    let at = 0, m;
    SPLIT.lastIndex = 0;
    while ((m = SPLIT.exec(t))) {
      if (m.index > 0 && '.!?…:'.includes(t[m.index - 1])) { out.push(t.slice(at, m.index)); at = SPLIT.lastIndex; }
    }
    out.push(t.slice(at));
    return out;
  }

  const norm = s => String(s).replace(/\s+/g, ' ').trim();
  // a text's translation key: numbers become {0}, {1}, ...
  function templateOf(s) {
    let k = 0;
    const t = norm(s).split(/(\{\d+\})/).map(p => /^\{\d+\}$/.test(p) ? '\u0000' : numbersOut(p)).join('');
    return t.replace(/\u0000/g, () => `{${k++}}`);
  }
  // the units a text is translated in: the whole text, and each sentence of it
  function units(s) {
    const t = norm(s);
    if (!/[A-Za-z]{2}/.test(t)) return [];
    const parts = sentences(t).filter(p => /[A-Za-z]{2}/.test(p));
    const out = new Set([renumber(templateOf(t))]);
    if (parts.length > 1) for (const p of parts) out.add(renumber(templateOf(p)));
    return [...out];
  }
  // placeholders numbered in order of appearance
  function renumber(t) { let k = 0; const map = {}; return t.replace(/\{(\d+)\}/g, (_, d) => `{${map[d] ??= k++}}`); }

  let lang = 'en', exact = new Map(), tpls = [];
  // 1.60.0 (uilag-160): one()'s answers, kept until the language changes. A text with no exact translation (a garment's
  // name, a number, a sentence that is only translated in parts) was tried against every template, over 1,300 regular
  // expressions, each time it was drawn again, and the page draws the same texts again on every click and keystroke
  const seenOne = new Map();
  const SEEN_MAX = 50000;
  // Vehicle catalogues contain both game identifiers and ordinary UI labels.
  // Match complete known labels only, independently of the source casing.
  const garageTerms = new Map();
  const garageShared = new Set((
    'aerials|roof accessories|roof lights|towing|body kit|hood catches|left fender|right fender|plate position|side steps|front doors|front lights|front mud flaps|handlebars|hood accessories|interior accessories|plaques|rear bumper accessories|rear doors|rear mud flaps|roof scoops|spare wheels|sprocket|trunk accessories|decal|windshield|rear fairing|handguards|lime|turquoise|cream|style|' +
    'black|white|grey|silver|gold|blue|brown|red|yellow|orange|pink|purple|green|beige|cyan|olive|transparent|' +
    'factory|stock|none|livery|liveries|stickers|badges|paint|wheels|brakes|tyres|rims|plates|textures|headlights|windows|' +
    'front bumper|rear bumper|side skirts|spoiler|hood|trunk|exhaust|grille|mirrors|roof|chassis|wheel type|' +
    'interior|roll cage|doors|splitter|diffuser|suspension|turbo|transmission|body|plate|engine|metallic|' +
    'primary body paint|secondary body paint|tertiary body paint|primary colour|secondary colour|roof spoiler|' +
    'steering wheel|door handles|fuel cap|hood material|front lid|rear panel|rear engine cover|front lid trim|' +
    'rear deck cover|roof panel|bumper|car paint|intakes|exterior|lights|materials|seats|tyre wear|brake calipers'
  ).split('|'));
  // Only for the read-only, generated handling summaries. Leave the values
  // used for ordering, vehicle matching and saved records untouched.
  function frHandling(part) {
    const decimal = s => s.replace(/(\d)\.(?=\d)/g, '$1,');
    if (/^#[0-9a-f]{6} package$/i.test(part)) return 'Ensemble ' + part.slice(0, 7);
    const stage = /^Stage (\d+): (.+)$/.exec(part);
    if (stage) return 'Niveau ' + stage[1] + ' · ' + garageLabel(stage[2]);
    const axle = /^(.*?) grip, (all|front|rear) tyres$/i.exec(part);
    if (axle) return 'Adhérence · ' + garageLabel(axle[1]) + ' · ' + garageLabel(axle[2] + ' tyres');
    const count = /^([\d.,\s]+) parts the same$/.exec(part);
    if (count) return count[1] + ' pièces identiques';
    const warning = /^Sets (\d+) values to fixed numbers made for one car:/.exec(part);
    if (warning) return 'Remplace ' + warning[1] + ' paramètres par des valeurs fixes propres à un modèle. Sur un autre véhicule, la tenue de route risque de se dégrader.';
    if (/^(Estimate, |This car: |This car now: )/.test(part)) {
      return decimal(part.replace(/^Estimate(, factory → now)?, out of 100 among (.+?) cars: /, (_, diff, n) =>
        'Estimation' + (diff ? ' (origine → actuel)' : '') + ' sur 100 parmi ' + n + ' véhicules · ')
        .replace(/^This car now: /, 'Configuration actuelle · ').replace(/^This car: /, 'Ce véhicule · ')
        .replace(/\b(steering lock|steering angle|torque|brake force|factory|road grip|off-road grip|top speed|acceleration|braking|not saved yet|in the save|on)\b/gi,
          s => garageTerms.get(s.toLowerCase()) || s));
    }
    const metric = /^(.+?)(?:, (front tyres|rear tyres))? ([-+−=\d(][^:]*|set to [^:]*)$/i.exec(part);
    if (metric) {
      const key = metric[1].toLowerCase();
      const label = key === 'drag' ? 'Traînée' : garageTerms.get(key);
      if (label && /^(?:[-+−= ]*\d|set to |\()/.test(metric[3])) {
        const val = metric[3].replace(/set to /g, '= ').replace(/, 2nd value /g, ' · 2ᵉ valeur ').replace(/\(about /g, '(environ ').replace(/\(factory /g, '(origine ');
        return label + (metric[2] ? ' · ' + garageLabel(metric[2]) : '') + ' ' + decimal(val);
      }
    }
    return null;
  }
  function garageLabel(value) {
    if (typeof value !== 'string' || !value || lang === 'en') return value;
    if (!garageTerms.size || value.length > 512) return value;
    const direct = garageTerms.get(norm(value).toLowerCase());
    if (direct) return direct;
    return value.split(/(\s*·\s*)/).map(part => {
      const key = norm(part).toLowerCase();
      if (garageTerms.has(key)) return garageTerms.get(key);
      if (lang === 'fr') {
        const generated = frHandling(part);
        if (generated) return generated;
        const metric = /^(.+?)(?::)?\s+([+−-]?\d+(?:[.,]\d+)?(?:\s*cm|°|%|×)?)$/i.exec(part);
        if (metric && garageTerms.has(metric[1].toLowerCase())) return garageTerms.get(metric[1].toLowerCase()) + ' ' + metric[2].replace('.', ',');
        if (/ \+ | × \d+$/.test(part)) return part.split(' + ').map(p => {
          const extra = /^(\d+) more$/.exec(p);
          if (extra) return extra[1] + (extra[1] === '1' ? ' autre' : ' autres');
          const [, item, count] = /^([\s\S]*?)( × \d+)?$/.exec(p);
          return (garageTerms.get(item.toLowerCase()) || item) + (count || '');
        }).join(' + ');
        if (/^mount centre \(/i.test(part)) return part.replace(/^mount centre/i, 'Centre de fixation');
        const sep = part.indexOf(': ');
        if (sep > 0) { const a = part.slice(0, sep), b = part.slice(sep + 2), x = garageLabel(a), y = garageLabel(b); if (a !== x || b !== y) return x.trimEnd() + ' : ' + y; }
        const tint = /^(\d+)%? black$/.exec(key);
        if (tint) return 'Noir à ' + tint[1] + ' %';
        const clean = key.replace(/\bgray\b/g, 'grey').replace(/[_-]+/g, ' ');
        if (garageTerms.has(clean)) return garageTerms.get(clean);
        const decorated = /^(.*?)(\s*\(#[\da-f]{6}\)|\s*\[[\da-f]{8}\]|\s+0x[\da-f]{8})$/i.exec(part);
        if (decorated && garageTerms.has(decorated[1].toLowerCase())) return garageTerms.get(decorated[1].toLowerCase()) + decorated[2];
        const shade = /^(metallic|matte|satin|gloss|pearlescent|anodized|worn|chrome|brushed|leather|plastic) (.+)$/.exec(clean);
        if (shade && garageTerms.has(shade[1]) && garageTerms.has(shade[2])) return garageTerms.get(shade[1]) + ' · ' + garageTerms.get(shade[2]);
      }
      if (key.endsWith(' respray')) {
        const finish = garageTerms.get(key.slice(0, -8) + ' finish');
        if (finish) return finish;
        if (garageTerms.has(key.slice(0, -8))) return garageTerms.get(key.slice(0, -8));
      }
      if (key.endsWith(' stickers') && garageTerms.has(key.slice(0, -9))) return garageTerms.get(key.slice(0, -9));
      const kit = /^(.+ build) - (standard|advanced|elite)$/.exec(key);
      if (kit && garageTerms.has(kit[1]) && garageTerms.has(kit[2])) return garageTerms.get(kit[1]) + ' · ' + garageTerms.get(kit[2]);
      const count = /^(\d+) (designs|placements|decal designs|material layers)$/.exec(key);
      if (count && garageTerms.has(count[2])) return garageTerms.get(count[2]) + ' × ' + count[1];
      const shade = /^(anodized|retro stripes|retro) (.+)$/.exec(key);
      if (shade && garageTerms.has(shade[1]) && garageTerms.has(shade[2])) return garageTerms.get(shade[1]) + ' · ' + garageTerms.get(shade[2]);
      const suffix = /^(.+?) (#[0-9a-f]{6}|[+-]?\d+(?:\.\d+)?)$/i.exec(part);
      if (suffix && garageTerms.has(suffix[1].toLowerCase())) return garageTerms.get(suffix[1].toLowerCase()) + ' ' + suffix[2];
      const id = /^unnamed parts\s+((?:0x)?[0-9a-f]{8})$/i.exec(part);
      if (id) return (garageTerms.get('unnamed parts') || 'Unnamed parts') + ' ' + id[1];
      const rawCarbon = /^(large )?(twill weave |plain |forged )?(gloss|dry|matte) carbon$/i.exec(key);
      if (rawCarbon) {
        const type = ['plain ', 'forged '].includes(rawCarbon[2]) ? rawCarbon[2] + 'carbon' : 'carbon';
        const scale = !rawCarbon[2] ? 3 : rawCarbon[1] ? 2 : 1;
        const finish = garageTerms.get(rawCarbon[3].toLowerCase() === 'gloss' ? 'gloss' : 'matte');
        if (finish && garageTerms.has(type)) return [garageTerms.get(type), scale, finish].join(' · ');
      }
      const carbon = /^((?:plain |forged )?carbon) ([123]) (gloss|matte)$/i.exec(part);
      if (carbon) return carbon.slice(1).map(x => garageTerms.get(x.toLowerCase()) || x).join(' · ');
      return part;
    }).join('');
  }
  // Localise only at display time. Paint selectors and model matching use English names.
  function paintText(name) {
    const out = garageLabel(name);
    return out !== name ? out : tr(name) ?? name;
  }
  function compile(dict, catalogue) {
    garageTerms.clear();
    for (const [k, v] of Object.entries(lang === 'fr' ? dict : {})) {
      if ((garageShared.has(k.toLowerCase()) || / finish$/i.test(k)) && v && !k.includes('{')) garageTerms.set(k.toLowerCase(), v);
    }
    for (const [k, v] of Object.entries(catalogue || {})) {
      if (typeof v === 'string' && v) garageTerms.set(k.toLowerCase(), v);
    }
    exact = new Map(); tpls = []; seenOne.clear();
    for (const [src, dst] of Object.entries(dict || {})) {
      if (!dst) continue;
      exact.set(src, dst);
      if (!/\{\d+\}/.test(src)) continue;
      const letters = src.replace(/\{\d+\}/g, '').replace(/[^A-Za-z]/g, '').length;
      const ph = letters < 8 ? '([-+]?\\$?\\d[\\d,]*(?:\\.\\d+)?%?)' : '((?:(?![.!?…:]\\s+[A-Z0-9"“\'‘$(¡¿]).)+?)';
      const order = [];
      const re = '^' + src.split(/(\{\d+\})/).map(p => { const m = /^\{(\d+)\}$/.exec(p); if (m) { order.push(+m[1]); return ph; } return p.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }).join('') + '$';
      tpls.push({re: new RegExp(re), order, dst, weight: letters});
    }
    tpls.sort((a, b) => b.weight - a.weight);
  }
  function one(t) {
    if (exact.has(t)) return exact.get(t);
    if (seenOne.has(t)) return seenOne.get(t);
    const out = oneScan(t);
    if (seenOne.size >= SEEN_MAX) seenOne.clear();
    seenOne.set(t, out);
    return out;
  }
  function oneScan(t) {
    for (const p of tpls) {
      const m = p.re.exec(t);
      if (!m) continue;
      const val = {};
      p.order.forEach((idx, i) => { val[idx] = exact.get(m[i + 1]) ?? m[i + 1]; });   // a piece that is a text of its own (a menu path) is translated too
      return p.dst.replace(/\{(\d+)\}/g, (_, d) => val[d] ?? '');
    }
    return null;
  }
  // the translation of a text, or null to leave it in English
  function tr(s) {
    const t = norm(s);
    if (!t || lang === 'en') return null;
    const whole = one(t);
    if (whole != null) return whole;
    const parts = sentences(t);
    if (parts.length < 2) return null;
    let any = false;
    const out = parts.map(p => { const x = one(p); if (x != null) any = true; return x ?? p; });
    return any ? out.join(NO_SPACE.has(lang) ? '' : ' ') : null;
  }

  // ------------------------------------------------------------ applying it to the page
  const seen = new WeakMap();                          // text node -> {en, out}
  const seenAttr = new WeakMap();                      // element -> {attr: {en, out}}
  const skipped = el => !!(el && el.closest && el.closest(SKIP));
  const skippedAttrs = el => !!(el && el.closest && el.closest(SKIP_ATTRS));
  const FIELDS = 'input[placeholder], input[aria-label], textarea[placeholder], textarea[aria-label], select[data-i18n-options]';
  // Only opt-in selects contain actions. Use the native label so values, selection and
  // original game names survive a language change, even when a name is a dictionary key.
  function optionLabels(el) {
    const pattern = el.dataset.i18nOptions;
    const [start, end] = pattern.split('{0}');
    const translated = exact.get(pattern);
    for (const opt of el.options) {
      const en = opt.text;
      const label = end != null && en.startsWith(start) && en.endsWith(end)
        ? translated?.replace('{0}', () => en.slice(start.length, en.length - end.length))
        : exact.get(en);
      if (label) opt.label = label;
      else opt.removeAttribute('label');
    }
  }
  function doText(node) {
    const rec = seen.get(node);
    let en = node.data;
    if (rec && node.data === rec.out) en = rec.en;     // our own earlier write
    const lead = en.match(/^\s*/)[0], trail = en.match(/\s*$/)[0];
    const el = node.parentElement;
    const slot = el?.hasAttribute?.('data-garage-slot') ||
      (el?.classList?.contains?.('st-row-t') && el.parentElement?.hasAttribute?.('data-garage-slot'));
    const garage = el?.hasAttribute?.('data-garage-i18n');
    const full = garage && node.parentElement.getAttribute?.('data-garage-source');
    const translated = full && garageLabel(full);
    const group = node.parentElement?.hasAttribute?.('data-garage-group') && garageTerms.get('group ' + norm(en).toLowerCase());
    const x = group || (slot && en.trim() ? paintText(en.trim()) : !garage ? tr(en) : !en.trim() ? null :
      translated && translated !== full ? translated : garageLabel(en.trim()));
    const out = x == null ? en : lead + x + trail;
    seen.set(node, {en, out});
    if (node.data !== out) node.data = out;
  }
  function doAttrs(el) {
    let rec = seenAttr.get(el);
    for (const a of ATTRS) {
      if (!el.hasAttribute(a)) continue;
      const cur = el.getAttribute(a);
      rec ??= {};
      const r = rec[a];
      const en = r && cur === r.out ? r.en : cur;
      const x = el.hasAttribute('data-garage-i18n') ? garageLabel(en) : tr(en);
      const out = x == null ? en : x;
      rec[a] = {en, out};
      if (cur !== out) el.setAttribute(a, out);
    }
    if (rec) seenAttr.set(el, rec);
  }
  function walk(root) {
    if (!root) return;
    if (root.nodeType === 3) { if (!skipped(root.parentElement)) doText(root); return; }
    if (root.nodeType !== 1) return;
    if (root.querySelectorAll) {                       // text boxes, which the walk below leaves out: their placeholder and aria-label
      for (const el of [root, ...root.querySelectorAll(FIELDS)]) {
        if (el.matches?.('select[data-i18n-options]') && !el.closest('[data-no-i18n]')) optionLabels(el);
        else if (el.matches?.(FIELDS) && !skippedAttrs(el)) doAttrs(el);
      }
    }
    if (skipped(root)) return;
    doAttrs(root);
    const w = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
      acceptNode: n => n.nodeType === 1 ? (skipped(n) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT) : NodeFilter.FILTER_ACCEPT});
    for (let n = w.nextNode(); n; n = w.nextNode()) { if (n.nodeType === 3) { if (/\S/.test(n.data)) doText(n); } else doAttrs(n); }
  }
  let busy = false;
  const obs = new MutationObserver(list => {
    if (busy) return;
    busy = true;
    try {
      for (const m of list) {
        if (m.type === 'characterData') { if (!skipped(m.target.parentElement)) doText(m.target); }
        else if (m.type === 'attributes') { if (!skippedAttrs(m.target)) doAttrs(m.target); }
        else for (const n of m.addedNodes) walk(n);
      }
    } finally { obs.takeRecords(); busy = false; }
  });

  let languageRequest = 0, observing = false;
  async function setLang(code, save) {
    const request = ++languageRequest;
    if (!LANGS.some(([c]) => c === code)) code = 'en';
    let dict = {}, catalogue = {}, extras = {};
    if (code !== 'en') {
      // French also covers fork-specific controls and vehicle names. Either
      // supplement may be missing on an older installation. The regular
      // dictionary takes priority, including the packaged update labels.
      const read = async path => (await fetch(path, {cache: 'no-cache'})).json();
      try {
        [dict, catalogue, extras] = await Promise.all([
          read(`i18n/${code}.json`),
          code === 'fr' ? read('studio/garage-fr.json').catch(() => ({})) : {},
          code === 'fr' ? read('fork-fr.json').catch(() => ({})) : {},
        ]);
      } catch { code = 'en'; }
    }
    if (request !== languageRequest) return;
    lang = code; compile(code === 'fr' ? {...extras, ...dict} : dict, catalogue);
    if (save) try { localStorage.setItem(KEY, code); } catch { /* private mode */ }
    document.documentElement.lang = code;
    document.documentElement.dir = RTL.has(code) ? 'rtl' : 'ltr';
    const sel = document.getElementById('lang');
    if (sel && sel.value !== code) sel.value = code;
    document.title = document.documentElement.dataset?.developmentTitle || 'Save Garage';
    // The page starts in English. Once translated, keep observing even in English to restore reused nodes.
    if (!observing) {
      if (code === 'en') return;
      obs.observe(document.body, {subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ATTRS});
      observing = true;
    }
    busy = true; try { walk(document.body); } finally { obs.takeRecords(); busy = false; }
  }

  function start() {
    const sel = document.getElementById('lang');
    if (sel) {
      sel.innerHTML = LANGS.map(([c, n]) => `<option value="${c}" lang="${c}">${n}</option>`).join('');
      sel.addEventListener('change', () => setLang(sel.value, true));
    }
    let saved = 'en';
    try { saved = localStorage.getItem(KEY) || 'en'; } catch { /* private mode */ }
    setLang(saved, false);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();

  // used by the build script that collects the English text to translate
  window.SGI18N = {paintText, garageLabel, units, templateOf, renumber, tr, setLang, LANGS,
    // texts on the page left in English (for the coverage check)
    untranslated() {
      const out = new Set();
      const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {acceptNode: n => skipped(n.parentElement) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT});
      for (let n = w.nextNode(); n; n = w.nextNode()) {
        const r = seen.get(n);
        if (r && r.out === r.en && /[A-Za-z]{3}/.test(r.en)) out.add(norm(r.en));
      }
      return [...out];
    },
    collect() {
      const out = new Set();
      const add = s => { for (const u of units(s)) out.add(u); };
      const w = document.createTreeWalker(document.body, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
        acceptNode: n => n.nodeType === 1 ? (skipped(n) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT) : NodeFilter.FILTER_ACCEPT});
      for (let n = w.nextNode(); n; n = w.nextNode()) {
        if (n.nodeType === 3) { const r = seen.get(n); add(r && n.data === r.out ? r.en : n.data); }
        else for (const a of ATTRS) if (n.hasAttribute(a)) add(n.getAttribute(a));
      }
      return [...out];
    }};
})();
