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
    const {T,esc} = ctx;
    let enabled=false, canPublish=false;
    const request=async body=>{
      const result=await ctx.request(body);
      enabled=result.community===true; canPublish=enabled && result.publisher===true;
      el('[data-lib=discover]').hidden=!enabled;
      return result;
    };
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
          ${button('import','Import','')}${button('discover','Community creations')}
        </div>
        <div class="row" data-pages hidden>
          ${button('first','First page')}${button('previous','Previous')}
          <span dir="ltr" data-range aria-live="polite"></span>
          ${button('forward','Next')}${button('last','Last page')}
        </div>
        <div data-rows></div>
      </section>
      <section data-content hidden></section>
      <input type="file" accept=".json,application/json" hidden data-file>
      <p class="note" role="status" aria-live="polite"></p>
    </div>`;
    const el = q=>dialog.querySelector(q);
    el('[data-lib=discover]').hidden=true;
    const content=el('[data-content]'), browser=el('[data-browser]'), file=el('[data-file]');
    let rows=[], item=null, busy=false;
    const note = msg=>{ el('[role=status]').textContent=msg ? T(msg) : ''; };
    const date = time=>new Date(time).toLocaleString();
    const target = x=>ctx.title(x.target);
    const perPage=24;
    let offset=0, end=0;
    function listing(focus) {
      const term=el('[data-search]').value.trim().toLowerCase(), type=el('[data-type]').value;
      const stars=el('[data-star]').checked;
      const matches=rows.filter(x=>(!type||x.kind===type) && (!stars||x.favorite) && (!term||x.search.includes(term)));
      const index=focus ? matches.findIndex(x=>x.id===focus) : -1;
      end=Math.max(0,Math.floor((matches.length-1)/perPage)*perPage);
      offset=index>=0 ? Math.floor(index/perPage)*perPage : Math.min(end,Math.max(0,offset));
      el('[data-pages]').hidden=end===0;
      el('[data-lib=previous]').disabled=el('[data-lib=first]').disabled=!offset;
      el('[data-lib=forward]').disabled=el('[data-lib=last]').disabled=offset===end;
      el('[data-range]').textContent=`${offset+1}–${Math.min(offset+perPage,matches.length)} / ${matches.length}`;
      browser.querySelector('[data-rows]').innerHTML=matches.slice(offset,offset+perPage).map(x=>`<button type="button" data-id="${esc(x.id)}" class="lib-row">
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
      for (const x of rows) {
        x.search=[x.name,x.description,x.tags,x.author,x.collection,x.target,target(x)].join(' ').toLowerCase();
      }
      item=null; page(); listing(focus);
      (focus && [...dialog.querySelectorAll('[data-id]')].find(x=>x.dataset.id===focus) || el('[data-search]')).focus();
    }
    const back=button('back','My creations');
    const model=(x,key)=>ctx.hasView(x)?button(key,'View in 3D'):'';
    function details(x) {
      item=x;
      const can=ctx.destination(x);
      page(`<div class="lib-heading"><span class="lib-thumb">${ctx.thumb(x)}</span>
        <div><h3 data-no-i18n>${esc(x.name)}</h3>
        <p>${label(types[x.kind])} · ${esc(target(x))} · v${x.version}${x.hq?' · MM-HQ':''}</p></div></div>
        <p data-no-i18n>${esc(x.description)}</p><p data-no-i18n>${esc([x.author,x.tags,x.collection].filter(Boolean).join(' · '))}</p>
        <p class="note">${label('Created')} ${esc(date(x.created))} · ${label('Modified')} ${esc(date(x.modified))}</p>
        <p>${esc(ctx.describe(x))}</p>${ctx.vehicle(x.vehicle)}
        <p class="note">${label(can||'Check compatibility')}</p>
        <div class="row">${back}${model(x,'show')}${can?'':button('open','Preview in editor','primary')}
          <button type="button" class="btn small quiet" data-lib="favorite" aria-pressed="${!!x.favorite}"><span aria-hidden="true">${x.favorite?'★':'☆'}</span> ${label('Favorites')}</button>
          ${button('edit','Edit')}${button('duplicate','Duplicate')}${button('copy','Copy code')}
          ${button('export','Export')}${canPublish&&!x.vehicle?.refused?button('review','Publish locally'):''}${button('delete','Delete')}</div>
        <textarea data-code readonly hidden rows="4" aria-label="${label('Code')}"></textarea>`);
    }
    function edit(x) {
      item=x;
      page(`<p>${label(types[x.kind])} · ${esc(target(x))}${x.hq?' · MM-HQ':''}</p><p>${esc(ctx.describe(x))}</p>${ctx.vehicle(x.vehicle)}
        ${Object.entries(fields).map(([k,[t,n]])=>`<label>${label(t)}<input class="in" data-field="${k}" maxlength="${n}" autocomplete="off"></label>`).join('')}
        <label><input type="checkbox" data-favorite> ${label('Favorites')}</label>
        <div class="row">${back}${button('save','Save to library','primary')}</div>`);
      for (const k of Object.keys(fields)) el('[data-field='+k+']').value=x[k]||'';
      el('[data-favorite]').checked=!!x.favorite;
      el('[data-field=name]').focus();
    }
    async function inspect(source, favorite=false) {
      const {kind,value}=source;
      const {item:x}=await request({op:'inspect',kind,value});
      edit({...x,favorite,name:source.name||value.name||target(x),description:source.description,tags:source.tags,author:source.author});
    }
    async function read(text) {
      const t=text.trim();
      if (!t || t.length>limit) throw Error();
      await inspect(t.startsWith('{') ? fileEntry(t) : await ctx.decode(t));
    }
    // Optional loopback catalogue. No remote request while browsing personal creations.
    const community=async body=>{
      try { return await ctx.community(body); }
      catch { throw Object.assign(Error(),{code:'community'}); }
    };
    let communityPage=0, query='', category='', mine=false, remote=null, prepared=null;
    async function discover(index) {
      const result=await community({op:'browse',page:index,kind:category,query,mine});
      communityPage=index;
      page(`<h3>${label('Community creations')}</h3><span class="note">${label('Local test only')}</span>
        <div class="lib-filter">
          <input type="search" data-query aria-label="${label('Search')}" maxlength="80">
          <select data-kind aria-label="${label('Type')}">${el('[data-type]').innerHTML}</select>
          ${canPublish?`<label><input type="checkbox" data-mine> ${label('My creations')}</label>`:''}
          ${button('find','Search','')}
        </div>
        <div data-rows>${result.items.map(x=>`<button type="button" class="lib-row" data-remote="${esc(x.id)}">
          <span class="lib-thumb">${ctx.thumb(x)}</span><span><strong data-no-i18n>${esc(x.name)}</strong>
          <small>${label(types[x.kind])} · ${esc(target(x))}${x.hq?' · MM-HQ':''}</small>
          <small data-no-i18n>${esc(x.author)}</small></span></button>`).join('')}</div>
        <div class="row">${button('back','My creations')}${index?button('prev','Previous'):''}${result.more?button('next','Next'):''}</div>`);
      el('[data-query]').value=query;
      el('[data-kind]').value=category;
      if (el('[data-mine]')) el('[data-mine]').checked=mine;
      if (!result.items.length) note('No results');
    }
    function communityDetail(x) {
      remote=x;
      page(`<div class="lib-heading"><span class="lib-thumb">${ctx.thumb(x)}</span><div>
        <h3 data-no-i18n>${esc(x.name)}</h3><span data-no-i18n>${esc(x.author)}</span></div></div>
        <p>${label(types[x.kind])} · ${esc(target(x))}${x.hq?' · MM-HQ':''} · v1</p>
        <p data-no-i18n>${esc(x.description)}</p><p data-no-i18n>${esc(x.tags)}</p>
        <p class="note">${label('Created')} ${esc(date(x.published))} · ${label('Modified')} ${esc(date(x.modified))}</p>
        <p>${esc(ctx.describe(x))}</p>${ctx.vehicle(x.vehicle)}<p class="note">${label(ctx.destination(x)||'Check compatibility')}</p>
        <div class="row">${button('discover','Discover')}${model(x,'show-public')}${ctx.destination(x)?'':button('try','Preview in editor')}
          ${button('receive','Save to library','primary')}${button('star-copy','Save a copy to favorites')}
          ${button('public-code','Copy code')}${x.mine?button('withdraw','Delete'):button('report','Report')}</div>
        <textarea data-code readonly hidden rows="4" aria-label="${label('Code')}"></textarea>`);
    }
    async function review(x) {
      const {kind,name,description,tags,author,value}=x;
      const response=await community({op:'prepare',entry:{kind,name,description,tags,author,value}});
      prepared=response.entry;
      page(`<h3>${label('Local test only')}</h3>
        <p>${label('Review the title, author, tags and description for personal details.')}</p>
        <p data-no-i18n>${esc([name,author,tags,description].filter(Boolean).join(' · '))}</p>
        <p>${label(types[kind])} · ${esc(target(x))}${x.hq?' · MM-HQ':''}</p>
        <p>${esc(kind==='vehicle'?T('Parts')+' · '+response.vehicle.words+' · '+T('The plate will be removed.'):ctx.describe(x))}</p>
        ${ctx.vehicle(response.vehicle)}
        <label>${label('Code')}<textarea readonly rows="4" data-no-i18n></textarea></label>
        <div class="row">${button('cancel-review','Cancel')}${button('publish','Publish locally','primary')}</div>`);
      el('textarea[readonly]').value=await ctx.code({...x,value:prepared.value});
    }
    content.addEventListener('keydown',e=>{
      if (e.key==='Enter' && e.target.matches('[data-query]')) {
        e.preventDefault(); el('[data-lib=find]').click();
      }
    });

    async function run(task) {
      if (busy) return;
      busy=true; dialog.setAttribute('aria-busy','true'); note('');
      try { await task(); }
      catch (err) {
        note(err?.code==='community'?'Community unavailable. Local creations are still available.':
          err?.code==='creation_conflict'?'This creation changed. Reopen it.':
          err?.code==='creation_storage'?'Could not save this preset.':'Could not read this creation.');
      } finally { busy=false; dialog.removeAttribute('aria-busy'); }
    }
    const update=(x,fields)=>request({op:'edit',id:x.id,revision:x.revision,meta:fields});
    dialog.addEventListener('click',event=>{
      const b=event.target.closest('button');
      if (!b || !dialog.contains(b)) return;
      const k=b.dataset.lib;
      if (k==='close') return dialog.close();
      run(async()=>{
        if (b.closest('[data-pages]')) {
          offset=({first:0,previous:offset-perPage,forward:offset+perPage,last:end})[k];
          listing();
          el('[data-rows] button')?.focus({preventScroll:true});
          el('[data-pages]').scrollIntoView({block:'nearest'});
          return;
        }
        if (b.dataset.remote) return communityDetail((await community({op:'get',id:b.dataset.remote})).item);
        if (k==='find') {
          query=el('[data-query]').value.trim();
          category=el('[data-kind]').value;
          mine=!!el('[data-mine]')?.checked;
          return discover(0);
        }
        if (k==='discover') return discover(communityPage);
        if (k==='next') return discover(communityPage+1);
        if (k==='prev') return discover(communityPage-1);
        if (k==='show'||k==='show-public') {
          if (!ctx.valid()) return note('The save or draft changed. Reopen this panel.');
          return ctx.show(k==='show'?item:remote,b);
        }
        if (k==='review') return review(item);
        if (k==='cancel-review') { prepared=null; return details(item); }
        if (k==='publish' && prepared) {
          const result=await community({op:'publish',entry:prepared});
          prepared=null;
          return communityDetail(result.item);
        }
        if (k==='withdraw' && confirm(T('Delete')+' “'+remote.name+'”?')) {
          await community({op:'delete',id:remote.id}); return discover(0);
        }
        if (k==='report' && confirm(T('Report')+' “'+remote.name+'”?')) {
          await community({op:'report',id:remote.id,reason:'other'}); note('Reported'); return;
        }
        // A favorite is an editable local snapshot. No service request,
        // owner identity, publication ID, or automatic import into the draft.
        if (k==='receive'||k==='star-copy') return inspect(remote,k==='star-copy');

        if (b.dataset.id) return details((await request({op:'get',id:b.dataset.id})).item);
        if (k==='back') return list(item?.id);
        if (k==='import') {
          page(`<label>${label('Code')}<textarea rows="4" spellcheck="false" data-input></textarea></label>
            <div class="row">${back}${button('file','Open file')}${button('read','Read the code','primary')}</div>`);
          el('[data-input]').focus(); return;
        }
        if (k==='file') return file.click();
        if (k==='read') return read(el('[data-input]').value);
        const x=k==='public-code'||k==='try'?remote:item;
        if (!x) return;
        if (k==='edit') return edit(x);
        if (k==='duplicate') return edit({...x,id:null,name:x.name.slice(0,59)+' (2)'});
        if (k==='save') {
          const values={favorite:el('[data-favorite]').checked};
          for (const k of Object.keys(fields)) values[k]=el('[data-field='+k+']').value.trim();
          if (!values.name) return note('Enter a name');
          const result=x.id ? await update(x,values) : await request({op:'add',kind:x.kind,value:x.value,meta:values});
          return details({...result.item,value:x.value,vehicle:x.vehicle});
        }
        if (k==='favorite') {
          const result=await update(x,{...meta(x),favorite:!x.favorite});
          return details({...result.item,value:x.value,vehicle:x.vehicle});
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
        if (k==='copy'||k==='public-code') {
          const code=await ctx.code(x);
          try { await navigator.clipboard.writeText(code); note('Share code copied'); }
          catch { const t=el('[data-code]'); t.value=code; t.hidden=false; t.focus(); t.select(); }
        }
        if ((k==='open'||k==='try') && !ctx.destination(x)) {
          if (!ctx.valid()) return note('The save or draft changed. Reopen this panel.');
          dialog.close(); await ctx.preview(x);
        }
      });
    });
    browser.addEventListener('input',()=>{ offset=0; listing(); });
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
