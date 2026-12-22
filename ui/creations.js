// My Creations is local. Opening an entry never edits a save. Only the owning editor can stage it.
(() => {
  'use strict';
  const types = {vehicle:'Vehicle', preset:'Vehicle preset', outfit:'Outfit', character:'Character preset'};
  const fields = {name:['Name',64],description:['Description',600],tags:['Tags',120],collection:['Collection',48],author:['Author',64]};
  const format = 'save-garage-creation/1';
  const limit = 144*1024;
  const meta = x => Object.fromEntries([...Object.keys(fields),'favorite'].map(k=>[k,x[k]]));
  function portable(x) {
    // Device-specific labels, collections, favourite status, dates and row IDs stay here.
    return {format, kind:x.kind, value:x.value, name:x.name, description:x.description, tags:x.tags, author:x.author};
  }
  function fileEntry(text) {
    if (new TextEncoder().encode(text).length > limit) throw Error();
    const x=JSON.parse(text);
    if (x?.format==='save-garage-character/1') return {kind:'character',value:x,name:x.name};
    if (x?.format!==format || !Object.hasOwn(types,x.kind) ||
        Object.keys(x).sort().join()!==Object.keys(portable(x)).sort().join()) throw Error();
    for (const k of ['name','description','tags','author']) {
      if (typeof x[k]!=='string' || x[k].length>fields[k][1] || /[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]/.test(x[k])) throw Error();
    }
    return portable(x);
  }

  window.SGCreations = {open};
  function open(ctx, initial) {
    const {T,esc,request} = ctx;
    const label = k=>esc(T(k));
    const button = (k,t,c='quiet')=>`<button type="button" class="btn small ${c}" data-lib="${k}">${label(t)}</button>`;
    const dialog = document.createElement('dialog');
    dialog.className='dialog creations';
    dialog.setAttribute('aria-labelledby','lib-title');
    dialog.innerHTML=`<div class="dialog-box">
      <div class="row"><h2 id="lib-title" tabindex="-1">${label('My creations')}</h2>${button('close','Close')}</div>
      <section data-browser>
        <div class="lib-filter">
          <input type="search" data-search placeholder="${label('Search')}" aria-label="${label('Search')}">
          <select data-type aria-label="${label('Type')}"><option value="">${label('All')}</option>${Object.entries(types).map(([k,v])=>`<option value="${k}">${label(v)}</option>`).join('')}</select>
          <label><input type="checkbox" data-star> ${label('Favorites')}</label>
          ${button('import','Import','')}
        </div><div data-rows></div>
      </section>
      <section data-content hidden></section>
      <input type="file" accept=".json,application/json" hidden data-file>
      <p class="note" role="status" aria-live="polite"></p>
    </div>`;
    const el = q=>dialog.querySelector(q);
    const content=el('[data-content]'), browser=el('[data-browser]'), file=el('[data-file]');
    let rows=[], item=null, busy=false;
    const note = msg=>{ el('[role=status]').textContent=msg ? T(msg) : ''; };
    const date = time=>new Date(time).toLocaleString();
    const target = x=>ctx.title(x.target);
    function listing() {
      const term=el('[data-search]').value.trim().toLowerCase(), type=el('[data-type]').value;
      const matches=rows.filter(x=>(!type||x.kind===type) && (!el('[data-star]').checked||x.favorite) &&
        [x.name,x.description,x.tags,x.author,x.collection,x.target,target(x)].join(' ').toLowerCase().includes(term));
      el('[data-rows]').innerHTML=matches.map(x=>`<button type="button" data-id="${esc(x.id)}" class="lib-row">
        <span class="lib-thumb">${ctx.thumb(x)}</span>
        <span><strong data-no-i18n>${x.favorite?'★ ':''}${esc(x.name)}</strong>
        <small>${label(types[x.kind])} · ${esc(target(x))}${x.hq?' · MM-HQ':''}</small>
        <small data-no-i18n>${esc([x.collection,x.tags].filter(Boolean).join(' · '))}</small></span></button>`).join('');
      note(matches.length?'':'No results');
    }
    function page(html) {
      browser.hidden=!!html; content.hidden=!html;
      content.innerHTML=html||'';
      dialog.scrollTop=0; note('');
      el('#lib-title').focus({preventScroll:true});
    }
    async function list(focus) {
      rows=(await request({op:'list'})).items;
      item=null; page(); listing();
      (focus && [...dialog.querySelectorAll('[data-id]')].find(x=>x.dataset.id===focus) || el('[data-search]')).focus();
    }
    const back=button('back','Back');
    function details(x) {
      item=x;
      const can=ctx.destination(x);
      page(`<div class="lib-heading"><span class="lib-thumb">${ctx.thumb(x)}</span>
        <div><h3 data-no-i18n>${esc(x.name)}</h3>
        <p>${label(types[x.kind])} · ${esc(target(x))} · v${x.version}${x.hq?' · MM-HQ':''}</p></div></div>
        <p data-no-i18n>${esc(x.description)}</p><p data-no-i18n>${esc([x.author,x.tags,x.collection].filter(Boolean).join(' · '))}</p>
        <p class="note">${label('Created')} ${esc(date(x.created))} · ${label('Modified')} ${esc(date(x.modified))}</p>
        <p>${esc(ctx.describe(x))}</p>
        <p class="note">${label(can||'Check compatibility')}</p>
        <div class="row">${back}${can?'':button('open','Preview in editor','primary')}
          ${button('favorite',x.favorite?'★ '+T('Favorites'):'Favorites')}
          ${button('edit','Edit')}${button('duplicate','Duplicate')}${button('copy','Copy code')}
          ${button('export','Export')}${button('delete','Delete')}</div>
        <textarea data-code readonly hidden rows="4" aria-label="${label('Code')}"></textarea>`);
    }
    function edit(x) {
      item=x;
      page(`<p>${label(types[x.kind])} · ${esc(target(x))}${x.hq?' · MM-HQ':''}</p><p>${esc(ctx.describe(x))}</p>
        ${Object.entries(fields).map(([k,[t,n]])=>`<label>${label(t)}<input class="in" data-field="${k}" maxlength="${n}" autocomplete="off"></label>`).join('')}
        <label><input type="checkbox" data-favorite> ${label('Favorites')}</label>
        <div class="row">${back}${button('save','Save to library','primary')}</div>`);
      for (const k of Object.keys(fields)) el('[data-field='+k+']').value=x[k]||'';
      el('[data-favorite]').checked=!!x.favorite;
      el('[data-field=name]').focus();
    }
    async function inspect(source) {
      const {kind,value}=source;
      const {item:x}=await request({op:'inspect',kind,value});
      edit({...x,name:source.name||value.name||target(x),description:source.description,tags:source.tags,author:source.author});
    }
    async function read(text) {
      const t=text.trim();
      if (!t || t.length>limit) throw Error();
      await inspect(t.startsWith('{') ? fileEntry(t) : await ctx.decode(t));
    }
    async function run(task) {
      if (busy) return;
      busy=true; dialog.setAttribute('aria-busy','true'); note('');
      try { await task(); }
      catch (err) {
        note(err?.code==='creation_conflict'?'This creation changed. Reopen it.':
          err?.code==='creation_storage'?'Could not save this preset.':'Could not read this creation.');
      } finally { busy=false; dialog.removeAttribute('aria-busy'); }
    }
    const update=(x,fields)=>request({op:'edit',id:x.id,revision:x.revision,meta:fields});
    dialog.addEventListener('click',event=>{
      const b=event.target.closest('button');
      if (!b) return;
      const k=b.dataset.lib;
      if (k==='close') return dialog.close();
      run(async()=>{
        if (b.dataset.id) return details((await request({op:'get',id:b.dataset.id})).item);
        if (k==='back') return list(item?.id);
        if (k==='import') {
          page(`<label>${label('Code')}<textarea rows="4" spellcheck="false" data-input></textarea></label>
            <div class="row">${back}${button('file','Open file')}${button('read','Read the code','primary')}</div>`);
          el('[data-input]').focus(); return;
        }
        if (k==='file') return file.click();
        if (k==='read') return read(el('[data-input]').value);
        const x=item;
        if (!x) return;
        if (k==='edit') return edit(x);
        if (k==='duplicate') return edit({...x,id:null,name:x.name.slice(0,59)+' (2)'});
        if (k==='save') {
          const values={favorite:el('[data-favorite]').checked};
          for (const k of Object.keys(fields)) values[k]=el('[data-field='+k+']').value.trim();
          if (!values.name) return note('Enter a name');
          const result=x.id ? await update(x,values) : await request({op:'add',kind:x.kind,value:x.value,meta:values});
          return details({...result.item,value:x.value});
        }
        if (k==='favorite') {
          const result=await update(x,{...meta(x),favorite:!x.favorite});
          return details({...result.item,value:x.value});
        }
        if (k==='delete' && confirm(T('Delete')+' “'+x.name+'”?')) {
          await request({op:'delete',id:x.id,revision:x.revision});
          return list();
        }
        if (k==='export') {
          const a=document.createElement('a');
          a.download=x.kind+'.sgcreation.json';
          a.href=URL.createObjectURL(new Blob([JSON.stringify(portable(x))],{type:'application/json'}));
          a.click(); setTimeout(()=>URL.revokeObjectURL(a.href),30000);
        }
        if (k==='copy') {
          const code=await ctx.code(x);
          try { await navigator.clipboard.writeText(code); note('Share code copied'); }
          catch { const t=el('[data-code]'); t.value=code; t.hidden=false; t.focus(); t.select(); }
        }
        if (k==='open' && !ctx.destination(x)) {
          if (!ctx.valid()) return note('The save or draft changed. Reopen this panel.');
          dialog.close(); await ctx.preview(x);
        }
      });
    });
    browser.addEventListener('input',listing);
    file.addEventListener('change',()=>run(async()=>{
      const f=file.files[0]; file.value='';
      if (!f || f.size>limit) throw Error();
      await read(await f.text());
    }));
    dialog.addEventListener('close',()=>dialog.remove(),{once:true});
    document.body.append(dialog); dialog.showModal();
    run(()=>initial?inspect(initial):list());
  }
})();
