// Enhance the existing download cards in place. Keep their slot pickers,
// retry jobs, transfer checks and delete confirmations attached.
(() => {
  'use strict';
  function timestamp(id) {
    if (id.startsWith('@')) return Number(id.slice(1)) * 1000;
    const m = /^(\d{4})(\d\d)(\d\d)-(\d\d)(\d\d)(\d\d)$/.exec(id);
    return m ? +new Date(+m[1], m[2] - 1, +m[3], +m[4], +m[5], +m[6]) : 0;
  }

  function edit(row, ctx) {
    const {api, T, errors, changed} = ctx;
    const dialog = document.createElement('dialog');
    dialog.className = 'dialog history-dialog';
    dialog.setAttribute('aria-labelledby', 'history-title');
    dialog.innerHTML = `<form class="dialog-box">
      <h2 id="history-title">Name and note for this save</h2>
      <p class="note" data-copy-summary data-no-i18n></p>
      <label class="sn-field"><span>Name</span><input name="label" maxlength="40" autocomplete="off" dir="auto" autofocus></label>
      <label class="sn-field"><span>Note</span><textarea name="note" maxlength="200" rows="3" dir="auto"></textarea></label>
      <label><input type="checkbox" name="protect"> <span>Protect from deletion</span></label>
      <p class="note" role="alert" hidden></p>
      <div class="dialog-actions"><button class="btn primary" type="submit">Save</button>
        <button class="btn quiet" type="button">Cancel</button></div></form>`;
    const form = dialog.querySelector('form'), fields = form.elements;
    const message = form.querySelector('[role=alert]');
    const submit = form.querySelector('[type=submit]');
    form.querySelector('[data-copy-summary]').textContent = row.date.textContent;
    fields.label.value = row.label.name || '';
    fields.note.value = row.label.note || '';
    fields.protect.checked = !!row.label.protected;
    const version = row.label.version || '';
    dialog.addEventListener('close', () => dialog.remove(), {once:true});
    form.querySelector('[type=button]').onclick = () => dialog.close();
    form.onsubmit = async e => {
      e.preventDefault();
      if (submit.disabled) return;
      submit.disabled = true;
      try {
        const saved = await api('/api/local-history-note', {id:row.key, version, name:fields.label.value,
          note:fields.note.value, protected:fields.protect.checked});
        dialog.close();
        changed(row, saved);
      } catch (error) {
        submit.disabled = false;
        message.hidden = false;
        message.textContent = T(errors[error.code] || errors.internal);
      }
    };
    document.body.append(dialog);
    dialog.showModal();
  }

  function checkpointStorage(tools,library,{api,T,errors},sizes) {
    if (library.capacity===undefined) return;
    const copies=(library.files||[]).filter(f=>f.checkpoint);
    const used=copies.reduce((sum,f)=>sum+f.size,0);
    const count=new Set(copies.map(f=>f.id)).size;
    const details=document.createElement('details');
    details.className='dl-more history-storage';
    details.innerHTML=`<summary></summary>
      <form class="row"><label><span>Checkpoint limit</span>
      <input type="number" min="0" max="10000" required step="1"></label>
      <button class="btn small" type="submit">Save</button></form>
      <p class="note">Zero means unlimited. No copies are deleted automatically.</p>
      <p class="note" role="status"></p>`;
    tools.append(details);
    const summary=details.querySelector('summary'), form=details.querySelector('form');
    const input=form.querySelector('input'), save=form.querySelector('button'), status=details.querySelector('[role=status]');
    let cfg=library.capacity;
    const show=()=>{
      const amounts=cfg?.limit ? count+' / '+cfg.limit : String(count);
      summary.textContent=T('Checkpoint files')+' · '+amounts+' · '+sizes.format(used);
      if (cfg) input.value=cfg.limit;
      else { form.hidden=true; status.textContent=T(errors.checkpoint_settings); }
    };
    show();
    form.onsubmit=async e=>{
      e.preventDefault();
      if (!cfg || save.disabled || !form.reportValidity()) return;
      const focused=document.activeElement;
      input.disabled=save.disabled=true;
      status.textContent='';
      try {
        cfg=await api('/api/local-checkpoint-limit',{limit:input.valueAsNumber,revision:cfg.revision});
        show(); status.textContent=T('Saved');
      } catch (err) {
        status.textContent=T(errors[err.code]||errors.checkpoint_settings);
      } finally {
        input.disabled=save.disabled=false;
        // Disabling the submitted field drops keyboard focus. Leave a new
        // destination alone if the user moved on while the request ran.
        if (document.documentElement.dataset.design === 'zema' && details.open && form.isConnected &&
            (focused === input || focused === save) && document.activeElement === document.body) focused.focus();
      }
    };
  }

  function exportCopy(file, date, T, errors) {
    const {id, name, checkpoint:{revision}} = file;
    const dialog = document.createElement('dialog');
    dialog.className = 'dialog history-export-dialog';
    dialog.setAttribute('aria-labelledby', 'history-export-title');
    dialog.innerHTML = `<form class="dialog-box">
      <h2 id="history-export-title">Export save file</h2>
      <strong data-no-i18n></strong>
      <p>Download a decrypted copy of this checkpoint? Your open save will stay unchanged.</p>
      <p class="note" role="alert" hidden></p>
      <div class="dialog-actions"><button type="submit" class="btn primary">Export</button>
        <button type="button" class="btn quiet" autofocus>Cancel</button></div></form>`;
    const form = dialog.querySelector('form'), submit = form.querySelector('[type=submit]');
    const alert = form.querySelector('[role=alert]');
    form.querySelector('strong').textContent = name + ' · ' + date.textContent;
    form.querySelector('[type=button]').onclick = () => dialog.close();
    const controller = new AbortController();
    dialog.addEventListener('close', () => { controller.abort(); dialog.remove(); }, {once:true});
    form.onsubmit = async event => {
      event.preventDefault();
      if (submit.disabled) return;
      submit.disabled = true;
      alert.hidden = true;
      try {
        const response = await fetch('/api/local-checkpoint-export', {
          method:'POST', cache:'no-store', headers:{'Content-Type':'application/json'},
          signal:controller.signal, body:JSON.stringify({id, name, revision})});
        if (!response.ok) {
          const {error} = await response.json();
          throw new Error(error);
        }
        if (!response.headers.get('Content-Type')?.startsWith('application/octet-stream')) throw new Error();
        const blob = await response.blob();
        if (!dialog.open) return;
        if (!date.isConnected) throw new Error('selection_changed');
        if (!blob.size || blob.size !== file.size) throw new Error('selection_changed');
        const link = document.createElement('a');
        link.download = name;
        link.href = URL.createObjectURL(blob);
        document.body.append(link);
        link.click();
        link.remove();
        setTimeout(() => URL.revokeObjectURL(link.href), 30000);
        dialog.close();
      } catch (error) {
        alert.textContent = T(Object.hasOwn(errors, error.message) ? errors[error.message] : 'Unavailable');
        alert.hidden = false;
      } finally { submit.disabled = false; }
    };
    document.body.append(dialog);
    dialog.showModal();
  }

  function mount(box, history, library, {api, T, ic, errors}) {
    const rows = [], labels = library.history || {};
    const files = new Map((library.files || []).map(f => [f.id, f]));
    const host = history.console;
    const sizes = new Intl.NumberFormat(document.documentElement.lang || 'en', {
      style:'unit',unit:'byte',unitDisplay:'long'});
    const valid = library.history != null;
    const parentLocks = new Set();
    function paint() {
      parentLocks.clear();
      for (const [key, label] of Object.entries(labels)) {
        if (label.protected && key.split('/').length === 3) parentLocks.add(key.slice(0, key.lastIndexOf('/')));
      }
      for (const row of rows) {
        const {key, button, remove, description, label} = row;
        const locked = label.protected || parentLocks.has(key);
        remove.disabled = row.busy || locked || !valid;
        button.innerHTML = ic(locked ? 'lock' : 'pencil');
        button.setAttribute('aria-label', T('Name and note for this save') + ' · ' + row.date.textContent);
        description.replaceChildren();
        for (const [cls, text] of [['sn-name', label.name], ['sn-note', label.note], ['dl-tag', locked && T(label.protected ? 'Protected' : 'Contains a protected copy')]]) {
          if (!text) continue;
          const span = document.createElement('span');
          span.className = cls;
          span.dir = 'auto';
          span.textContent = text;
          description.append(span);
        }
        description.hidden = !description.childElementCount;
      }
    }
    const changed = (row, label) => {
      labels[row.key] = row.label = label;
      paint();
      filter();
      if (!row.item.hidden) row.button.focus({preventScroll:true});
      else search.focus();
    };
    for (const remove of box.querySelectorAll('[data-act="local-delete"]')) {
      const item = remove.closest('li'), date = item.querySelector('[data-when]');
      const {id, kind} = remove.dataset;
      const key = kind === 'edited' || /^[0-9a-f]{12}\//i.test(id) ? id : host + '/' + id;
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'dl-del history-note';
      button.disabled = !valid;
      const description = document.createElement('span');
      description.className = 'dl-sub history-description';
      description.setAttribute('data-no-i18n','');
      const text = item.querySelector('.dl-text');
      text.prepend(description);
      const file = files.get(id);
      if (file && Number.isFinite(file.size)) {
        const size = document.createElement('span');
        size.className = 'dl-sub';
        size.textContent = sizes.format(file.size);
        text.append(size);
      }
      if (file?.checkpoint) {
        const c = file.checkpoint;
        const tag = document.createElement('span');
        tag.className = 'dl-tag';
        tag.textContent = T(c.invalid ? 'Unavailable' : c.original ? 'Original opened here' : 'Saved checkpoint');
        text.append(tag);
        if (c.invalid) item.querySelector('.dl-card').disabled = true;
        if (!c.invalid && !file.encrypted && c.revision && /^(?:SARC[0-9]{4}|memory\.dat)$/.test(file.name)) {
          const download = document.createElement('button');
          download.type = 'button';
          download.className = 'dl-del history-export';
          download.title = T('Export save file');
          download.setAttribute('aria-label', download.title + ' · ' + file.name + ' · ' + date.textContent);
          download.setAttribute('aria-haspopup','dialog');
          download.innerHTML = ic('download');
          download.onclick = () => exportCopy(file, date, T, errors);
          item.querySelector('.dl-folder').before(download);
        }
        if (c.changes?.length) {
          const preview = document.createElement('details');
          preview.className = 'dl-more';
          preview.dataset.private = 'titles';
          preview.innerHTML = '<summary>Changes</summary><ul></ul>';
          for (const change of c.changes) {
            const li = document.createElement('li');
            li.setAttribute('data-no-i18n','');
            li.textContent = change;
            preview.querySelector('ul').append(li);
          }
          item.append(preview);
        }
      }
      const row = {key, kind, date, button, remove, description, item, busy:remove.disabled, file,
        label:labels[key] || {}, at:timestamp(date.dataset.when), sent:!!item.querySelector('.dl-tag.sent')};
      button.onclick = () => edit(row, {api, T, errors, changed});
      remove.before(button);
      rows.push(row);
    }
    if (!rows.length) return;
    paint();
    const tools = document.createElement('div');
    tools.className = 'history-tools';
    tools.innerHTML = `<h3>Save History</h3>
      <div class="history-controls">
        <input type="search" placeholder="Search saves" aria-label="Search saves" autocomplete="off">
        <select aria-label="Filter saves">
          <option value="">All saves</option><option value="download">Downloads</option>
          <option value="recovery">Recovered copies</option><option value="edited">Saves edited on this computer</option>
          <option value="checkpoint">Saved checkpoint</option><option value="original">Original opened here</option>
          <option value="protected">Protected</option><option value="sent">Sent to the PS5</option></select>
        <select aria-label="Sort saves"><option value="">Grouped</option>
          <option value="new">Newest first</option><option value="old">Oldest first</option></select>
      </div><span class="note" role="status"></span>`;
    const search = tools.querySelector('input'), [type, order] = tools.querySelectorAll('select');
    const status = tools.querySelector('[role=status]');
    if (!valid) {
      const unavailable = document.createElement('p');
      unavailable.className = 'note';
      unavailable.textContent = T(errors.history_unreadable);
      tools.append(unavailable);
    }
    checkpointStorage(tools,library,{api,T,errors},sizes);
    const groups = [...box.children];
    const results = document.createElement('ul');
    results.className = 'dl-list';
    results.hidden = true;
    box.prepend(tools, results);
    for (const row of rows) row.group = row.item.parentNode;

    function filter() {
      const q = search.value.toLocaleLowerCase().trim(), kind = type.value;
      const active = !!(q || kind || order.value);
      const ordered = order.value ? rows.slice().sort((a,b) => order.value === 'old' ? a.at - b.at : b.at - a.at) : rows;
      let count = 0;
      for (const row of ordered) {
        const label = window.SGPrivacy?.on('titles') ? {} : row.label;
        const slot = window.SGPrivacy?.on('titles') ? {} : row.file?.note;
        const words = [window.SGPrivacy?.on('titles') ? '' : row.file?.name, row.file?.platform || (row.file ? '' : 'PS5'), row.date.textContent,
          window.SGPrivacy?.on('titles') ? '' : row.item.querySelector('.dl-title')?.textContent, label.name, label.note, slot?.name, slot?.note];
        const shown = (!kind || kind === row.kind || (kind === 'protected' && row.label.protected) ||
          (kind === 'checkpoint' && row.file?.checkpoint?.original === false) ||
          (kind === 'original' && row.file?.checkpoint?.original) || (kind === 'sent' && row.sent)) && (!q || words.join(' ').toLocaleLowerCase().includes(q));
        row.item.hidden = !shown;
        if (shown) count++;
        const target = active ? results : row.group;
        if (row.item.parentNode !== target || active && order.value !== order.dataset.last) target.append(row.item);
      }
      order.dataset.last = order.value;
      for (const group of groups) group.hidden = active;
      results.hidden = !active;
      status.textContent = active ? (count ? count + ' / ' + rows.length : T('No matches')) : '';
    }
    search.oninput = type.onchange = order.onchange = filter;
  }
  window.SGHistory = {mount};
})();
