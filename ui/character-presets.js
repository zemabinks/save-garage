// Local character presets carry only portable choices. No save keys, outfit slots, permissions or restore records.
(() => {
  'use strict';
  const format = 'save-garage-character/1', maxSize = 65536;
  const labels = {hair:'Hair and grooming', eyes:'Eye colour', nails:'Nails', tattoos:'Tattoos', body:'Body sliders', outfit:'Outfit'};
  const barber = {lucia:['style','colour','brows','lashes'], jason:['style','colour','beard','beardColour']};
  const nails = ['manicure','pedicure'];
  const hex = x => typeof x === 'string' && /^[a-f0-9]{8}$/.test(x);
  const object = x => x && typeof x === 'object' && !Array.isArray(x);
  const check = (v, reason = 'Invalid character preset') => { if (!v) throw new Error(reason); };
  function parse(text, share) {
    check(typeof text === 'string' && text.length <= maxSize && new TextEncoder().encode(text).length <= maxSize);
    const p = JSON.parse(text);
    check(object(p) && p.format === format && ['lucia','jason'].includes(p.who) &&
      Object.keys(p).every(k => ['format','name','who','parts'].includes(k)));
    check(typeof p.name === 'string' && p.name.trim().length && p.name.length <= 64 && !/[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]/.test(p.name));
    check(object(p.parts) && Object.keys(p.parts).length);
    for (const [k,v] of Object.entries(p.parts)) {
      check(Object.hasOwn(labels,k));
      if (k === 'outfit') {
        check(typeof v === 'string' && v.startsWith('SG2'));
        const o = share.decode(v);
        check(o.character === p.who && o.kits.length && share.encode(p.who,o.kits,o.label,o.flag) === v);
      } else if (k === 'eyes') check(hex(v));
      else if (k === 'tattoos') check(Array.isArray(v) && v.length && v.length <= 256 && v.every(hex) && new Set(v).size === v.length);
      else {
        check(object(v) && Object.keys(v).length && Object.keys(v).length <= 64);
        for (const [part,id] of Object.entries(v)) {
          check(k === 'body' ? hex(part) : (k === 'hair' ? barber[p.who] : nails).includes(part));
          check(hex(id));
        }
      }
    }
    return p;
  }
  function capture(who,name,r,d,outfit,share) {
    const parts = {};
    const b = r.barber?.characters?.find(c=>c.key===who);
    const hair = {};
    for (const kind of barber[who]) {
      const id = d.barber?.[who]?.[kind] || b?.current?.[kind]?.id;
      if (id && r.barber?.offer?.[who]?.[kind]?.some(x=>x.id===id)) hair[kind] = id;
    }
    if (Object.keys(hair).length) parts.hair = hair;
    const eye = d.eyeColour?.[who]?.kit || r.eyeColour?.[who]?.current;
    if (eye && r.eyeColour?.[who]?.offer?.some(o=>o.hash===eye)) parts.eyes = eye;
    const polish = {};
    for (const k of nails) {
      const id = d.nails?.[who]?.[k] || r.nails?.characters?.[who]?.kinds?.[k]?.applied;
      if (hex(id)) polish[k] = id;
    }
    if (Object.keys(polish).length) parts.nails = polish;
    const have = r.tattoos?.characters?.[who]?.have || {};
    const ink = new Set(Object.keys(have).filter(id=>have[id].worn));
    for (const t of Object.values(d.tattoos || {})) {
      if (t.owner === who && Object.hasOwn(have,t.item)) t.op === 'remove' ? ink.delete(t.item) : ink.add(t.item);
    }
    if (ink.size) parts.tattoos = [...ink];
    const look = d.charLooks?.[who];
    if (!look?.restore && !look?.resetShape) {
      const shape = {...r.charLooks?.characters?.[who]?.shape,...look?.shape};
      const sliders = {};
      for (const x of r.charLooks?.sliders || []) if (hex(shape[x.id]) && x.opts.some(o=>o[1]===shape[x.id])) sliders[x.id]=shape[x.id];
      if (Object.keys(sliders).length) parts.body = sliders;
    }
    if (outfit?.kits?.length) parts.outfit = share.encode(who,outfit.kits,outfit.label,outfit.flag || 0);
    check(Object.keys(parts).length,'No supported choices');
    return parse(JSON.stringify({format,name,who,parts}),share);
  }
  // Build a patch on detached copies only. Unselected sections never enter the patch.
  function plan(p,selected,ctx) {
    const {who,draft:d,items:r,slot,share,fit} = ctx;
    check(who===p.who,'Different character');
    check(ctx.experimental,'Turn on Experimental options');
    check(selected.length,'Nothing picked yet.');
    const patch = {};
    const ok = x => check(x,'Unavailable in this save');
    const conflict = x => check(!x,'Conflicting edits');
    const update = (k,v) => { patch[k] = {...d[k],[who]:{...d[k]?.[who],...v}}; };
    for (const part of selected) {
      const v = p.parts[part];
      ok(Object.hasOwn(labels,part) && v);
      if (part === 'hair') {
        const c = r.barber?.characters?.find(x=>x.key===who);
        ok(c && !c.problem && !r.barber.problem);
        conflict(d.storyHair?.[who]?.style || d.barber?.[who]?.beardReset);
        for (const [k,id] of Object.entries(v)) ok(r.barber.offer?.[who]?.[k]?.some(o=>o.id===id));
        ok(!v.colour || !c.lookHair || c.lookHair.recolour || v.style || d.barber?.[who]?.style);
        update('barber',v);
      } else if (part === 'eyes') {
        const c = r.eyeColour?.[who];
        ok(c?.on && c.offer?.some(o=>o.hash===v));
        update('eyeColour',{kit:v});
      } else if (part === 'nails') {
        const c = r.nails?.characters?.[who];
        ok(c && !c.problem);
        for (const [k,id] of Object.entries(v)) ok(c.kinds?.[k]?.rows?.some(o=>o.id===id));
        update('nails',v);
      } else if (part === 'tattoos') {
        const c = r.tattoos?.characters?.[who];
        ok(c && !c.problem && !r.tattoos.problem);
        patch.tattoos = {...d.tattoos};
        for (const item of v) {
          const key = who+':'+item, h = c.have?.[item];
          ok(h);
          conflict(d.tattoos?.[key]?.op==='remove');
          if (!h.owned || !h.worn) patch.tattoos[key] = {owner:who,item,op:'add'};
        }
      } else if (part === 'body') {
        const c = r.charLooks?.characters?.[who], current = d.charLooks?.[who];
        ok(c && !c.problem);
        conflict(current?.restore || current?.resetShape || current?.custom || current?.preset);
        for (const [id,kit] of Object.entries(v)) ok(r.charLooks.sliders?.some(x=>x.id===id &&
          x.opts.some(([a,k])=>k===kit && Number.isFinite(a) && Math.abs(a)<=1)));
        update('charLooks',{shape:{...current?.shape,...v}});
        delete patch.charLooks[who].size;
      } else if (part === 'outfit') {
        check(hex(slot),'No free outfit slot');
        const prev = d.outfitEditor?.[who];
        conflict(prev?.slots?.[slot] || prev?.allowUntested || prev?.acknowledgeUnverified ||
          Object.values(d.outfitEditor || {}).some(x=>x.allowSlotClash));
        const o = fit(share.decode(v));
        update('outfitEditor',{slots:{...prev?.slots,[slot]:{kits:o.kits,label:o.label,flag:o.flag}}});
      }
    }
    return patch;
  }
  const api = {labels,parse,capture,plan,maxSize};
  if (typeof module !== 'undefined') module.exports = api;
  else window.SGCharacterPresets = api;
})();

// An offline shelf per character. Keep the editor mounted while the sheet is open.
if (typeof window !== 'undefined') window.SGCharacterPresets.open = function open(ctx) {
  const {who,share,T,esc,items,draft,outfits} = ctx;
  const {labels,capture,plan,parse,maxSize} = window.SGCharacterPresets;
  const key = 'sg-character-presets-1-'+who;
  const dialog = document.createElement('dialog');
  dialog.className = 'dialog character-presets';
  dialog.setAttribute('aria-labelledby','cp-title');
  const label = s => esc(T(s));
  const button = (k,s,style='') => `<button type="button" class="btn small ${style}" data-cp="${k}">${label(s)}</button>`;
  dialog.innerHTML = `<div class="dialog-box">
    <h2 id="cp-title">${label('Character presets')} · ${who==='lucia'?'Lucia':'Jason'}</h2>
    <p class="note">${label('Stored in this browser. Export a file to keep a separate copy.')}</p>
    <label>${label('Preset')}<select data-cp-shelf></select></label>
    <label>${label('Name')}<input data-cp-name maxlength="64" autocomplete="off"></label>
    <label data-cp-source>${label('Outfit')}<select data-cp-outfit><option value="">${label('None')}</option>
      ${outfits.map((o,i)=>`<option value="${i}">${esc(o.name)}</option>`).join('')}</select></label>
    <div class="dialog-actions">${button('save','Save preset')}${button('duplicate','Duplicate')}${button('delete','Delete','quiet')}
      ${button('import','Import')}${button('export','Export')}${button('library','Save to library')}</div>
    <input type="file" accept=".json" data-cp-file hidden>
    <div data-cp-parts></div><p class="note" role="status"></p>
    <div class="dialog-actions">${button('check','Check compatibility')}${button('apply','Stage selected changes','primary')}
      ${button('undo','Undo')}${button('close','Close','quiet')}</div></div>`;
  const el = s=>dialog.querySelector(s), btn = k=>el('[data-cp="'+k+'"]');
  const shelf=el('[data-cp-shelf]'), name=el('[data-cp-name]'), file=el('[data-cp-file]'), source=el('[data-cp-outfit]');
  const note = msg => { el('[role=status]').textContent = msg ? T(msg) : ''; };
  let saved, records = [], current, patch, revision=0, imported=null;
  function reset() { revision++; patch=null; btn('apply').disabled=true; note(''); }
  const selected = () => [...dialog.querySelectorAll('input[data-part]:checked')].map(e=>e.dataset.part);
  const rename = p => parse(JSON.stringify({...p,name:name.value.trim()}),share);
  function refresh() {
    reset();
    current = null;
    const i = Number(shelf.value), fresh = i===-1;
    el('[data-cp-source]').hidden=!fresh;
    btn('duplicate').hidden=btn('delete').hidden=i<0;
    btn('undo').hidden=!ctx.canUndo();
    const parts=el('[data-cp-parts]');
    parts.replaceChildren();
    btn('export').disabled=btn('check').disabled=btn('save').disabled=true;
    try {
      current = fresh ? capture(who,name.value.trim()||T('New preset'),items,draft,
        source.value===''?null:outfits[Number(source.value)].look,share) : i===-2 ? imported : records[i];
      if (!fresh) name.value=current.name;
      btn('export').disabled=btn('save').disabled=false;
      for (const [k,v] of Object.entries(current.parts)) {
        const row=document.createElement('label');
        let why='';
        try { plan(current,[k],ctx); } catch (e) { why=e.message; }
        const detail = ctx.describe(k,v);
        row.innerHTML=`<input type="checkbox" class="sg-check" data-part="${k}" ${why?'disabled':'checked'}>
          <span><strong>${label(labels[k])}</strong><span class="note" data-no-i18n>${esc(detail)}</span>
          ${why?`<span class="note warn">${label(why)}</span>`:''}</span>`;
        parts.append(row);
      }
      btn('check').disabled=!selected().length;
      note(ctx.experimental?'Check the selected edits before staging.':'Turn on Experimental options');
    } catch { note('No supported choices'); }
  }
  function show(index) {
    shelf.replaceChildren(new Option(T('New preset'),'-1'));
    if (imported) shelf.add(new Option(imported.name,'-2'));
    records.forEach((p,i)=>shelf.add(new Option(p.name,String(i))));
    shelf.value=String(index);
    name.value='';
    refresh();
  }
  function store(next,index) {
    if (localStorage.getItem(key)!==saved) throw new Error('conflict');
    const text=JSON.stringify(next);
    if (next.length>200 || text.length>2000000) throw new Error('full');
    localStorage.setItem(key,text);
    saved=text; records=next;
    show(index);
  }
  dialog.addEventListener('keydown',e=>e.stopPropagation());
  dialog.addEventListener('change',async e=>{
    if (e.target===shelf) show(Number(shelf.value));
    if (e.target===source) refresh();
    if (e.target.matches('[data-part]')) { reset(); btn('check').disabled=!selected().length; }
    if (e.target===file && file.files[0]) {
      const f=file.files[0]; file.value=''; reset();
      const seq=revision;
      try {
        if (f.size>maxSize) throw new Error();
        const p=parse(await f.text(),share);
        if (!dialog.open || seq!==revision) return;
        if (p.who!==who) return note('Different character');
        imported=p; show(-2);
      } catch { note('Invalid character preset'); }
    }
  });
  dialog.addEventListener('click',async e=>{
    const action=e.target.closest('[data-cp]')?.dataset.cp;
    if (!action) return;
    if (action==='close') return dialog.close();
    if (!ctx.valid()) return note('The save or draft changed. Reopen this panel.');
    if (action==='undo') { if (ctx.canUndo()) { dialog.close(); ctx.undo(); } return; }
    if (action==='import') return file.click();
    if (!current) return;
    const i=Number(shelf.value);
    try {
      if (action==='delete' && i>=0) {
        if (confirm(T('Delete this preset?'))) store(records.filter((_,n)=>n!==i),-1);
      } else if (action==='save' || action==='duplicate' || action==='export' || action==='library') {
        if (!name.value.trim()) { name.focus(); return note('Enter a name'); }
        const p=rename(current);
        if (action==='library') { ctx.library(p); return; }
        if (action==='export') {
          const a=document.createElement('a');
          a.download=who+'.sgcharacter.json';
          a.href=URL.createObjectURL(new Blob([JSON.stringify(p)],{type:'application/json'}));
          a.click(); setTimeout(()=>URL.revokeObjectURL(a.href),30000);
        } else {
          const next=records.slice(), dest=i<0 || action==='duplicate'?next.length:i;
          if (action==='duplicate') p.name=p.name.slice(0,59)+' (2)';
          next[dest]=p; store(next,dest);
        }
      } else if (action==='check') {
        reset();
        const seq=revision, proposal=plan(current,selected(),ctx);
        note('Checking…');
        const result=await ctx.check(proposal);
        if (!dialog.open || seq!==revision) return;
        if (!ctx.valid()) return note('The save or draft changed. Reopen this panel.');
        if (!result?.ok) return note('The editor could not validate these changes.');
        if (!result.changed) return note('No changes');
        patch=proposal; btn('apply').disabled=false;
        note('The editor accepted the selected edits. Console behaviour is unverified.');
      } else if (action==='apply' && patch && ctx.valid()) {
        dialog.close(); ctx.stage(patch);
      }
    } catch { note(action==='check'?'The editor could not validate these changes.':'Could not save this preset.'); }
  });
  dialog.addEventListener('close',()=>dialog.remove(),{once:true});
  document.body.append(dialog);
  dialog.showModal();
  try {
    saved=localStorage.getItem(key);
    const list=JSON.parse(saved ?? '[]');
    if (!Array.isArray(list) || list.length>200) throw new Error();
    records=list.map(p=>parse(JSON.stringify(p),share));
    if (records.some(p=>p.who!==who)) throw new Error();
    if (ctx.imported) {
      imported=parse(JSON.stringify(ctx.imported),share);
      if (imported.who!==who) throw new Error();
    }
    show(imported?-2:-1);
  } catch {
    for (const b of dialog.querySelectorAll('button:not([data-cp="close"])')) b.disabled=true;
    note('Could not read the presets. Stored data was left unchanged.');
  }
};
